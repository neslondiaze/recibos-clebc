"""
Tareas Celery para envío de notificaciones (email, push, etc.).
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, and_
import asyncio
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from datetime import date, timedelta

from app.core.config import settings
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.empleado import Empleado
from app.models.usuario import Usuario
from app.models.recibo import Recibo, EstadoRecibo
from app.services.auditoria import registrar_auditoria


# Engine y session factory
_engine = None
_session_factory = None


def get_task_db() -> AsyncSession:
    global _engine, _session_factory
    if _engine is None:
        _engine = create_async_engine(
            settings.DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://"),
            echo=False,
            future=True,
            connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
        )
        _session_factory = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory()


# ==================== CONFIGURACIÓN EMAIL ====================

SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
EMAIL_FROM = os.getenv("EMAIL_FROM", "noreply@clebc.gob.ve")
EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Sistema Nómina CLEBC")


async def _enviar_email(
    destinatario: str,
    asunto: str,
    cuerpo_html: str,
    cuerpo_texto: str | None = None,
    adjuntos: list[dict] | None = None,
) -> bool:
    """Enviar email vía SMTP."""
    if not SMTP_USER or not SMTP_PASSWORD:
        # Modo desarrollo - solo log
        print(f"[EMAIL MOCK] To: {destinatario}, Subject: {asunto}")
        return True

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"] = f"{EMAIL_FROM_NAME} <{EMAIL_FROM}>"
        msg["To"] = destinatario

        if cuerpo_texto:
            msg.attach(MIMEText(cuerpo_texto, "plain", "utf-8"))
        msg.attach(MIMEText(cuerpo_html, "html", "utf-8"))

        # Adjuntos
        if adjuntos:
            for adj in adjuntos:
                part = MIMEApplication(adj["contenido"], Name=adj["nombre"])
                part["Content-Disposition"] = f'attachment; filename="{adj["nombre"]}"'
                msg.attach(part)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            if SMTP_USE_TLS:
                server.starttls()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        return True
    except Exception as e:
        print(f"Error enviando email a {destinatario}: {e}")
        return False


# ==================== TAREAS DE NOTIFICACIÓN ====================

@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.enviar_notificacion_email_task",
    queue="notificaciones",
    max_retries=3,
    default_retry_delay=60,
)
def enviar_notificacion_email_task(
    self,
    destinatario: str,
    asunto: str,
    cuerpo_html: str,
    cuerpo_texto: str | None = None,
    adjuntos: list[dict] | None = None,
) -> dict:
    """Enviar email individual."""
    try:
        resultado = asyncio.run(_enviar_email(destinatario, asunto, cuerpo_html, cuerpo_texto, adjuntos))
        return {"enviado": resultado, "destinatario": destinatario}
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.enviar_notificacion_push_task",
    queue="notificaciones",
)
def enviar_notificacion_push_task(
    self,
    usuario_id: int,
    titulo: str,
    mensaje: str,
    data: dict | None = None,
) -> dict:
    """
    Enviar notificación push (Firebase, OneSignal, etc.).
    Implementar según proveedor elegido.
    """
    # TODO: Implementar con Firebase Admin SDK o similar
    print(f"[PUSH MOCK] User: {usuario_id}, Title: {titulo}, Body: {mensaje}")
    return {"enviado": True, "usuario_id": usuario_id}


@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.notificar_cierres_proximos",
    queue="notificaciones",
)
def notificar_cierres_proximos(self, dias_antelacion: int = 3) -> dict:
    """
    Notificar a administradores sobre períodos por cerrar.
    Tarea programada diaria.
    """
    async def _notificar():
        async with get_task_db() as db:
            from app.services.periodos_service import PeriodoService
            service = PeriodoService(db)
            
            notificaciones = await service.notificar_proximos_cierres(dias_antelacion)
            
            if not notificaciones:
                return {"enviados": 0, "mensaje": "No hay períodos por cerrar"}

            # Obtener administradores
            query = select(Usuario).where(
                and_(Usuario.activo == True, Usuario.es_admin == True)
            )
            result = await db.execute(query)
            admins = result.scalars().all()

            if not admins:
                return {"enviados": 0, "mensaje": "No hay administradores configurados"}

            # Preparar email
            periodos_texto = "\n".join([
                f"• {n['periodo_nombre']} - Cierra en {n['dias_restantes']} día(s) ({n['fecha_fin']})"
                for n in notificaciones
            ])

            asunto = f"⚠️ Períodos de nómina por cerrar en {dias_antelacion} día(s)"
            cuerpo_html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6;">
                <h2 style="color: #003366;">Alerta de Cierre de Períodos</h2>
                <p>Los siguientes períodos de nómina están por cerrar:</p>
                <pre style="background: #f5f5f5; padding: 15px; border-radius: 5px;">{periodos_texto}</pre>
                <p>Por favor, complete la generación de recibos antes del cierre.</p>
                <hr>
                <small style="color: #666;">Sistema de Nómina - CLEBC</small>
            </body>
            </html>
            """
            cuerpo_texto = f"Períodos por cerrar:\n{periodos_texto}\n\nComplete la generación de recibos antes del cierre."

            enviados = 0
            for admin in admins:
                if admin.email:
                    ok = await _enviar_email(admin.email, asunto, cuerpo_html, cuerpo_texto)
                    if ok:
                        enviados += 1

            return {"enviados": enviados, "periodos_notificados": len(notificaciones)}

    try:
        return asyncio.run(_notificar())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.notificar_recibos_generados",
    queue="notificaciones",
)
def notificar_recibos_generados(self, periodo_id: int, usuario_solicitante_id: int | None = None) -> dict:
    """
    Notificar cuando se completa generación masiva de recibos.
    """
    async def _notificar():
        async with get_task_db() as db:
            # Obtener info del período
            query = select(Periodo).where(Periodo.id == periodo_id)
            result = await db.execute(query)
            periodo = result.scalar_one_or_none()
            
            if not periodo:
                return {"error": "Período no encontrado"}

            # Obtener stats
            query_rec = select(
                Recibo.estado,
                func.count(Recibo.id)
            ).where(Recibo.periodo_id == periodo_id).group_by(Recibo.estado)
            result_rec = await db.execute(query_rec)
            stats = {str(e.value): c for e, c in result_rec.all()}

            generados = stats.get("generado", 0) + stats.get("entregado", 0)
            borradores = stats.get("borrador", 0)
            anulados = stats.get("anulado", 0)

            # Notificar a solicitante si existe
            destinatarios = []
            if usuario_solicitante_id:
                query_usr = select(Usuario).where(Usuario.id == usuario_solicitante_id)
                result_usr = await db.execute(query_usr)
                usr = result_usr.scalar_one_or_none()
                if usr and usr.email:
                    destinatarios.append(usr.email)

            # También a admins
            query_admins = select(Usuario).where(
                and_(Usuario.activo == True, Usuario.es_admin == True)
            )
            result_admins = await db.execute(query_admins)
            for admin in result_admins.scalars().all():
                if admin.email and admin.email not in destinatarios:
                    destinatarios.append(admin.email)

            if not destinatarios:
                return {"enviados": 0, "mensaje": "Sin destinatarios"}

            asunto = f"✅ Generación de recibos completada - {periodo.nombre}"
            cuerpo_html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6;">
                <h2 style="color: #006600;">Generación de Recibos Completada</h2>
                <p><strong>Período:</strong> {periodo.nombre}</p>
                <table style="border-collapse: collapse; width: 100%; max-width: 400px;">
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Generados:</strong></td><td style="padding: 8px; border: 1px solid #ddd; color: #006600;"><strong>{generados}</strong></td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Borradores:</strong></td><td style="padding: 8px; border: 1px solid #ddd;">{borradores}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Anulados:</strong></td><td style="padding: 8px; border: 1px solid #ddd;">{anulados}</td></tr>
                </table>
                <p>Los recibos están disponibles en el portal.</p>
                <hr>
                <small style="color: #666;">Sistema de Nómina - CLEBC</small>
            </body>
            </html>
            """

            enviados = 0
            for email in destinatarios:
                ok = await _enviar_email(email, asunto, cuerpo_html)
                if ok:
                    enviados += 1

            return {"enviados": enviados, "generados": generados}

    from sqlalchemy import func
    return asyncio.run(_notificar())


@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.enviar_recibo_empleado_task",
    queue="notificaciones",
    max_retries=2,
)
def enviar_recibo_empleado_task(
    self,
    recibo_id: int,
    incluir_pdf: bool = True,
) -> dict:
    """
    Enviar recibo individual al empleado por email.
    """
    async def _enviar():
        async with get_task_db() as db:
            from app.services.recibos_service import ReciboService
            from app.services.pdf_generator import PDFGenerator
            
            service = ReciboService(db)
            recibo = await service.obtener_por_id(recibo_id)
            
            if not recibo:
                return {"error": "Recibo no encontrado"}

            # Obtener empleado y usuario
            query = select(Empleado, Usuario).outerjoin(
                Usuario, Empleado.usuario_id == Usuario.id
            ).where(Empleado.id == recibo.empleado_id)
            result = await db.execute(query)
            emp_usr = result.first()
            
            if not emp_usr:
                return {"error": "Empleado no encontrado"}
            
            empleado, usuario = emp_usr
            
            if not usuario or not usuario.email:
                return {"error": "Empleado sin email configurado"}

            # Generar PDF si se solicita
            adjuntos = []
            if incluir_pdf:
                pdf_gen = PDFGenerator()
                # Reconstruir detalles
                detalles = [
                    {
                        "concepto_codigo": d.concepto.codigo if d.concepto else "DESC",
                        "concepto_nombre": d.concepto.nombre if d.concepto else "Desconocido",
                        "concepto_tipo": d.concepto.tipo.value if d.concepto else "ASIGNACION",
                        "valor": d.valor,
                        "orden": d.orden,
                    }
                    for d in recibo.detalles
                ]
                pdf_path = await pdf_gen.generar_recibo_pdf(recibo, empleado, recibo.periodo, detalles)
                
                with open(pdf_path, "rb") as f:
                    pdf_content = f.read()
                
                adjuntos.append({
                    "nombre": f"recibo_{empleado.cedula}_{recibo.periodo.nombre.replace(' ', '_')}.pdf",
                    "contenido": pdf_content,
                })

            asunto = f"📄 Tu recibo de pago - {recibo.periodo.nombre}"
            cuerpo_html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6;">
                <h2 style="color: #003366;">Recibo de Pago Disponible</h2>
                <p>Estimado/a <strong>{empleado.nombres} {empleado.apellidos}</strong>,</p>
                <p>Se ha generado tu recibo de pago correspondiente a <strong>{recibo.periodo.nombre}</strong>.</p>
                <table style="border-collapse: collapse; width: 100%; max-width: 400px; margin: 20px 0;">
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Período:</strong></td><td style="padding: 8px; border: 1px solid #ddd;">{recibo.periodo.nombre}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Fecha emisión:</strong></td><td style="padding: 8px; border: 1px solid #ddd;">{recibo.fecha_emision.strftime('%d/%m/%Y')}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Total Asignaciones:</strong></td><td style="padding: 8px; border: 1px solid #ddd; color: #006600;">{recibo.total_asignaciones:,.2f}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>Total Deducciones:</strong></td><td style="padding: 8px; border: 1px solid #ddd; color: #cc0000;">{recibo.total_deducciones:,.2f}</td></tr>
                    <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong><strong>NETO A COBRAR:</strong></strong></td><td style="padding: 8px; border: 1px solid #ddd; color: #003366; font-size: 1.1em;"><strong>{recibo.neto_a_cobrar:,.2f}</strong></td></tr>
                </table>
                {"<p>El detalle completo se adjunta en formato PDF.</p>" if incluir_pdf else ""}
                <p>También puedes consultarlo en el portal del empleado.</p>
                <hr>
                <small style="color: #666;">Sistema de Nómina - CLEBC</small>
            </body>
            </html>
            """

            ok = await _enviar_email(usuario.email, asunto, cuerpo_html, adjuntos=adjuntos)
            
            # Marcar como entregado si se envió
            if ok:
                recibo.estado = EstadoRecibo.ENTREGADO
                await db.commit()
                
                await registrar_auditoria(
                    db,
                    accion="ENTREGAR_EMAIL",
                    entidad="recibos",
                    entidad_id=recibo_id,
                    detalle={"email": usuario.email}
                )

            return {"enviado": ok, "recibo_id": recibo_id, "email": usuario.email}

    try:
        return asyncio.run(_enviar())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.notificaciones_tasks.enviar_recibos_masivos_empleados_task",
    queue="notificaciones",
    max_retries=1,
)
def enviar_recibos_masivos_empleados_task(self, periodo_id: int) -> dict:
    """
    Enviar todos los recibos de un período a sus respectivos empleados.
    """
    async def _enviar_masivo():
        async with get_task_db() as db:
            query = select(Recibo).where(
                and_(
                    Recibo.periodo_id == periodo_id,
                    Recibo.estado == EstadoRecibo.GENERADO,
                )
            )
            result = await db.execute(query)
            recibos = result.scalars().all()

            from app.tasks.notificaciones_tasks import enviar_recibo_empleado_task
            
            # Lanzar tareas individuales
            for recibo in recibos:
                enviar_recibo_empleado_task.delay(recibo.id, incluir_pdf=True)

            return {"recibos_encolados": len(recibos), "periodo_id": periodo_id}

    return asyncio.run(_enviar_masivo())