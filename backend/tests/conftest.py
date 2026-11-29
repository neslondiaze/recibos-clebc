"""
Configuración de pytest y fixtures compartidas.
"""
import asyncio
from sqlalchemy import select
from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.config import settings
from app.main import app
from app.core.rate_limit import limiter
from app.services.pdf_generator import PDFGenerator


# Override DATABASE_URL para tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
def generator(tmp_path):
    return PDFGenerator(output_dir=str(tmp_path / "pdfs"))


@pytest.fixture
def mock_data():
    class MockRecibo:
        id = 1
        fecha_emision = date.today()
        total_asignaciones = Decimal("1500.00")
        total_deducciones = Decimal("300.00")
        neto_a_cobrar = Decimal("1200.00")
        ajuste_centavos = Decimal("0.00")
        hash_contenido = "abc123def456789"

    class MockEmpleado:
        cedula = "12345678"
        nombres = "Juan Carlos"
        apellidos = "Pérez González"
        cargo = "Analista Administrativo"
        departamento = "DIRECCIÓN DE TALENTO HUMANO"
        tipo_nomina = "ADMINISTRATIVOS"
        fecha_ingreso = date(2020, 1, 15)

    class MockPeriodo:
        anio = 2025
        mes = 1
        quincena = 1

        @property
        def nombre(self):
            return "1ª Quincena Enero 2025"

    detalles = [
        {"concepto_nombre": "Sueldo Base", "concepto_tipo": "ASIGNACION", "valor": Decimal("1000.00")},
        {"concepto_nombre": "Prima Profesionalización", "concepto_tipo": "ASIGNACION", "valor": Decimal("200.00")},
        {"concepto_nombre": "Prima Antigüedad", "concepto_tipo": "ASIGNACION", "valor": Decimal("300.00")},
        {"concepto_nombre": "Seguro Social (IVSS)", "concepto_tipo": "DEDUCCION", "valor": Decimal("120.00")},
        {"concepto_nombre": "Faov", "concepto_tipo": "DEDUCCION", "valor": Decimal("80.00")},
        {"concepto_nombre": "Fondo Jubilaciones", "concepto_tipo": "DEDUCCION", "valor": Decimal("100.00")},
    ]
    return MockRecibo(), MockEmpleado(), MockPeriodo(), detalles


