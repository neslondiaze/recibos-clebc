"""
Tests unitarios para PeriodoService.
"""
import pytest
from datetime import date, timedelta

from app.services.periodos_service import PeriodoService
from app.schemas.periodo import PeriodoCreate, PeriodoUpdate
from app.models.periodo import Periodo, EstadoPeriodo


class TestPeriodoServiceGeneracion:
    """Tests de generación automática de períodos."""

    @pytest.mark.asyncio
    async def test_generar_periodos_anio(self, db_session):
        service = PeriodoService(db_session)
        
        periodos = await service.generar_periodos_anio(2025)
        
        # 12 meses x 2 quincenas = 24 períodos
        assert len(periodos) == 24
        
        # Verificar estructura
        for p in periodos:
            assert p.anio == 2025
            assert 1 <= p.mes <= 12
            assert p.quincena in [1, 2]
            assert p.estado == EstadoPeriodo.ABIERTO
            assert p.fecha_inicio <= p.fecha_fin

    @pytest.mark.asyncio
    async def test_generar_periodos_anio_idempotente(self, db_session):
        service = PeriodoService(db_session)
        
        # Primera generación
        periodos1 = await service.generar_periodos_anio(2026)
        assert len(periodos1) == 24
        
        # Segunda generación (debe retornar los mismos)
        periodos2 = await service.generar_periodos_anio(2026)
        assert len(periodos2) == 24
        
        # Mismos IDs
        ids1 = {p.id for p in periodos1}
        ids2 = {p.id for p in periodos2}
        assert ids1 == ids2

    @pytest.mark.asyncio
    async def test_generar_periodo_especifico(self, db_session):
        service = PeriodoService(db_session)
        
        periodo = await service.generar_periodo_especifico(2025, 6, 2)
        
        assert periodo is not None
        assert periodo.anio == 2025
        assert periodo.mes == 6
        assert periodo.quincena == 2
        assert periodo.fecha_inicio == date(2025, 6, 16)
        assert periodo.fecha_fin == date(2025, 6, 30)

    @pytest.mark.asyncio
    async def test_validar_solapamiento(self, db_session):
        service = PeriodoService(db_session)
        
        # Crear período base
        await service.generar_periodo_especifico(2025, 1, 1)
        
        # Intentar crear que solapa
        with pytest.raises(ValueError, match="solapa"):
            await service.generar_periodo_especifico(2025, 1, 1)  # Mismo
            
        # Diferente mes no solapa
        periodo = await service.generar_periodo_especifico(2025, 2, 1)
        assert periodo is not None


class TestPeriodoServiceCierre:
    """Tests de cierre automático y manual."""

    @pytest.mark.asyncio
    async def test_cerrar_periodos_vencidos(self, db_session):
        service = PeriodoService(db_session)
        
        # Crear período vencido (fecha_fin ayer)
        ayer = date.today() - timedelta(days=1)
        periodo = Periodo(
            anio=2024,
            mes=12,
            quincena=2,
            fecha_inicio=date(2024, 12, 16),
            fecha_fin=ayer,
            estado=EstadoPeriodo.ABIERTO,
        )
        db_session.add(periodo)
        await db_session.commit()
        
        # Crear período futuro (no debe cerrar)
        manana = date.today() + timedelta(days=1)
        periodo_futuro = Periodo(
            anio=2025,
            mes=1,
            quincena=1,
            fecha_inicio=date(2025, 1, 1),
            fecha_fin=manana,
            estado=EstadoPeriodo.ABIERTO,
        )
        db_session.add(periodo_futuro)
        await db_session.commit()
        
        # Ejecutar cierre (dias_antes_cierre=0 para cerrar ya vencidos)
        cerrados = await service.cerrar_periodos_vencidos(dias_antes_cierre=0)
        
        assert len(cerrados) == 1
        assert cerrados[0].id == periodo.id
        assert cerrados[0].estado == EstadoPeriodo.CERRADO
        
        # Verificar que el futuro sigue abierto
        await db_session.refresh(periodo_futuro)
        assert periodo_futuro.estado == EstadoPeriodo.ABIERTO

    @pytest.mark.asyncio
    async def test_notificar_proximos_cierres(self, db_session):
        service = PeriodoService(db_session)
        
        # Período que cierra en 2 días
        fecha_fin = date.today() + timedelta(days=2)
        periodo = Periodo(
            anio=2025,
            mes=1,
            quincena=2,
            fecha_inicio=date(2025, 1, 16),
            fecha_fin=fecha_fin,
            estado=EstadoPeriodo.ABIERTO,
        )
        db_session.add(periodo)
        await db_session.commit()
        
        # Período que cierra en 5 días (fuera de rango default 3)
        fecha_fin2 = date.today() + timedelta(days=5)
        periodo2 = Periodo(
            anio=2025,
            mes=2,
            quincena=1,
            fecha_inicio=date(2025, 2, 1),
            fecha_fin=fecha_fin2,
            estado=EstadoPeriodo.ABIERTO,
        )
        db_session.add(periodo2)
        await db_session.commit()
        
        notificaciones = await service.notificar_proximos_cierres(dias_antelacion=3)
        
        assert len(notificaciones) == 1
        assert notificaciones[0]["periodo_id"] == periodo.id
        assert notificaciones[0]["dias_restantes"] == 2

    @pytest.mark.asyncio
    async def test_cerrar_manual(self, db_session):
        service = PeriodoService(db_session)
        
        periodo = await service.generar_periodo_especifico(2025, 3, 1)
        
        # Cerrar manualmente
        cerrado = await service.cerrar_manual(periodo.id)
        
        assert cerrado.estado == EstadoPeriodo.CERRADO
        assert cerrado.fecha_procesamiento == date.today()

    @pytest.mark.asyncio
    async def test_cerrar_manual_ya_cerrado(self, db_session):
        service = PeriodoService(db_session)
        
        periodo = await service.generar_periodo_especifico(2025, 4, 1)
        await service.cerrar_manual(periodo.id)
        
        with pytest.raises(ValueError, match="ya está cerrado"):
            await service.cerrar_manual(periodo.id)


