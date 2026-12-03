"""
Servicio de Recibos - Motor de generación de recibos de pago.
SOLO persistencia de datos crudos (raw data), SIN cálculos automáticos.
"""
from datetime import date, datetime
from typing import Optional, List, Tuple, Dict, Any
from decimal import Decimal
import hashlib
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, delete
from sqlalchemy.orm import selectinload, joinedload

from app.models.recibo import Recibo, ReciboDetalle, EstadoRecibo
from app.models.empleado import Empleado
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.concepto import Concepto, TipoConcepto
from app.models.auditoria import AuditoriaLog
from app.schemas.recibo import ReciboGenerarMasivo, ReciboFiltros
from app.services.auditoria import registrar_auditoria
from app.services.pdf_generator import PDFGenerator
import hashlib
import hmac
import json
import qrcode
import base64
from io import BytesIO


class ReciboService:
    """Motor de generación y gestión de recibos de pago - SOLO raw data."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.pdf_generator = PDFGenerator()

    # ==================== GENERACIÓN UNIFICADA DE DATOS DE RECIBO ====================

    def _generar_verification_code(self, recibo) -> str:
        """Generar código de verificación HMAC-SHA256 con SECRET_KEY (unificado para HTML y PDF)."""
        from app.core.config import settings
        secret_key = settings.SECRET_KEY.get_secret_value() if hasattr(settings.SECRET_KEY, 'get_secret_value') else str(settings.SECRET_KEY)
        verification_data = f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
        return hmac.new(
            secret_key.encode(),
            verification_data.encode(),
            hashlib.sha256
        ).hexdigest()[:16].upper()

    def _generar_qr_base64(self, recibo, empleado, periodo, verification_code) -> str:
        """Generar QR code en base64 con los datos requeridos (unificado para HTML y PDF)."""
        import html
        def h(text: str) -> str:
            return html.escape(str(text), quote=True)
        
        qr_data = {
            "empleado": h(f"{empleado.nombres} {empleado.apellidos}"),
            "recibo_numero": recibo.id,
            "quincena": h(periodo.nombre if periodo else "N/A"),
            "fecha_emision": recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A',
            "verification_code": verification_code,
            "hash": recibo.hash_contenido if recibo.hash_contenido else 'N/A'
        }
        qr_json = json.dumps(qr_data, separators=(',', ':'), ensure_ascii=False)
        qr = qrcode.QRCode(version=None, box_size=6, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(qr_json)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        qr_buffer = BytesIO()
        qr_img.save(qr_buffer, format='PNG')
        return base64.b64encode(qr_buffer.getvalue()).decode()

    def generar_datos_verificacion(self, recibo, empleado, periodo) -> dict:
        """Generar datos unificados de verificación (código + QR) para HTML y PDF."""
        verification_code = self._generar_verification_code(recibo)
        qr_base64 = self._generar_qr_base64(recibo, empleado, periodo, verification_code)
        return {
            "verification_code": verification_code,
            "qr_base64": qr_base64,
            "verification_data": f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
        }

    # ==================== OBTENER CONCEPTOS APLICABLES (solo catálogo) ====================

    async def _obtener_conceptos_aplicables(self, empleado: Empleado, periodo: Periodo) -> List[Dict[str, Any]]:
        """
        Obtener todos los conceptos aplicables al empleado para el período.
        SOLO usa conceptos del catálogo con valor_por_defecto > 0.
        NO usa primas del empleado (sueldo_base, prima_prof, prima_antig, prima_hijo).
        """
        # Obtener conceptos fijos del catálogo que son fijos (es_fijo=True) y tienen valor_por_defecto > 0
        query = select(Concepto).where(
            and_(
                Concepto.activo == True, 
                Concepto.es_fijo == True,
                Concepto.valor_por_defecto > 0
            )
        ).order_by(Concepto.orden)
        result = await self.db.execute(query)
        conceptos_fijos = result.scalars().all()

        conceptos_empleado = []

        for c in conceptos_fijos:
            valor = Decimal(str(c.valor_por_defecto))
            if c.formula:
                # TODO: Evaluar fórmula dinámica si se implementa
                pass

            if valor > 0:
                conceptos_empleado.append({
                    "concepto_id": c.id,
                    "codigo": c.codigo,
                    "nombre": c.nombre,
                    "tipo": c.tipo.value,
                    "valor": valor,
                    "orden": c.orden,
                    "es_fijo_empleado": False,
                })

        # Ordenar por orden
        conceptos_empleado.sort(key=lambda x: x["orden"])
        return conceptos_empleado

    # ==================== GENERACIÓN INDIVIDUAL ====================

    async def generar_recibo(
        self,
        empleado_id: int,
        periodo_id: int,
        generado_por: Optional[int] = None,
        forzar_regeneracion: bool = False,
    ) -> Recibo:
        """Generar o regenerar un recibo individual usando SOLO conceptos del catálogo."""
        # Verificar empleado y período
        empleado = await self.db.get(Empleado, empleado_id)
        if not empleado:
            raise ValueError("Empleado no encontrado")
        if not empleado.activo:
            raise ValueError("Empleado inactivo")

        periodo = await self.db.get(Periodo, periodo_id)
        if not periodo:
            raise ValueError("Período no encontrado")

        # Verificar si ya existe
        query = select(Recibo).where(
            and_(
                Recibo.empleado_id == empleado_id,
                Recibo.periodo_id == periodo_id,
            )
        )
        result = await self.db.execute(query)
        recibo_existente = result.scalar_one_or_none()

        if recibo_existente and not forzar_regeneracion:
            raise ValueError("El recibo ya existe. Use forzar_regeneracion=True para regenerar")

        # Obtener conceptos aplicables (SOLO catálogo)
        conceptos = await self._obtener_conceptos_aplicables(empleado, periodo)

        # Calcular totales desde conceptos del catálogo
        total_asignaciones = Decimal("0")
        total_deducciones = Decimal("0")
        detalles = []

        for idx, c in enumerate(conceptos):
            valor = c["valor"]
            if c["tipo"] == "ASIGNACION":
                total_asignaciones += valor
            else:
                total_deducciones += valor

            detalles.append({
                "concepto_id": c["concepto_id"],
                "concepto_codigo": c["codigo"],
                "concepto_nombre": c["nombre"],
                "concepto_tipo": c["tipo"],
                "valor": valor,
                "orden": idx + 1,
            })

        neto = total_asignaciones - total_deducciones

        if recibo_existente:
            # Regeneración: guardar estado anterior para auditoría
            estado_anterior = {
                "total_asignaciones": float(recibo_existente.total_asignaciones),
                "total_deducciones": float(recibo_existente.total_deducciones),
                "neto_a_cobrar": float(recibo_existente.neto_a_cobrar),
                "ajuste_centavos": float(recibo_existente.ajuste_centavos),
                "estado": recibo_existente.estado.value,
                "hash_anterior": recibo_existente.hash_contenido,
            }

            # Eliminar detalles antiguos
            await self.db.execute(
                delete(ReciboDetalle).where(ReciboDetalle.recibo_id == recibo_existente.id)
            )

            recibo = recibo_existente
            accion = "REGENERAR"
        else:
            estado_anterior = None
            recibo = Recibo(
                empleado_id=empleado_id,
                periodo_id=periodo_id,
                fecha_emision=date.today(),
                generado_por=generado_por,
                estado=EstadoRecibo.GENERADO,
            )
            self.db.add(recibo)
            accion = "GENERAR"

        # Actualizar recibo
        recibo.total_asignaciones = total_asignaciones
        recibo.total_deducciones = total_deducciones
        recibo.neto_a_cobrar = neto
        recibo.ajuste_centavos = Decimal("0")
        recibo.estado = EstadoRecibo.GENERADO
        recibo.generado_por = generado_por
        recibo.actualizado_en = datetime.utcnow()

        await self.db.flush()

        # Crear detalles
        for det in detalles:
            detalle = ReciboDetalle(
                recibo_id=recibo.id,
                concepto_id=det["concepto_id"],
                valor=det["valor"],
                orden=det["orden"],
            )
            self.db.add(detalle)

        await self.db.flush()

        # Calcular hash de integridad
        hash_data = {
            "empleado_id": empleado_id,
            "periodo_id": periodo_id,
            "total_asignaciones": str(total_asignaciones.quantize(Decimal("0.01"))),
            "total_deducciones": str(total_deducciones.quantize(Decimal("0.01"))),
            "neto_a_cobrar": str(neto.quantize(Decimal("0.01"))),
            "ajuste_centavos": "0.00",
            "detalles": [
                {
                    "concepto_codigo": d["concepto_codigo"],
                    "valor": str(d["valor"]),
                    "tipo": d["concepto_tipo"],
                }
                for d in detalles
            ],
        }
        recibo.hash_contenido = self._calcular_hash_contenido(hash_data)

        await self.db.flush()

        # Generar PDF
        pdf_path = await self.pdf_generator.generar_recibo_pdf(recibo, empleado, periodo, detalles)
        recibo.archivo_pdf_path = pdf_path

        await self.db.flush()

        # Auditoría
        detalle_auditoria = {
            "empleado": empleado.nombre_completo,
            "cedula": empleado.cedula,
            "periodo": periodo.nombre,
            "total_asignaciones": float(total_asignaciones),
            "total_deducciones": float(total_deducciones),
            "neto": float(neto),
        }
        if estado_anterior:
            detalle_auditoria["estado_anterior"] = estado_anterior

        await registrar_auditoria(
            self.db,
            accion=accion,
            entidad="recibos",
            entidad_id=recibo.id,
            usuario_id=generado_por,
            detalle=detalle_auditoria
        )

        await self.db.commit()
        await self.db.refresh(recibo)
        return recibo

    def _calcular_hash_contenido(self, recibo_data: dict) -> str:
        """Calcular SHA256 del contenido del recibo para integridad."""
        # Serializar datos determinísticamente
        contenido = json.dumps(recibo_data, sort_keys=True, default=str)
        return hashlib.sha256(contenido.encode()).hexdigest()

    # ==================== GENERACIÓN MASIVA ====================

    async def generar_masiva(
        self,
        data: ReciboGenerarMasivo,
        generado_por: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Generar recibos masivamente para un período.
        Retorna estadísticas del proceso.
        """
        periodo = await self.db.get(Periodo, data.periodo_id)
        if not periodo:
            raise ValueError("Período no encontrado")

        # Validar que el período no esté cerrado
        if periodo.estado == EstadoPeriodo.CERRADO:
            raise ValueError(f"El período {periodo.nombre} está cerrado y no permite generar recibos")

        # Obtener empleados a procesar
        if data.empleado_ids:
            query = select(Empleado).where(
                and_(
                    Empleado.id.in_(data.empleado_ids),
                    Empleado.activo == True,
                )
            )
        else:
            query = select(Empleado).where(Empleado.activo == True)

        result = await self.db.execute(query)
        empleados = result.scalars().all()

        estadisticas = {
            "periodo_id": data.periodo_id,
            "periodo_nombre": periodo.nombre,
            "total_empleados": len(empleados),
            "generados": 0,
            "omitidos": 0,
            "errores": 0,
            "detalle_errores": [],
        }

        for empleado in empleados:
            try:
                # Verificar si ya existe
                query_existe = select(Recibo).where(
                    and_(
                        Recibo.empleado_id == empleado.id,
                        Recibo.periodo_id == data.periodo_id,
                    )
                )
                result_existe = await self.db.execute(query_existe)
                existe = result_existe.scalar_one_or_none()

                if existe and not data.forzar_regeneracion:
                    estadisticas["omitidos"] += 1
                    continue

                await self.generar_recibo(
                    empleado_id=empleado.id,
                    periodo_id=data.periodo_id,
                    generado_por=generado_por,
                    forzar_regeneracion=data.forzar_regeneracion,
                )
                estadisticas["generados"] += 1

            except Exception as e:
                estadisticas["errores"] += 1
                estadisticas["detalle_errores"].append({
                    "empleado_id": empleado.id,
                    "empleado": empleado.nombre_completo,
                    "error": str(e),
                })

        return estadisticas

    # ==================== VALIDACIÓN INTEGRIDAD ====================

    async def validar_integridad(self, recibo_id: int) -> Tuple[bool, str]:
        """Validar integridad del recibo via hash SHA256."""
        query = select(Recibo).options(
            selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
            joinedload(Recibo.empleado),
            joinedload(Recibo.periodo),
        ).where(Recibo.id == recibo_id)
        result = await self.db.execute(query)
        recibo = result.scalar_one_or_none()

        if not recibo:
            return False, "Recibo no encontrado"

        # Recalcular hash
        hash_data = {
            "empleado_id": recibo.empleado_id,
            "periodo_id": recibo.periodo_id,
            "total_asignaciones": str(Decimal(str(recibo.total_asignaciones)).quantize(Decimal("0.01"))),
            "total_deducciones": str(Decimal(str(recibo.total_deducciones)).quantize(Decimal("0.01"))),
            "neto_a_cobrar": str(Decimal(str(recibo.neto_a_cobrar)).quantize(Decimal("0.01"))),
            "ajuste_centavos": str(Decimal(str(recibo.ajuste_centavos)).quantize(Decimal("0.01"))),
            "detalles": [
                {
                    "concepto_codigo": d.concepto.codigo if d.concepto else "DESCONOCIDO",
                    "valor": str(d.valor),
                    "tipo": d.concepto.tipo.value if d.concepto else "UNKNOWN",
                }
                for d in recibo.detalles
            ],
        }
        hash_calculado = self._calcular_hash_contenido(hash_data)

        if recibo.hash_contenido != hash_calculado:
            return False, f"Hash mismatch: almacenado={recibo.hash_contenido[:16]}..., calculado={hash_calculado[:16]}..."

        return True, "Integridad verificada"

    # ==================== REGENERACIÓN CON AUDITORÍA ====================

    async def regenerar_con_auditoria(
        self,
        recibo_id: int,
        generado_por: Optional[int] = None,
        motivo: str = "Regeneración manual",
    ) -> Recibo:
        """Regenerar recibo preservando auditoría completa."""
        query = select(Recibo).options(
            joinedload(Recibo.empleado),
            joinedload(Recibo.periodo),
        ).where(Recibo.id == recibo_id)
        result = await self.db.execute(query)
        recibo = result.scalar_one_or_none()

        if not recibo:
            raise ValueError("Recibo no encontrado")

        return await self.generar_recibo(
            empleado_id=recibo.empleado_id,
            periodo_id=recibo.periodo_id,
            generado_por=generado_por,
            forzar_regeneracion=True,
        )

    # ==================== CONSULTAS ====================

    async def obtener_por_id(self, recibo_id: int) -> Optional[Recibo]:
        query = select(Recibo).options(
            selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
            joinedload(Recibo.empleado),
            joinedload(Recibo.periodo),
            joinedload(Recibo.generado_por_usuario),
        ).where(Recibo.id == recibo_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def listar(self, filtros: ReciboFiltros) -> Tuple[List[Recibo], int]:
        query = select(Recibo).options(
            joinedload(Recibo.empleado),
            joinedload(Recibo.periodo),
        )
        count_query = select(func.count(Recibo.id))

        if filtros.empleado_id:
            query = query.where(Recibo.empleado_id == filtros.empleado_id)
            count_query = count_query.where(Recibo.empleado_id == filtros.empleado_id)

        if filtros.periodo_id:
            query = query.where(Recibo.periodo_id == filtros.periodo_id)
            count_query = count_query.where(Recibo.periodo_id == filtros.periodo_id)

        if filtros.estado:
            query = query.where(Recibo.estado == filtros.estado)
            count_query = count_query.where(Recibo.estado == filtros.estado)

        if filtros.fecha_desde:
            query = query.where(Recibo.fecha_emision >= filtros.fecha_desde)
            count_query = count_query.where(Recibo.fecha_emision >= filtros.fecha_desde)

        if filtros.fecha_hasta:
            query = query.where(Recibo.fecha_emision <= filtros.fecha_hasta)
            count_query = count_query.where(Recibo.fecha_emision <= filtros.fecha_hasta)

        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        query = query.order_by(Recibo.creado_en.desc())
        query = query.offset((filtros.page - 1) * filtros.page_size).limit(filtros.page_size)
        result = await self.db.execute(query)
        recibos = result.scalars().all()

        return list(recibos), total

    async def anular(self, recibo_id: int, usuario_id: Optional[int] = None, motivo: str = "") -> bool:
        """Anular un recibo (cambiar estado a ANULADO)."""
        recibo = await self.obtener_por_id(recibo_id)
        if not recibo:
            return False

        if recibo.estado == EstadoRecibo.ANULADO:
            raise ValueError("El recibo ya está anulado")

        estado_anterior = recibo.estado.value
        recibo.estado = EstadoRecibo.ANULADO
        recibo.actualizado_en = datetime.utcnow()

        await registrar_auditoria(
            self.db,
            accion="ANULAR",
            entidad="recibos",
            entidad_id=recibo_id,
            usuario_id=usuario_id,
            detalle={
                "estado_anterior": estado_anterior,
                "motivo": motivo,
                "neto": float(recibo.neto_a_cobrar),
            }
        )

        await self.db.commit()
        return True

    # ==================== PDF ====================

    async def generar_pdf_individual(self, recibo_id: int) -> str:
        """Generar/regenerar PDF de un recibo específico. Retorna la ruta del archivo."""
        pdf_path = await self._generar_o_obtener_pdf_path(recibo_id)
        return pdf_path

    async def obtener_pdf_bytes(self, recibo_id: int) -> bytes:
        """Obtener bytes del PDF (genera si no existe). Para descarga directa."""
        pdf_path = await self._generar_o_obtener_pdf_path(recibo_id)
        with open(pdf_path, "rb") as f:
            return f.read()

    async def _generar_o_obtener_pdf_path(self, recibo_id: int) -> str:
        """Lógica unificada: obtener ruta PDF, generando si no existe."""
        recibo = await self.obtener_por_id(recibo_id)
        if not recibo:
            raise ValueError("Recibo no encontrado")

        if not recibo.archivo_pdf_path:
            # Reconstruir detalles para PDF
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

            pdf_path = await self.pdf_generator.generar_recibo_pdf(
                recibo, recibo.empleado, recibo.periodo, detalles
            )

            recibo.archivo_pdf_path = pdf_path
            await self.db.commit()
        else:
            pdf_path = recibo.archivo_pdf_path

        return pdf_path

    async def generar_pdf_masivo(self, periodo_id: int, empleado_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """Generar PDFs masivamente (para background job)."""
        # Similar a generar_masiva pero solo PDF
        pass  # Implementar si necesario para job en background