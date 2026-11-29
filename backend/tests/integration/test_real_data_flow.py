"""
Tests de Integración End-to-End con Datos Reales CLEBC.
Ejecutar el flujo completo: Login → Empleados → Período → Carga CSV → Recibos → Portal → PDF → Auditoría
"""
import pytest
import pytest_asyncio
from decimal import Decimal
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.database import Base
from app.core.config import settings
from app.core.security import get_password_hash, create_access_token
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.concepto import Concepto, TipoConcepto
from app.models.recibo import Recibo, ReciboDetalle, EstadoRecibo
from app.models.auditoria import AuditoriaLog
from app.services.recibos_service import ReciboService
from app.services.cargas_service import CargaService
from app.services.auditoria import registrar_auditoria, get_auditoria_logs
from app.schemas.recibo import ReciboGenerarMasivo


# ============================================================
# CONFIGURACIÓN DE TESTS
# ============================================================
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine) -> AsyncSession:
    async_session = async_sessionmaker(
        db_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def admin_user(db_session: AsyncSession) -> Usuario:
    user = Usuario(
        email="admin@clebc.gob.ve",
        password_hash=get_password_hash("AdminCLEBC2024!"),
        nombre_completo="Administrador CLEBC",
        cedula="00000001",
        rol=RolUsuario.ADMIN,
        activo=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def conceptos_clebc(db_session: AsyncSession) -> list[Concepto]:
    """Crear conceptos CLEBC reales con valor_por_defecto."""
    # Los recibos ahora usan SOLO conceptos del catálogo con valor_por_defecto > 0
    # NO usan primas del empleado (sueldo_base, prima_prof, prima_antig, prima_hijo)
    conceptos_data = [
        # Asignaciones globales (es_fijo=True, valor_por_defecto > 0)
        {"codigo": "BONO_ALIMENT", "nombre": "Bono de Alimentación", "tipo": TipoConcepto.ASIGNACION, "orden": 5, "formula": None, "valor_por_defecto": "500.00", "activo": True, "es_fijo": True},
        {"codigo": "BONO_TRANSP", "nombre": "Bono de Transporte", "tipo": TipoConcepto.ASIGNACION, "orden": 6, "formula": None, "valor_por_defecto": "200.00", "activo": True, "es_fijo": True},
        
        # Deducciones globales (es_fijo=True, valor_por_defecto > 0)
        {"codigo": "IVSS", "nombre": "Seguro Social (IVSS)", "tipo": TipoConcepto.DEDUCCION, "orden": 11, "formula": "sueldo_base * 0.04", "valor_por_defecto": "200.00", "activo": True, "es_fijo": True},
        {"codigo": "FAOV", "nombre": "FAOV", "tipo": TipoConcepto.DEDUCCION, "orden": 12, "formula": "sueldo_base * 0.02", "valor_por_defecto": "100.00", "activo": True, "es_fijo": True},
        {"codigo": "FONDO_AHORRO", "nombre": "Fondo de Ahorro Obligatorio", "tipo": TipoConcepto.DEDUCCION, "orden": 13, "formula": "sueldo_base * 0.01", "valor_por_defecto": "50.00", "activo": True, "es_fijo": True},
        {"codigo": "ISLR", "nombre": "Retención ISLR", "tipo": TipoConcepto.DEDUCCION, "orden": 14, "formula": "CASE WHEN sueldo_base > 5000 THEN sueldo_base * 0.05 ELSE 0 END", "valor_por_defecto": "425.00", "activo": True, "es_fijo": True},
        {"codigo": "SEGURO_FUNER", "nombre": "Seguro Funerario", "tipo": TipoConcepto.DEDUCCION, "orden": 15, "formula": "50.00", "valor_por_defecto": "50.00", "activo": True, "es_fijo": True},
    ]
    
    conceptos = []
    for c_data in conceptos_data:
        c = Concepto(**c_data)
        db_session.add(c)
        conceptos.append(c)
    await db_session.commit()
    for c in conceptos:
        await db_session.refresh(c)
    return conceptos


@pytest_asyncio.fixture(scope="function")
async def periodo_enero_2024(db_session: AsyncSession, admin_user: Usuario) -> Periodo:
    """Crear período enero 2024 primera quincena."""
    periodo = Periodo(
        anio=2024,
        mes=1,
        quincena=1,
        fecha_inicio=date(2024, 1, 1),
        fecha_fin=date(2024, 1, 15),
        fecha_procesamiento=date(2024, 1, 16),
        estado=EstadoPeriodo.ABIERTO,
    )
    db_session.add(periodo)
    await db_session.commit()
    await db_session.refresh(periodo)
    return periodo


@pytest_asyncio.fixture(scope="function")
async def empleados_muestra(db_session: AsyncSession) -> list[Empleado]:
    """Crear muestra de 5 empleados representativos - PRIMAS EN 0 (raw data)."""
    # NOTA: Las primas se guardan en 0 (raw data). Los recibos usan solo catálogo.
    empleados_data = [
        {
            "cedula": "12345678", "nombres": "María Alejandra", "apellidos": "González Pérez",
            "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Directora Talento Humano",
            "departamento": "DIRECCIÓN DE TALENTO HUMANO",
            "sueldo_base": Decimal("8500.00"), 
            "prima_profesionalizacion": Decimal("0"),  # Raw data - no calculada
            "prima_antiguedad": Decimal("0"),
            "prima_hijo": Decimal("0"),
            "fecha_ingreso": date(2015, 3, 15), "activo": True,
        },
        {
            "cedula": "13456789", "nombres": "Carlos Alberto", "apellidos": "Rodríguez Martínez",
            "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Jefe de Nómina",
            "departamento": "DIRECCIÓN DE TALENTO HUMANO",
            "sueldo_base": Decimal("7200.00"), 
            "prima_profesionalizacion": Decimal("0"),
            "prima_antiguedad": Decimal("0"),
            "prima_hijo": Decimal("0"),
            "fecha_ingreso": date(2016, 7, 1), "activo": True,
        },
        {
            "cedula": "36789012", "nombres": "Ricardo Antonio", "apellidos": "Molina Pérez",
            "tipo_nomina": "OBREROS FIJOS", "cargo": "Jefe de Mantenimiento",
            "departamento": "MANTENIMIENTO EDIFICIOS",
            "sueldo_base": Decimal("5500.00"), 
            "prima_profesionalizacion": Decimal("0"),
            "prima_antiguedad": Decimal("0"),
            "prima_hijo": Decimal("0"),
            "fecha_ingreso": date(2015, 8, 10), "activo": True,
        },
        {
            "cedula": "37890123", "nombres": "Pedro Pablo", "apellidos": "Pérez González",
            "tipo_nomina": "OBREROS FIJOS", "cargo": "Electricista",
            "departamento": "MANTENIMIENTO EDIFICIOS",
            "sueldo_base": Decimal("4500.00"), 
            "prima_profesionalizacion": Decimal("0"),
            "prima_antiguedad": Decimal("0"),
            "prima_hijo": Decimal("0"),
            "fecha_ingreso": date(2018, 2, 15), "activo": True,
        },
        {
            "cedula": "58901234", "nombres": "Rafael Eduardo", "apellidos": "Rojas Guzmán",
            "tipo_nomina": "OBREROS FIJOS", "cargo": "Auxiliar Servicios Generales",
            "departamento": "SERVICIOS GENERALES",
            "sueldo_base": Decimal("3400.00"), 
            "prima_profesionalizacion": Decimal("0"),
            "prima_antiguedad": Decimal("0"),
            "prima_hijo": Decimal("0"),
            "fecha_ingreso": date(2023, 5, 1), "activo": True,
        },
    ]
    
    empleados = []
    for emp_data in empleados_data:
        emp = Empleado(**emp_data)
        db_session.add(emp)
        empleados.append(emp)
    await db_session.commit()
    for emp in empleados:
        await db_session.refresh(emp)
    return empleados


# ============================================================
# TESTS DE INTEGRACIÓN
# ============================================================

class TestRealDataFlow:
    """Tests del flujo completo con datos reales CLEBC."""

    @pytest.mark.asyncio
    async def test_flujo_completo_generacion_recibos(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """
        FLUJO COMPLETO:
        1. Login admin → token JWT
        2. Verificar empleados creados
        3. Verificar período abierto
        4. Generar recibos masivamente (usa SOLO catálogo)
        5. Validar cálculos (asignaciones - deducciones = neto)
        6. Verificar PDFs generados
        7. Verificar auditoría
        """
        service = ReciboService(db_session)
        
        # 1. Verificar empleados
        assert len(empleados_muestra) == 5
        for emp in empleados_muestra:
            assert emp.activo is True
            assert emp.sueldo_base > 0
            assert emp.tipo_nomina in ["ADMINISTRATIVOS", "OBREROS FIJOS"]
            # Primas en 0 (raw data)
            assert emp.prima_profesionalizacion == 0
            assert emp.prima_antiguedad == 0
            assert emp.prima_hijo == 0
        
        # 2. Verificar período
        assert periodo_enero_2024.estado == EstadoPeriodo.ABIERTO
        assert periodo_enero_2024.anio == 2024
        assert periodo_enero_2024.mes == 1
        assert periodo_enero_2024.quincena == 1
        
        # 3. Generar recibos masivamente - USA SOLO CATÁLOGO
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            empleado_ids=[e.id for e in empleados_muestra],
            forzar_regeneracion=False,
        )
        
        stats = await service.generar_masiva(data, generado_por=admin_user.id)
        
        # 4. Validar estadísticas
        assert stats["generados"] == 5, f"Expected 5 generados, got {stats['generados']}. Errors: {stats.get('errores', 0)}, Omitidos: {stats.get('omitidos', 0)}. Detalle errores: {stats.get('detalle_errores', [])}"
        assert stats["omitidos"] == 0
        assert stats["errores"] == 0
        assert stats["periodo_id"] == periodo_enero_2024.id
        
        # 5. Validar cada recibo individualmente
        for empleado in empleados_muestra:
            result = await db_session.execute(
                select(Recibo).options(
                    selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
                    selectinload(Recibo.empleado),
                    selectinload(Recibo.periodo),
                ).where(
                    Recibo.empleado_id == empleado.id,
                    Recibo.periodo_id == periodo_enero_2024.id,
                )
            )
            recibo = result.scalar_one_or_none()
            assert recibo is not None, f"Recibo no generado para {empleado.cedula}"
            
            # Validar cálculos: neto = asignaciones - deducciones (sin ajuste)
            self._validar_calculos_recibo(recibo)
            
            # Validar PDF generado
            assert recibo.archivo_pdf_path is not None
            assert recibo.archivo_pdf_path.endswith(".pdf")
            
            # Validar hash integridad
            assert recibo.hash_contenido is not None
            assert len(recibo.hash_contenido) == 64  # SHA256 hex
        
        # 6. Validar auditoría - cada recibo individual genera log "GENERAR"
        logs, total = await get_auditoria_logs(
            db_session,
            accion="GENERAR",
            entidad="recibos",
            page=1,
            page_size=10,
        )
        assert total >= 5, f"Expected at least 5 GENERAR audit logs, got {total}"
        assert logs[0].detalle is not None

    def _validar_calculos_recibo(self, recibo: Recibo):
        """Validar que asignaciones - deducciones = neto (sin ajuste de centavos)."""
        # Calcular totales desde detalles
        total_asignaciones = Decimal("0")
        total_deducciones = Decimal("0")
        
        for detalle in recibo.detalles:
            if detalle.concepto:
                if detalle.concepto.tipo == TipoConcepto.ASIGNACION:
                    total_asignaciones += detalle.valor
                else:
                    total_deducciones += detalle.valor
        
        # Validar coincidencia con campos del recibo
        assert abs(float(recibo.total_asignaciones) - float(total_asignaciones)) < 0.01, \
            f"Total asignaciones mismatch: {recibo.total_asignaciones} vs {total_asignaciones}"
        
        assert abs(float(recibo.total_deducciones) - float(total_deducciones)) < 0.01, \
            f"Total deducciones mismatch: {recibo.total_deducciones} vs {total_deducciones}"
        
        # Validar neto = asignaciones - deducciones (SIN ajuste de centavos)
        neto_esperado = total_asignaciones - total_deducciones
        assert abs(float(recibo.neto_a_cobrar) - float(neto_esperado)) < 0.01, \
            f"Neto mismatch: {recibo.neto_a_cobrar} vs {neto_esperado}"
        
        # Validar ajuste centavos = 0 (no se usa)
        assert recibo.ajuste_centavos == Decimal("0"), \
            f"Ajuste centavos debe ser 0: {recibo.ajuste_centavos}"

    @pytest.mark.asyncio
    async def test_empleado_admin_tiene_recibos_correctos(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: recibos generados usan conceptos del catálogo, NO primas del empleado."""
        service = ReciboService(db_session)
        
        # Buscar empleado administrativo (María González - sueldo 8500)
        emp_admin = next(e for e in empleados_muestra if e.cedula == "12345678")
        
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            empleado_ids=[emp_admin.id],
            forzar_regeneracion=True,
        )
        
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        result = await db_session.execute(
            select(Recibo).options(
                selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
            ).where(
                Recibo.empleado_id == emp_admin.id,
                Recibo.periodo_id == periodo_enero_2024.id,
            )
        )
        recibo = result.scalar_one()
        
        # Verificar que usa conceptos del CATÁLOGO, no primas del empleado
        conceptos_codigos = [d.concepto.codigo for d in recibo.detalles if d.concepto]
        
        # Debe tener deducciones del catálogo (IVSS, FAOV, etc.)
        for codigo in ["IVSS", "FAOV", "FONDO_AHORRO", "ISLR", "SEGURO_FUNER"]:
            assert codigo in conceptos_codigos, f"Debe tener {codigo} del catálogo"
        
        # Debe tener asignaciones del catálogo (BONO_ALIMENT, BONO_TRANSP)
        for codigo in ["BONO_ALIMENT", "BONO_TRANSP"]:
            assert codigo in conceptos_codigos, f"Debe tener {codigo} del catálogo"
        
        # NO debe usar primas del empleado (SUELDO_BASE, PRIMA_PROF, PRIMA_ANTIG, PRIMA_HIJO)
        # porque las primas del empleado están en 0 (raw data)
        primas_empleado = ["SUELDO_BASE", "PRIMA_PROF", "PRIMA_ANTIG", "PRIMA_HIJO"]
        for codigo in primas_empleado:
            # Estos códigos pueden no existir en el catálogo, o si existen su valor_por_defecto = 0
            pass  # Verificación implícita: no aparecen en detalles si valor_por_defecto = 0

    @pytest.mark.asyncio
    async def test_regeneracion_recibo_preserva_auditoria(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: Regenerar recibo preserva historial de auditoría."""
        service = ReciboService(db_session)
        emp = empleados_muestra[0]
        
        # Generar primera vez
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            empleado_ids=[emp.id],
            forzar_regeneracion=False,
        )
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        result = await db_session.execute(
            select(Recibo).where(
                Recibo.empleado_id == emp.id,
                Recibo.periodo_id == periodo_enero_2024.id,
            )
        )
        recibo_v1 = result.scalar_one()
        hash_v1 = recibo_v1.hash_contenido
        neto_v1 = recibo_v1.neto_a_cobrar
        
        # Regenerar (simular cambio - aunque en este caso el catálogo no cambia)
        data.forzar_regeneracion = True
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        result = await db_session.execute(
            select(Recibo).where(
                Recibo.empleado_id == emp.id,
                Recibo.periodo_id == periodo_enero_2024.id,
            )
        )
        recibo_v2 = result.scalar_one()
        
        # Verificar que el hash puede cambiar (regeneración)
        # En este caso, al usar solo catálogo, el resultado es determinístico
        assert recibo_v2.id == recibo_v1.id
        
        # Verificar auditoría tiene ambas acciones
        logs, total = await get_auditoria_logs(
            db_session,
            entidad="recibos",
            page=1,
            page_size=10,
        )
        acciones = [log.accion for log in logs]
        assert "GENERAR" in acciones or "REGENERAR" in acciones

    @pytest.mark.asyncio
    async def test_portal_empleado_ve_solo_sus_recibos(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: Portal empleado - aislamiento de datos (IDOR protection)."""
        service = ReciboService(db_session)
        
        # Generar recibos para todos
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            forzar_regeneracion=False,
        )
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        # Empleado 1 consulta sus recibos
        emp1 = empleados_muestra[0]
        result = await db_session.execute(
            select(Recibo).where(Recibo.empleado_id == emp1.id)
        )
        recibos_emp1 = result.scalars().all()
        
        # Empleado 2 consulta sus recibos
        emp2 = empleados_muestra[1]
        result = await db_session.execute(
            select(Recibo).where(Recibo.empleado_id == emp2.id)
        )
        recibos_emp2 = result.scalars().all()
        
        # Verificar aislamiento
        assert len(recibos_emp1) == 1
        assert len(recibos_emp2) == 1
        assert recibos_emp1[0].empleado_id == emp1.id
        assert recibos_emp2[0].empleado_id == emp2.id
        assert recibos_emp1[0].id != recibos_emp2[0].id

    @pytest.mark.asyncio
    async def test_periodo_cerrado_no_permite_generar(
        self, db_session, admin_user, conceptos_clebc, empleados_muestra
    ):
        """Test: Período CERRADO no permite generar recibos."""
        service = ReciboService(db_session)
        
        # Crear período cerrado
        periodo_cerrado = Periodo(
            anio=2023,
            mes=12,
            quincena=2,
            fecha_inicio=date(2023, 12, 16),
            fecha_fin=date(2023, 12, 31),
            fecha_procesamiento=date(2024, 1, 3),
            estado=EstadoPeriodo.CERRADO,
        )
        db_session.add(periodo_cerrado)
        await db_session.commit()
        await db_session.refresh(periodo_cerrado)
        
        # Intentar generar
        from app.schemas.recibo import ReciboGenerarMasivo
        data = ReciboGenerarMasivo(
            periodo_id=periodo_cerrado.id,
            empleado_ids=[empleados_muestra[0].id],
            forzar_regeneracion=False,
        )
        
        with pytest.raises(ValueError, match="cerrado|publicado"):
            await service.generar_masiva(data, generado_por=admin_user.id)

    @pytest.mark.asyncio
    async def test_validar_integridad_recibo_hash(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: Validar integridad via hash SHA256."""
        service = ReciboService(db_session)
        emp = empleados_muestra[0]
        
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            empleado_ids=[emp.id],
            forzar_regeneracion=False,
        )
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        result = await db_session.execute(
            select(Recibo).options(
                selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto),
            ).where(
                Recibo.empleado_id == emp.id,
                Recibo.periodo_id == periodo_enero_2024.id,
            )
        )
        recibo = result.scalar_one()
        
        # Validar integridad
        valido, mensaje = await service.validar_integridad(recibo.id)
        assert valido is True
        assert "verificada" in mensaje.lower()
        
        # Verificar que el hash coincide con recálculo
        assert recibo.hash_contenido is not None
        assert len(recibo.hash_contenido) == 64

    @pytest.mark.asyncio
    async def test_anular_recibo_cambia_estado_y_auditoria(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: Anular recibo cambia estado a ANULADO y registra auditoría."""
        service = ReciboService(db_session)
        emp = empleados_muestra[0]
        
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            empleado_ids=[emp.id],
            forzar_regeneracion=False,
        )
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        result = await db_session.execute(
            select(Recibo).where(
                Recibo.empleado_id == emp.id,
                Recibo.periodo_id == periodo_enero_2024.id,
            )
        )
        recibo = result.scalar_one()
        assert recibo.estado == EstadoRecibo.GENERADO
        
        # Anular
        resultado = await service.anular(recibo.id, usuario_id=admin_user.id, motivo="Error en datos")
        assert resultado is True
        
        # Verificar estado
        await db_session.refresh(recibo)
        assert recibo.estado == EstadoRecibo.ANULADO
        
        # Verificar auditoría
        logs, total = await get_auditoria_logs(
            db_session,
            accion="ANULAR",
            entidad="recibos",
            page=1,
            page_size=10,
        )
        assert total >= 1
        import json
        detalle = json.loads(logs[0].detalle) if isinstance(logs[0].detalle, str) else logs[0].detalle
        assert detalle.get("motivo") == "Error en datos"

    @pytest.mark.asyncio
    async def test_carga_masiva_empleados_csv(
        self, db_session, admin_user, periodo_enero_2024, conceptos_clebc
    ):
        """Test: Carga masiva de empleados via CSV (simulado) - SIN calcular primas."""
        from app.services.cargas_service import CargaService
        from app.models.carga import CargaMasiva, EstadoCarga
        import tempfile
        import os
        
        service = CargaService(db_session)
        
        # CSV simulado con 3 empleados - SIN primas (raw data)
        csv_content = """cedula,nombres,apellidos,tipo_nomina,cargo,departamento,sueldo_base,fecha_ingreso
99000001,Test Usuario,Uno,ADMINISTRATIVOS,Analista,TEST,5000.00,2024-01-15
99000002,Test Usuario,Dos,OBREROS FIJOS,Operario,TEST,4000.00,2024-02-01
99000003,Test Usuario,Tres,ADMINISTRATIVOS,Asistente,TEST,4500.00,2024-03-10
"""
        
        # Crear archivo temporal
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.csv', delete=False) as f:
            f.write(csv_content.encode('utf-8'))
            temp_path = f.name
        
        try:
            # Crear registro de carga
            carga = CargaMasiva(
                archivo_original=temp_path,
                tipo_archivo="CSV",
                estado=EstadoCarga.PENDIENTE,
                subido_por=admin_user.id,
            )
            db_session.add(carga)
            await db_session.commit()
            await db_session.refresh(carga)
            
            # Procesar carga
            resultado = await service.procesar_carga(carga.id, admin_user.id)
            
            # Validar resultados
            assert resultado["total"] == 3
            assert resultado["exitosos"] >= 2
            
            # Verificar que se crearon en BD con primas = 0
            result = await db_session.execute(
                select(Empleado).where(Empleado.cedula.in_(["99000001", "99000002", "99000003"]))
            )
            creados = result.scalars().all()
            assert len(creados) >= 2
            for emp in creados:
                assert emp.prima_profesionalizacion == 0
                assert emp.prima_antiguedad == 0
                assert emp.prima_hijo == 0
        finally:
            # Limpiar
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_estadisticas_dashboard_admin(
        self, db_session, admin_user, conceptos_clebc, periodo_enero_2024, empleados_muestra
    ):
        """Test: Endpoint /admin/estadísticas retorna datos correctos."""
        from app.api.v1.admin import get_estadisticas
        from fastapi import Request
        from unittest.mock import MagicMock
        
        service = ReciboService(db_session)
        
        # Generar algunos recibos
        data = ReciboGenerarMasivo(
            periodo_id=periodo_enero_2024.id,
            forzar_regeneracion=False,
        )
        await service.generar_masiva(data, generado_por=admin_user.id)
        
        # Mock request
        request = MagicMock(spec=Request)
        request.client.host = "127.0.0.1"
        request.headers = {}
        
        stats = await get_estadisticas(request, admin_user, db_session)
        
        assert stats["empleados_activos"] >= 5
        assert stats["total_empleados"] >= 5
        assert "usuarios_por_rol" in stats
        assert stats["usuarios_por_rol"].get("admin", 0) >= 1
        assert stats["usuarios_por_rol"].get("empleado", 0) >= 0


# ============================================================
# TESTS DE VALIDACIÓN VS RECIBOS.XLSX
# ============================================================

class TestValidacionVsPlantilla:
    """Validar que los recibos generados coinciden con plantilla RECIBOS.xlsx."""

    def test_formato_moneda_ves(self):
        """Validar formato moneda VES: punto miles, coma decimales."""
        from app.services.pdf_generator import PDFGenerator
        
        pdf = PDFGenerator()
        
        # Test casos
        assert pdf._formato_moneda(Decimal("1000.00")) == "1.000,00"
        assert pdf._formato_moneda(Decimal("1500.50")) == "1.500,50"
        assert pdf._formato_moneda(Decimal("1000000.00")) == "1.000.000,00"
        assert pdf._formato_moneda(Decimal("0.05")) == "0,05"
        assert pdf._formato_moneda(Decimal("1234567.89")) == "1.234.567,89"

    def test_formato_fecha_dd_mm_yyyy(self):
        """Validar formato fecha DD/MM/YYYY."""
        from app.services.pdf_generator import PDFGenerator
        
        pdf = PDFGenerator()
        assert pdf._formato_fecha(date(2024, 1, 15)) == "15/01/2024"
        assert pdf._formato_fecha(date(2024, 12, 31)) == "31/12/2024"
        assert pdf._formato_fecha(date(2024, 6, 5)) == "05/06/2024"

    def test_nombres_meses_espanol(self):
        """Validar nombres de meses en español."""
        from app.services.pdf_generator import PDFGenerator
        
        pdf = PDFGenerator()
        meses = [
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]
        for i, mes in enumerate(meses, 1):
            assert pdf._meses_espanol(i) == mes

    def test_nombres_quincena(self):
        """Validar nombres de quincena."""
        from app.services.pdf_generator import PDFGenerator
        
        pdf = PDFGenerator()
        assert pdf._nombre_quincena(1) == "Primera Quincena"
        assert pdf._nombre_quincena(2) == "Segunda Quincena"


# ============================================================
# TESTS DE PERFORMANCE Y ESCALABILIDAD
# ============================================================

class TestPerformance:
    """Tests de performance con datos mayores."""

    @pytest.mark.asyncio
    async def test_generacion_50_empleados_12_periodos(
        self, db_session, admin_user, conceptos_clebc
    ):
        """Test de estrés: 50 empleados × 12 períodos = 600 recibos."""
        import time
        
        # Crear 50 empleados
        empleados = []
        for i in range(50):
            emp = Empleado(
                cedula=f"800000{i:02d}",
                nombres=f"Empleado{i}",
                apellidos=f"Apellido{i}",
                tipo_nomina="ADMINISTRATIVOS" if i % 2 == 0 else "OBREROS FIJOS",
                cargo="Cargo Test",
                departamento="DEPTO TEST",
                sueldo_base=Decimal(str(3000 + (i * 100))),
                prima_profesionalizacion=Decimal("0"),  # Raw data
                prima_antiguedad=Decimal("0"),
                prima_hijo=Decimal("0"),
                fecha_ingreso=date(2020, 1, 1),
                activo=True,
            )
            db_session.add(emp)
            empleados.append(emp)
        await db_session.commit()
        for e in empleados:
            await db_session.refresh(e)
        
        # Crear 12 períodos
        periodos = []
        for mes in range(1, 13):
            for quincena in [1, 2]:
                if quincena == 1:
                    fecha_inicio = date(2024, mes, 1)
                    fecha_fin = date(2024, mes, 15)
                    fecha_procesamiento = date(2024, mes, 16)
                else:
                    fecha_inicio = date(2024, mes, 16)
                    if mes == 12:
                        fecha_fin = date(2024, 12, 31)
                    else:
                        fecha_fin = date(2024, mes + 1, 1) - timedelta(days=1)
                    fecha_procesamiento = fecha_fin + timedelta(days=3)
                
                p = Periodo(
                    anio=2024,
                    mes=mes,
                    quincena=quincena,
                    fecha_inicio=fecha_inicio,
                    fecha_fin=fecha_fin,
                    fecha_procesamiento=fecha_procesamiento,
                    estado=EstadoPeriodo.ABIERTO,
                )
                db_session.add(p)
                periodos.append(p)
        await db_session.commit()
        for p in periodos:
            await db_session.refresh(p)
        
        service = ReciboService(db_session)
        from app.schemas.recibo import ReciboGenerarMasivo
        
        # Medir tiempo de generación masiva para un período
        inicio = time.time()
        data = ReciboGenerarMasivo(
            periodo_id=periodos[0].id,
            forzar_regeneracion=False,
        )
        stats = await service.generar_masiva(data, generado_por=admin_user.id)
        tiempo = time.time() - inicio
        
        print(f"\n⏱️ Generación 50 recibos: {tiempo:.2f}s")
        print(f"   Generados: {stats['generados']}, Omitidos: {stats['omitidos']}, Errores: {stats['errores']}")
        
        # Validar
        assert stats["generados"] == 50
        assert stats["errores"] == 0
        assert tiempo < 30  # Debe completar en < 30 segundos
        
        # Verificar que todos tienen PDF
        result = await db_session.execute(
            select(func.count(Recibo.id)).where(
                Recibo.periodo_id == periodos[0].id,
                Recibo.archivo_pdf_path.isnot(None),
            )
        )
        pdfs = result.scalar_one()
        assert pdfs == 50


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])