class TestPeriodoServiceCRUD:
    """Tests de CRUD de períodos."""

    @pytest.mark.asyncio
    async def test_obtener_actual(self, db_session):
        service = PeriodoService(db_session)
        
        # Período actual
        hoy = date.today()
        # Calcular quincena actual
        quincena = 1 if hoy.day <= 15 else 2
        periodo = Periodo(
            anio=hoy.year,
            mes=hoy.month,
            quincena=quincena,
            fecha_inicio=date(hoy.year, hoy.month, 1 if quincena == 1 else 16),
            fecha_fin=date(hoy.year, hoy.month, 15 if quincena == 1 else 28),
            estado=EstadoPeriodo.ABIERTO,
        )
        db_session.add(periodo)
        await db_session.commit()
        
        actual = await service.obtener_actual()
        assert actual is not None
        assert actual.id == periodo.id

    @pytest.mark.asyncio
    async def test_listar_periodos(self, db_session):
        service = PeriodoService(db_session)
        
        await service.generar_periodos_anio(2025)
        
        periodos, total = await service.listar(page=1, page_size=10)
        assert total == 24
        assert len(periodos) == 10
        
        # Filtrar por estado
        periodos, total = await service.listar(estado=EstadoPeriodo.ABIERTO)
        assert all(p.estado == EstadoPeriodo.ABIERTO for p in periodos)

    @pytest.mark.asyncio
    async def test_actualizar_periodo(self, db_session):
        service = PeriodoService(db_session)
        
        periodo = await service.generar_periodo_especifico(2025, 5, 1)
        
        data = PeriodoUpdate(estado=EstadoPeriodo.PROCESANDO)
        actualizado = await service.actualizar(periodo.id, data)
        
        assert actualizado.estado == EstadoPeriodo.PROCESANDO

    @pytest.mark.asyncio
    async def test_actualizar_fechas_solapamiento(self, db_session):
        service = PeriodoService(db_session)
        
        p1 = await service.generar_periodo_especifico(2025, 6, 1)
        p2 = await service.generar_periodo_especifico(2025, 6, 2)
        
        # Intentar mover p1 para que solape con p2
        data = PeriodoUpdate(fecha_fin=date(2025, 6, 20))
        
        with pytest.raises(ValueError, match="solapan"):
            await service.actualizar(p1.id, data)


class TestPeriodoServiceEstadisticas:
    """Tests de estadísticas de período."""

    @pytest.mark.asyncio
    async def test_obtener_estadisticas_periodo(self, db_session):
        service = PeriodoService(db_session)
        
        periodo = await service.generar_periodo_especifico(2025, 7, 1)
        
        stats = await service.obtener_estadisticas_periodo(periodo.id)
        
        assert stats["periodo_id"] == periodo.id
        assert stats["periodo_nombre"] == periodo.nombre
        assert stats["estado_periodo"] == "abierto"
        assert stats["total_empleados_activos"] >= 0
        assert "porcentaje_completado" in stats