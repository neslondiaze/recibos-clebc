"""
Tests unitarios para ReciboService.
SOLO persistencia cruda - usa conceptos del catálogo con valor_por_defecto.
"""
import pytest
from decimal import Decimal
from datetime import date

from app.services.recibos_service import ReciboService
from app.schemas.recibo import ReciboGenerarMasivo, ReciboFiltros
from app.models.recibo import Recibo, EstadoRecibo, ReciboDetalle
from app.models.concepto import Concepto, TipoConcepto
from app.models.empleado import Empleado
from app.models.periodo import Periodo, EstadoPeriodo


class TestReciboServiceGeneracion:
    """Tests de generación de recibos - SOLO catálogo."""

    @pytest.mark.asyncio
    async def test_generar_recibo_individual_usando_catalogo(self, db_session, test_empleado, test_periodo, test_conceptos):
        """Generar recibo usa SOLO conceptos del catálogo con valor_por_defecto > 0."""
        service = ReciboService(db_session)
        
        recibo = await service.generar_recibo(
            empleado_id=test_empleado.id,
            periodo_id=test_periodo.id,
        )
        
        assert recibo.id is not None
        assert recibo.empleado_id == test_empleado.id
        assert recibo.periodo_id == test_periodo.id
        assert recibo.estado == EstadoRecibo.GENERADO
        # Totales basados en catálogo, NO en primas del empleado
        assert recibo.total_asignaciones > 0
        assert recibo.total_deducciones > 0
        # Neto puede ser negativo si deducciones > asignaciones (comportamiento real)
        assert recibo.neto_a_cobrar is not None
        assert recibo.hash_contenido is not None
        assert len(recibo.hash_contenido) == 64  # SHA256 hex
        
        # Recargar recibo con detalles para verificar
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        result = await db_session.execute(
            select(Recibo).options(
                selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto)
            ).where(Recibo.id == recibo.id)
        )
        recibo_con_detalles = result.scalar_one()
        
        # Verificar que NO usó primas del empleado (sueldo_base, prima_prof, etc.)
        # Los detalles deben venir de conceptos del catálogo
        conceptos_codigos = [d.concepto.codigo for d in recibo_con_detalles.detalles if d.concepto]
        # Debe tener conceptos fijos del catálogo
        assert len(conceptos_codigos) > 0

    @pytest.mark.asyncio
    async def test_generar_recibo_duplicado_error(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        # Primera generación
        await service.generar_recibo(test_empleado.id, test_periodo.id)
        
        # Segunda sin forzar -> error
        with pytest.raises(ValueError, match="ya existe"):
            await service.generar_recibo(test_empleado.id, test_periodo.id)

    @pytest.mark.asyncio
    async def test_generar_recibo_forzar_regeneracion(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        # Generar original
        recibo1 = await service.generar_recibo(test_empleado.id, test_periodo.id)
        neto_original = recibo1.neto_a_cobrar
        
        # Forzar regeneración
        recibo2 = await service.generar_recibo(
            test_empleado.id, 
            test_periodo.id, 
            forzar_regeneracion=True
        )
        
        # Debe ser el mismo recibo (mismo ID) pero regenerado
        assert recibo2.id == recibo1.id
        assert recibo2.neto_a_cobrar == neto_original

    @pytest.mark.asyncio
    async def test_generar_masivo(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        data = ReciboGenerarMasivo(
            periodo_id=test_periodo.id,
            empleado_ids=[test_empleado.id],
        )
        
        stats = await service.generar_masiva(data)
        
        assert stats["total_empleados"] == 1
        assert stats["generados"] == 1
        assert stats["omitidos"] == 0
        assert stats["errores"] == 0

    @pytest.mark.asyncio
    async def test_generar_masivo_omitir_existentes(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        # Generar uno primero
        await service.generar_recibo(test_empleado.id, test_periodo.id)
        
        # Generar masivo sin forzar
        data = ReciboGenerarMasivo(periodo_id=test_periodo.id)
        stats = await service.generar_masiva(data)
        
        assert stats["omitidos"] == 1
        assert stats["generados"] == 0


class TestReciboServiceIntegridad:
    """Tests de validación de integridad (hash SHA256)."""

    @pytest.mark.asyncio
    async def test_validar_integridad_valido(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        recibo = await service.generar_recibo(test_empleado.id, test_periodo.id)
        
        ok, msg = await service.validar_integridad(recibo.id)
        
        assert ok is True
        assert "verificada" in msg.lower()

    @pytest.mark.asyncio
    async def test_validar_integridad_inexistente(self, db_session):
        service = ReciboService(db_session)
        
        ok, msg = await service.validar_integridad(99999)
        
        assert ok is False
        assert "no encontrado" in msg.lower()


class TestReciboServiceEstados:
    """Tests de cambios de estado."""

    @pytest.mark.asyncio
    async def test_anular_recibo(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        recibo = await service.generar_recibo(test_empleado.id, test_periodo.id)
        
        result = await service.anular(recibo.id, motivo="Prueba anulación")
        
        assert result is True
        
        # Verificar estado
        recibo_act = await service.obtener_por_id(recibo.id)
        assert recibo_act.estado == EstadoRecibo.ANULADO

    @pytest.mark.asyncio
    async def test_anular_ya_anulado(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        recibo = await service.generar_recibo(test_empleado.id, test_periodo.id)
        await service.anular(recibo.id)
        
        with pytest.raises(ValueError, match="ya está anulado"):
            await service.anular(recibo.id)


class TestReciboServiceListado:
    """Tests de listado y filtros."""

    @pytest.mark.asyncio
    async def test_listar_recibos(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = ReciboService(db_session)
        
        # Generar algunos recibos
        await service.generar_recibo(test_empleado.id, test_periodo.id)
        
        filtros = ReciboFiltros(page=1, page_size=10)
        recibos, total = await service.listar(filtros)
        
        assert total >= 1
        assert len(recibos) >= 1
        
        # Filtro por empleado
        filtros = ReciboFiltros(empleado_id=test_empleado.id)
        recibos, total = await service.listar(filtros)
        assert all(r.empleado_id == test_empleado.id for r in recibos)
        
        # Filtro por período
        filtros = ReciboFiltros(periodo_id=test_periodo.id)
        recibos, total = await service.listar(filtros)
        assert all(r.periodo_id == test_periodo.id for r in recibos)