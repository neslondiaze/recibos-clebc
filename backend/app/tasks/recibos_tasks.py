"""
Tareas Celery para generación de recibos (background jobs).
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select
import asyncio
import os

from app.core.config import settings
from app.models.recibo import Recibo, EstadoRecibo
from app.models.empleado import Empleado
from app.models.periodo import Periodo
from app.services.recibos_service import ReciboService
from app.services.pdf_generator import PDFGenerator
from app.services.auditoria import registrar_auditoria


# Engine y session factory para tasks (separado del request cycle)
_engine = None
_session_factory = None


def get_task_db() -> AsyncSession:
    """Obtener sesión de BD para tasks."""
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


@shared_task(
    bind=True,
    name="app.tasks.recibos_tasks.generar_recibos_masivo_task",
    queue="recibos",
    max_retries=3,
    default_retry_delay=60,
)
def generar_recibos_masivo_task(
    self,
    periodo_id: int,
    empleado_ids: list[int] | None = None,
    forzar_regeneracion: bool = False,
    generado_por: int | None = None,
) -> dict:
    """
    Generar recibos masivamente en background.
    
    Args:
        periodo_id: ID del período
        empleado_ids: Lista de IDs de empleados (None = todos activos)
        forzar_regeneracion: Regenerar si ya existen
        generado_por: ID de usuario que solicitó
    
    Returns:
        Dict con estadísticas del proceso
    """
    async def _generar():
        async with get_task_db() as db:
            service = ReciboService(db)
            
            from app.schemas.recibo import ReciboGenerarMasivo
            data = ReciboGenerarMasivo(
                periodo_id=periodo_id,
                empleado_ids=empleado_ids,
                forzar_regeneracion=forzar_regeneracion,
            )
            
            return await service.generar_masiva(data, generado_por)

    try:
        return asyncio.run(_generar())
    except Exception as exc:
        # Reintentar en caso de error transitorio
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.recibos_tasks.regenerar_recibo_task",
    queue="recibos",
    max_retries=3,
    default_retry_delay=30,
)
def regenerar_recibo_task(
    self,
    recibo_id: int,
    generado_por: int | None = None,
    motivo: str = "Regeneración desde task",
) -> dict:
    """
    Regenerar un recibo individual con auditoría completa.
    """
    async def _regenerar():
        async with get_task_db() as db:
            service = ReciboService(db)
            recibo = await service.regenerar_con_auditoria(recibo_id, generado_por, motivo)
            
            # También regenerar PDF
            pdf_path = await service.generar_pdf_individual(recibo_id)
            
            return {
                "recibo_id": recibo.id,
                "empleado_id": recibo.empleado_id,
                "periodo_id": recibo.periodo_id,
                "neto": float(recibo.neto_a_cobrar),
                "pdf_path": pdf_path,
            }

    try:
        return asyncio.run(_regenerar())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.recibos_tasks.generar_pdf_recibo_task",
    queue="recibos",
    max_retries=2,
    default_retry_delay=30,
)
def generar_pdf_recibo_task(self, recibo_id: int) -> dict:
    """
    Generar/regenerar PDF de un recibo específico.
    """
    async def _generar_pdf():
        async with get_task_db() as db:
            service = ReciboService(db)
            pdf_path = await service.generar_pdf_individual(recibo_id)
            
            # Obtener info para respuesta
            query = select(Recibo).where(Recibo.id == recibo_id)
            result = await db.execute(query)
            recibo = result.scalar_one_or_none()
            
            return {
                "recibo_id": recibo_id,
                "pdf_path": pdf_path,
                "empleado_cedula": recibo.empleado.cedula if recibo else None,
            }

    try:
        return asyncio.run(_generar_pdf())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.recibos_tasks.generar_pdfs_masivos_task",
    queue="recibos",
    max_retries=2,
    default_retry_delay=120,
)
def generar_pdfs_masivos_task(
    self,
    periodo_id: int,
    empleado_ids: list[int] | None = None,
    output_zip: str | None = None,
) -> dict:
    """
    Generar PDFs masivamente y opcionalmente empaquetar en ZIP.
    """
    async def _generar_pdfs():
        async with get_task_db() as db:
            service = ReciboService(db)
            pdf_gen = PDFGenerator()
            
            # Obtener recibos del período
            query = select(Recibo).options(
                selectinload(Recibo.empleado),
                selectinload(Recibo.periodo),
                selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
            ).where(Recibo.periodo_id == periodo_id)
            
            if empleado_ids:
                query = query.where(Recibo.empleado_id.in_(empleado_ids))
            
            query = query.where(Recibo.estado.in_([EstadoRecibo.GENERADO, EstadoRecibo.ENTREGADO]))
            result = await db.execute(query)
            recibos = result.scalars().all()
            
            recibos_data = []
            for recibo in recibos:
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
                
                pdf_path = await pdf_gen.generar_recibo_pdf(
                    recibo, recibo.empleado, recibo.periodo, detalles
                )
                recibo.archivo_pdf_path = pdf_path
                recibos_data.append({
                    "recibo": recibo,
                    "empleado": recibo.empleado,
                    "periodo": recibo.periodo,
                    "detalles": detalles,
                })
            
            await db.commit()
            
            # Generar ZIP si se solicita
            zip_path = None
            if output_zip and recibos_data:
                zip_path = await pdf_gen.generar_pdf_masivo_zip(
                    recibos_data,
                    output_zip,
                )
            
            return {
                "periodo_id": periodo_id,
                "pdfs_generados": len(recibos_data),
                "zip_path": zip_path,
            }

    try:
        return asyncio.run(_generar_pdfs())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.recibos_tasks.validar_integridad_recibos_task",
    queue="recibos",
)
def validar_integridad_recibos_task(self, periodo_id: int | None = None) -> dict:
    """
    Validar integridad (hash SHA256) de recibos.
    """
    async def _validar():
        async with get_task_db() as db:
            service = ReciboService(db)
            
            query = select(Recibo.id)
            if periodo_id:
                query = query.where(Recibo.periodo_id == periodo_id)
            
            result = await db.execute(query)
            recibo_ids = [r[0] for r in result.all()]
            
            validos = 0
            invalidos = []
            
            for rid in recibo_ids:
                ok, msg = await service.validar_integridad(rid)
                if ok:
                    validos += 1
                else:
                    invalidos.append({"recibo_id": rid, "error": msg})
            
            return {
                "total_verificados": len(recibo_ids),
                "validos": validos,
                "invalidos": len(invalidos),
                "detalle_invalidos": invalidos,
            }

    return asyncio.run(_validar())


# Import para selectinload
from sqlalchemy.orm import selectinload, joinedload
from app.models.recibo import ReciboDetalle