@pytest_asyncio.fixture(scope="function", autouse=True)
async def reset_rate_limits():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(scope="session")
def event_loop():
    """Crear event loop para la sesión de tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    """Engine de base de datos para tests."""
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
    """Sesión de base de datos para tests."""
    async_session = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def admin_user(db_session: AsyncSession):
    """Crear usuario administrador de prueba."""
    from app.core.security import get_password_hash
    from app.models.usuario import Usuario, RolUsuario
    
    user = Usuario(
        email="admin@clebc.gob.ve",
        password_hash=get_password_hash("Admin123!"),
        nombre_completo="Administrador Sistema",
        cedula="99999999",
        rol=RolUsuario.ADMIN,
        activo=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def rrhh_user(db_session: AsyncSession):
    """Crear usuario RRHH de prueba."""
    from app.core.security import get_password_hash
    from app.models.usuario import Usuario, RolUsuario
    
    user = Usuario(
        email="rrhh@clebc.gob.ve",
        password_hash=get_password_hash("Rrhh123!"),
        nombre_completo="RRHH Usuario",
        cedula="87654321",
        rol=RolUsuario.RRHH,
        activo=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def empleado_user(db_session: AsyncSession):
    """Crear usuario empleado de prueba."""
    from app.core.security import get_password_hash
    from app.models.usuario import Usuario, RolUsuario
    
    user = Usuario(
        email="empleado@clebc.gob.ve",
        password_hash=get_password_hash("Empleado123!"),
        nombre_completo="Juan Pérez",
        cedula="12345678",
        rol=RolUsuario.EMPLEADO,
        activo=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def empleado_with_2fa(db_session: AsyncSession):
    """Crear usuario empleado con 2FA habilitado."""
    from app.core.security import get_password_hash, setup_2fa
    from app.models.usuario import Usuario, RolUsuario
    import json
    
    setup_data = setup_2fa("empleado2fa@clebc.gob.ve")
    user = Usuario(
        email="empleado2fa@clebc.gob.ve",
        password_hash=get_password_hash("Empleado123!"),
        nombre_completo="María González",
        cedula="44332211",
        rol=RolUsuario.EMPLEADO,
        activo=True,
        two_fa_enabled=True,
        two_fa_secret=setup_data.secret,
        two_fa_backup_codes=json.dumps(setup_data.backup_codes),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    user._2fa_secret = setup_data.secret
    user._backup_codes = setup_data.backup_codes
    return user


@pytest_asyncio.fixture(scope="function")
async def test_empleado(db_session: AsyncSession, empleado_user):
    """Crear empleado de prueba vinculado al admin."""
    from app.models.empleado import Empleado
    from datetime import date
    from decimal import Decimal
    
    emp = Empleado(
        usuario_id=empleado_user.id,
        cedula=empleado_user.cedula,
        nombres="Juan",
        apellidos="Pérez",
        tipo_nomina="ADMINISTRATIVOS",
        fecha_ingreso=date(2020, 1, 15),
        cargo="Administrador de Sistemas",
        sueldo_base=Decimal("5000.00"),
        prima_profesionalizacion=Decimal("500.00"),
        prima_antiguedad=Decimal("200.00"),
        prima_hijo=Decimal("100.00"),
        activo=True,
    )
    db_session.add(emp)
    await db_session.commit()
    await db_session.refresh(emp)
    return emp


@pytest_asyncio.fixture(scope="function")
async def test_empleados_batch(db_session: AsyncSession):
    """Crear lote de empleados para tests de carga masiva."""
    from app.models.empleado import Empleado
    from datetime import date
    from decimal import Decimal
    
    empleados = []
    for i in range(10):
        emp = Empleado(
            cedula=f"1000000{i}",
            nombres=f"Empleado{i}",
            apellidos=f"Apellido{i}",
            tipo_nomina="OBREROS FIJOS" if i % 2 == 0 else "ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            cargo="Cargo de prueba",
            sueldo_base=Decimal(str(3000.00 + i * 100)),
            prima_profesionalizacion=Decimal("300.00"),
            prima_antiguedad=Decimal("100.00"),
            prima_hijo=Decimal("50.00"),
            activo=True,
        )
        db_session.add(emp)
        empleados.append(emp)
    await db_session.commit()
    for emp in empleados:
        await db_session.refresh(emp)
    return empleados


@pytest_asyncio.fixture(scope="function")
async def test_periodo(db_session: AsyncSession, admin_user):
    """Crear período de nómina de prueba."""
    from app.models.periodo import Periodo, EstadoPeriodo
    from datetime import date
    
    periodo = Periodo(
        anio=2024,
        mes=1,
        quincena=1,
        fecha_inicio=date(2024, 1, 1),
        fecha_fin=date(2024, 1, 15),
        fecha_pago=date(2024, 1, 16),
        estado=EstadoPeriodo.ABIERTO,
    )
    db_session.add(periodo)
    await db_session.commit()
    await db_session.refresh(periodo)
    return periodo


@pytest_asyncio.fixture(scope="function")
async def test_periodos_batch(db_session: AsyncSession, admin_user):
    """Crear múltiples períodos."""
    from app.models.periodo import Periodo, EstadoPeriodo
    from datetime import date
    
    periodos = []
    for mes in range(1, 13):
        for quincena in [1, 2]:
            existing = await db_session.execute(
                select(Periodo).where(
                    Periodo.anio == 2024,
                    Periodo.mes == mes,
                    Periodo.quincena == quincena,
                )
            )
            if existing.scalar_one_or_none():
                continue
            p = Periodo(
                anio=2024,
                mes=mes,
                quincena=quincena,
                fecha_inicio=date(2024, mes, 1 if quincena == 1 else 16),
                fecha_fin=date(2024, mes, 15 if quincena == 1 else 28),
                fecha_pago=date(2024, mes, 16 if quincena == 1 else 29),
                estado=EstadoPeriodo.ABIERTO if mes < 6 else EstadoPeriodo.CERRADO,
            )
            db_session.add(p)
            periodos.append(p)
    await db_session.commit()
    for p in periodos:
        await db_session.refresh(p)
    return periodos


@pytest_asyncio.fixture(scope="function")
async def test_conceptos(db_session: AsyncSession):
    """Crear conceptos de nómina de prueba con es_fijo=True y valor_por_defecto > 0."""
    from app.models.concepto import Concepto, TipoConcepto
    
    # NOTA: Los recibos ahora usan SOLO conceptos del catálogo con:
    # - activo=True
    # - es_fijo=True  
    # - valor_por_defecto > 0
    # NO usan primas del empleado (sueldo_base, prima_prof, prima_antig, prima_hijo)
    conceptos = [
        # Asignaciones globales fijas
        Concepto(codigo="BONO_ALIMENT", nombre="Bono de Alimentación", tipo=TipoConcepto.ASIGNACION, orden=5, formula=None, valor_por_defecto="500.00", activo=True, es_fijo=True),
        Concepto(codigo="BONO_TRANSP", nombre="Bono de Transporte", tipo=TipoConcepto.ASIGNACION, orden=6, formula=None, valor_por_defecto="200.00", activo=True, es_fijo=True),
        
        # Deducciones globales fijas
        Concepto(codigo="IVSS", nombre="Seguro Social (IVSS)", tipo=TipoConcepto.DEDUCCION, orden=11, formula="sueldo_base * 0.04", valor_por_defecto="200.00", activo=True, es_fijo=True),
        Concepto(codigo="FAOV", nombre="FAOV", tipo=TipoConcepto.DEDUCCION, orden=12, formula="sueldo_base * 0.02", valor_por_defecto="100.00", activo=True, es_fijo=True),
        Concepto(codigo="FONDO_AHORRO", nombre="Fondo de Ahorro Obligatorio", tipo=TipoConcepto.DEDUCCION, orden=13, formula="sueldo_base * 0.01", valor_por_defecto="50.00", activo=True, es_fijo=True),
        Concepto(codigo="ISLR", nombre="Retención ISLR", tipo=TipoConcepto.DEDUCCION, orden=14, formula="CASE WHEN sueldo_base > 5000 THEN sueldo_base * 0.05 ELSE 0 END", valor_por_defecto="425.00", activo=True, es_fijo=True),
        Concepto(codigo="SEGURO_FUNER", nombre="Seguro Funerario", tipo=TipoConcepto.DEDUCCION, orden=15, formula="50.00", valor_por_defecto="50.00", activo=True, es_fijo=True),
    ]
    for c in conceptos:
        db_session.add(c)
    await db_session.commit()
    for c in conceptos:
        await db_session.refresh(c)
    return conceptos


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    """Cliente HTTP asíncrono para tests de API."""
    from httpx import AsyncClient, ASGITransport
    from app.core.database import get_db

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


# Fixtures de autenticación
@pytest.fixture
def admin_token(admin_user):
    """Generar access token para admin."""
    from app.core.security import create_access_token
    return create_access_token(data={"sub": str(admin_user.id), "email": admin_user.email})


@pytest.fixture
def admin_refresh_token(admin_user):
    """Generar refresh token para admin."""
    from app.core.security import create_refresh_token
    return create_refresh_token(data={"sub": str(admin_user.id), "email": admin_user.email})


@pytest.fixture
def rrhh_token(rrhh_user):
    """Generar access token para RRHH."""
    from app.core.security import create_access_token
    return create_access_token(data={"sub": str(rrhh_user.id), "email": rrhh_user.email})


@pytest.fixture
def empleado_token(empleado_user):
    """Generar access token para empleado."""
    from app.core.security import create_access_token
    return create_access_token(data={"sub": str(empleado_user.id), "email": empleado_user.email})


@pytest.fixture
def auth_headers_admin(admin_token):
    """Headers de autenticación para admin."""
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def auth_headers_rrhh(rrhh_token):
    """Headers de autenticación para RRHH."""
    return {"Authorization": f"Bearer {rrhh_token}"}


@pytest.fixture
def auth_headers_empleado(empleado_token):
    """Headers de autenticación para empleado."""
    return {"Authorization": f"Bearer {empleado_token}"}


# Helpers para tests
class TestHelpers:
    """Clase con métodos auxiliares para tests."""

    @staticmethod
    async def login_user(client, email: str, password: str):
        """Login helper que retorna tokens."""
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": email, "password": password},
        )
        return response.json()

    @staticmethod
    async def register_user(client, user_data: dict):
        """Register helper."""
        response = await client.post("/api/v1/auth/register", json=user_data)
        return response.json()

    @staticmethod
    def get_totp_code(secret: str) -> str:
        """Generar código TOTP válido para un secreto."""
        import pyotp
        import base64
        try:
            base64.b32decode(secret, casefold=True)
            normalized = secret
        except Exception:
            normalized = base64.b32encode(secret.encode()).decode().rstrip("=")
        return pyotp.TOTP(normalized).now()

    @staticmethod
    async def setup_2fa_for_user(client, headers: dict):
        """Configurar 2FA y retornar datos."""
        response = await client.post("/api/v1/auth/2fa/setup", headers=headers)
        return response.json()

    @staticmethod
    async def verify_2fa(client, headers: dict, totp_code: str):
        """Verificar 2FA."""
        response = await client.post(
            "/api/v1/auth/2fa/verify", headers=headers, json={"totp_code": totp_code}
        )
        return response.json()

    @staticmethod
    async def confirm_2fa(client, headers: dict, totp_code: str):
        """Confirmar configuración 2FA."""
        response = await client.post(
            "/api/v1/auth/2fa/confirm", headers=headers, json={"totp_code": totp_code}
        )
        return response.json()

    @staticmethod
    async def disable_2fa(client, headers: dict, totp_code: str, backup_code: str = None):
        """Desactivar 2FA."""
        data = {"totp_code": totp_code}
        if backup_code:
            data["backup_code"] = backup_code
        response = await client.post("/api/v1/auth/2fa/disable", headers=headers, json=data)
        return response.json()


@pytest.fixture
def helpers():
    """Instancia de helpers para tests."""
    return TestHelpers()


# Fixtures para tests de seguridad
@pytest.fixture
def sql_injection_payloads():
    """Payloads comunes de SQL Injection."""
    return [
        "' OR '1'='1",
        "' OR '1'='1' --",
        "'; DROP TABLE usuarios; --",
        "' UNION SELECT * FROM usuarios --",
        "1' OR '1'='1",
        "admin'--",
        "' OR 1=1#",
        "' OR 1=1/*",
        "') OR ('1'='1",
        "'; INSERT INTO usuarios (email, password_hash) VALUES ('hack@test.com', 'hash'); --",
    ]


@pytest.fixture
def xss_payloads():
    """Payloads comunes de XSS."""
    return [
        "<script>alert('XSS')</script>",
        "<img src=x onerror=alert('XSS')>",
        "<svg onload=alert('XSS')>",
        "javascript:alert('XSS')",
        "<iframe src=javascript:alert('XSS')></iframe>",
        "<body onload=alert('XSS')>",
        "<input onfocus=alert('XSS') autofocus>",
        "<select onfocus=alert('XSS') autofocus>",
        "<textarea onfocus=alert('XSS') autofocus>",
        "<keygen onfocus=alert('XSS') autofocus>",
        "<video><source onerror=alert('XSS')>",
        "<details open ontoggle=alert('XSS')>",
        "<marquee onstart=alert('XSS')>",
        "<style>@keyframes x{}</style><video style=animation-name:x onanimationstart=alert('XSS')>",
    ]


@pytest.fixture
def path_traversal_payloads():
    """Payloads de path traversal."""
    return [
        "../../../etc/passwd",
        "..\\..\\..\\windows\\system32\\drivers\\etc\\hosts",
        "....//....//....//etc/passwd",
        "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd",
        "..%2f..%2f..%2fetc%2fpasswd",
        "/etc/passwd",
        "C:\\Windows\\System32\\drivers\\etc\\hosts",
    ]


@pytest.fixture
def large_file_content():
    """Generar contenido de archivo grande (10MB)."""
    return b"x" * (10 * 1024 * 1024)


# Cleanup
@pytest_asyncio.fixture(autouse=True, scope="function")
async def cleanup_storage():
    """Limpiar directorios de storage después de cada test."""
    yield
    import os
    import shutil
    for path in ["storage/uploads", "storage/recibos"]:
        if os.path.exists(path):
            shutil.rmtree(path, ignore_errors=True)