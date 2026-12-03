"""
Servicio de Períodos - Lógica completa de quincenas.
"""
from datetime import date, datetime, timedelta
from typing import Optional, List, Tuple
from calendar import monthrange
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.models.periodo import Periodo, EstadoPeriodo
from app.models.recibo import Recibo
from app.models.empleado import Empleado
from app.schemas.periodo import PeriodoCreate, PeriodoUpdate
from app.services.auditoria import registrar_auditoria


class PeriodoService:
    """Servicio para gestión completa de períodos quincenales."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== GENERACIÓN AUTOMÁTICA ====================

    def _calcular_fechas_quincena(self, anio: int, mes: int, quincena: int) -> Tuple[date, date]:
        """Calcular fecha inicio y fin de una quincena."""
        if quincena == 1:
            fecha_inicio = date(anio, mes, 1)
            fecha_fin = date(anio, mes, 15)
        else:
            fecha_inicio = date(anio, mes, 16)
            _, ultimo_dia = monthrange(anio, mes)
            fecha_fin = date(anio, mes, ultimo_dia)
        return fecha_inicio, fecha_fin

    async def generar_periodos_anio(self, anio: int, usuario_id: Optional[int] = None) -> List[Periodo]:
        """
        Generar todas las quincenas de un año completo (24 períodos).
        Valida solapamiento antes de crear.
        """
        periodos_creados = []
        periodos_existentes = []

        # Obtener períodos existentes del año
        query = select(Periodo).where(Periodo.anio == anio)
        result = await self.db.execute(query)
        existentes = {f"{p.mes}-{p.quincena}": p for p in result.scalars().all()}

        for mes in range(1, 13):
            for quincena in [1, 2]:
                key = f"{mes}-{quincena}"
                if key in existentes:
                    periodos_existentes.append(existentes[key])
                    continue

                fecha_inicio, fecha_fin = self._calcular_fechas_quincena(anio, mes, quincena)

                # Validar solapamiento con períodos existentes
                if await self._validar_solapamiento(fecha_inicio, fecha_fin, exclude_id=None):
                    # No debería pasar si validamos bien, pero por seguridad
                    continue

                periodo = Periodo(
                    anio=anio,
                    mes=mes,
                    quincena=quincena,
                    fecha_inicio=fecha_inicio,
                    fecha_fin=fecha_fin,
                )

                self.db.add(periodo)
                periodos_creados.append(periodo)

        if periodos_creados:
            await self.db.flush()

            for periodo in periodos_creados:
                await registrar_auditoria(
                    self.db,
                    accion="CREATE",
                    entidad="periodos",
                    entidad_id=periodo.id,
                    usuario_id=usuario_id,
                    detalle={"nombre": periodo.nombre, "anio": anio, "mes": periodo.mes, "quincena": periodo.quincena}
                )

            await self.db.commit()
            for p in periodos_creados:
                await self.db.refresh(p)

        return periodos_creados + periodos_existentes

    async def generar_periodo_especifico(
        self,
        anio: int,
        mes: int,
        quincena: int,
        usuario_id: Optional[int] = None,
    ) -> Optional[Periodo]:
        """Generar un período específico si no existe."""
        # Verificar si ya existe
        query = select(Periodo).where(
            and_(
                Periodo.anio == anio,
                Periodo.mes == mes,
                Periodo.quincena == quincena,
            )
        )
        result = await self.db.execute(query)
        existente = result.scalar_one_or_none()
        if existente:
            raise ValueError("El período se solapa con uno existente")

        fecha_inicio, fecha_fin = self._calcular_fechas_quincena(anio, mes, quincena)

        if await self._validar_solapamiento(fecha_inicio, fecha_fin):
            raise ValueError("El período se solapa con uno existente")

        periodo = Periodo(
            anio=anio,
            mes=mes,
            quincena=quincena,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )

        self.db.add(periodo)
        await self.db.flush()

        await registrar_auditoria(
            self.db,
            accion="CREATE",
            entidad="periodos",
            entidad_id=periodo.id,
            usuario_id=usuario_id,
            detalle={"nombre": periodo.nombre}
        )

        await self.db.commit()
        await self.db.refresh(periodo)
        return periodo

    # ==================== VALIDACIÓN SOLAPAMIENTO ====================

    async def _validar_solapamiento(
        self,
        fecha_inicio: date,
        fecha_fin: date,
        exclude_id: Optional[int] = None,
    ) -> bool:
        """
        Verificar si un rango de fechas se solapa con algún período existente.
        Retorna True si HAY solapamiento.
        """
        query = select(Periodo).where(
            and_(
                Periodo.fecha_inicio <= fecha_fin,
                Periodo.fecha_fin >= fecha_inicio,
            )
        )
        if exclude_id:
            query = query.where(Periodo.id != exclude_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None

    # ==================== CIERRE AUTOMÁTICO (CRON JOB) ====================

    async def cerrar_periodos_vencidos(self, dias_antes_cierre: int = 2) -> List[Periodo]:
        """
        Cerrar automáticamente períodos cuya fecha_fin ya pasó.
        Diseñado para ejecutarse como cron job diario.
        """
        hoy = date.today()
        fecha_limite = hoy - timedelta(days=dias_antes_cierre)

        query = select(Periodo).where(
            Periodo.fecha_fin <= fecha_limite,
        )
        result = await self.db.execute(query)
        periodos_vencidos = result.scalars().all()

        cerrados = []
        for periodo in periodos_vencidos:
            periodo.estado = EstadoPeriodo.CERRADO
            periodo.fecha_procesamiento = hoy
            cerrados.append(periodo)

            await registrar_auditoria(
                self.db,
                accion="CERRAR_AUTOMATICO",
                entidad="periodos",
                entidad_id=periodo.id,
                detalle={"fecha_fin": str(periodo.fecha_fin), "dias_retraso": (hoy - periodo.fecha_fin).days}
            )

        if cerrados:
            await self.db.commit()
            for p in cerrados:
                await self.db.refresh(p)

        return cerrados

    async def notificar_proximos_cierres(self, dias_antelacion: int = 3) -> List[dict]:
        """
        Obtener períodos que están por cerrarse para enviar notificaciones.
        Retorna lista de dicts con info para notificar.
        """
        hoy = date.today()
        fecha_limite = hoy + timedelta(days=dias_antelacion)

        query = select(Periodo).where(
            and_(
                Periodo.fecha_fin <= fecha_limite,
                Periodo.fecha_fin >= hoy,
            )
        ).order_by(Periodo.fecha_fin)
        result = await self.db.execute(query)
        periodos = result.scalars().all()

        notificaciones = []
        for p in periodos:
            dias_restantes = (p.fecha_fin - hoy).days
            notificaciones.append({
                "periodo_id": p.id,
                "periodo_nombre": p.nombre,
                "fecha_fin": str(p.fecha_fin),
                "dias_restantes": dias_restantes,
                "mensaje": f"El período {p.nombre} cierra en {dias_restantes} día(s) ({p.fecha_fin})",
            })

        return notificaciones

    # ==================== CRUD ====================

    async def obtener_por_id(self, periodo_id: int) -> Optional[Periodo]:
        query = select(Periodo).options(
            selectinload(Periodo.recibos)
        ).where(Periodo.id == periodo_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def obtener_actual(self) -> Optional[Periodo]:
        """Obtener período actual (el que contiene hoy)."""
        hoy = date.today()
        query = select(Periodo).where(
            and_(
                Periodo.fecha_inicio <= hoy,
                Periodo.fecha_fin >= hoy,
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def actualizar(
        self,
        periodo_id: int,
        data: PeriodoUpdate,
        usuario_id: Optional[int] = None,
    ) -> Optional[Periodo]:
        periodo = await self.obtener_por_id(periodo_id)
        if not periodo:
            return None

        # Validar fechas si cambian
        if data.fecha_inicio or data.fecha_fin:
            nueva_inicio = data.fecha_inicio or periodo.fecha_inicio
            nueva_fin = data.fecha_fin or periodo.fecha_fin
            if nueva_inicio > nueva_fin:
                raise ValueError("fecha_inicio debe ser anterior a fecha_fin")

            if await self._validar_solapamiento(nueva_inicio, nueva_fin, exclude_id=periodo_id):
                raise ValueError("Las nuevas fechas se solapan con otro período")

        # Aplicar cambios
        update_data = data.model_dump(exclude_unset=True)
        for campo, valor in update_data.items():
            setattr(periodo, campo, valor)

        await self.db.flush()

        await registrar_auditoria(
            self.db,
            accion="UPDATE",
            entidad="periodos",
            entidad_id=periodo.id,
            usuario_id=usuario_id,
            detalle=update_data
        )

        await self.db.commit()
        await self.db.refresh(periodo)
        return periodo

    async def cerrar_manual(
        self,
        periodo_id: int,
        usuario_id: Optional[int] = None,
    ) -> Optional[Periodo]:
        """Cerrar un período manualmente."""
        periodo = await self.obtener_por_id(periodo_id)
        if not periodo:
            return None

        if periodo.estado == EstadoPeriodo.CERRADO:
            raise ValueError("El período ya está cerrado")

        periodo.estado = EstadoPeriodo.CERRADO
        periodo.fecha_procesamiento = date.today()

        await self.db.flush()

        await registrar_auditoria(
            self.db,
            accion="CERRAR_MANUAL",
            entidad="periodos",
            entidad_id=periodo.id,
            usuario_id=usuario_id,
            detalle={"fecha_procesamiento": str(periodo.fecha_procesamiento)}
        )

        await self.db.commit()
        await self.db.refresh(periodo)
        return periodo

    async def listar(
        self,
        page: int = 1,
        page_size: int = 20,
        anio: Optional[int] = None,
        estado: Optional[str] = None,
    ) -> Tuple[List[Periodo], int]:
        query = select(Periodo)
        count_query = select(func.count(Periodo.id))

        if anio:
            query = query.where(Periodo.anio == anio)
            count_query = count_query.where(Periodo.anio == anio)

        if estado:
            query = query.where(Periodo.estado == estado)
            count_query = count_query.where(Periodo.estado == estado)

        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        query = query.order_by(Periodo.anio.desc(), Periodo.mes.desc(), Periodo.quincena.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        periodos = result.scalars().all()

        return list(periodos), total

    # ==================== ESTADÍSTICAS ====================

    async def obtener_estadisticas_periodo(self, periodo_id: int) -> dict:
        """Obtener estadísticas de procesamiento de un período."""
        periodo = await self.obtener_por_id(periodo_id)
        if not periodo:
            return {}

        # Contar empleados activos
        query_empleados = select(func.count(Empleado.id)).where(Empleado.activo == True)
        total_empleados = await self.db.execute(query_empleados)
        total_empleados = total_empleados.scalar_one()

        # Contar recibos por estado
        query_recibos = select(
            Recibo.estado,
            func.count(Recibo.id)
        ).where(Recibo.periodo_id == periodo_id).group_by(Recibo.estado)
        result = await self.db.execute(query_recibos)
        recibos_por_estado = {str(estado.value): count for estado, count in result.all()}

        generados = recibos_por_estado.get("generado", 0) + recibos_por_estado.get("entregado", 0)
        borradores = recibos_por_estado.get("borrador", 0)
        anulados = recibos_por_estado.get("anulado", 0)

        return {
            "periodo_id": periodo_id,
            "periodo_nombre": periodo.nombre,
            "estado_periodo": str(periodo.estado.value),
            "total_empleados_activos": total_empleados,
            "recibos_generados": generados,
            "recibos_borrador": borradores,
            "recibos_anulados": anulados,
            "pendientes": total_empleados - generados - anulados,
            "porcentaje_completado": round((generados / total_empleados * 100) if total_empleados > 0 else 0, 2),
        }