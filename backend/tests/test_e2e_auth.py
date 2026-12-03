"""
Tests E2E para flujo completo de Autenticación y 2FA.
Cubre: register → login → 2fa setup → 2fa confirm → 2fa verify → 2fa disable
"""
import json
import pyotp
import pytest
import pytest_asyncio
from httpx import AsyncClient
from decimal import Decimal
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession


pytestmark = [pytest.mark.e2e, pytest.mark.asyncio]


class TestAuthFlowE2E:
    """Tests end-to-end del flujo completo de autenticación."""

    @pytest_asyncio.fixture
    async def test_empleado_sin_usuario(self, db_session: AsyncSession):
        """Crear empleado SIN usuario vinculado para tests de registro."""
        from app.models.empleado import Empleado
        emp = Empleado(
            cedula="99887766",
            nombres="Nuevo",
            apellidos="Usuario",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 15),
            cargo="Analista",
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

    async def test_register_new_user(self, client: AsyncClient, test_empleado_sin_usuario):
        """Test registro de nuevo usuario vinculado a empleado existente."""
        user_data = {
            "email": "nuevo@clebc.gob.ve",
            "password": "NuevoPass123!",
            "nombre_completo": "Nuevo Usuario",  # Se ignora, se usa el del empleado
            "cedula": "99887766",  # Debe coincidir con el empleado
            "telefono": "04121234567",
        }

        response = await client.post("/api/v1/auth/register", json=user_data)

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["nombre_completo"] == test_empleado_sin_usuario.nombre_completo  # Nombre del empleado
        assert data["cedula"] == user_data["cedula"]
        assert data["rol"] == "empleado"
        assert data["activo"] is True
        assert "id" in data

    async def test_register_duplicate_email_fails(self, client: AsyncClient, empleado_user):
        """Test que falla registro con email duplicado."""
        user_data = {
            "email": empleado_user.email,
            "password": "OtroPass123!",
            "nombre_completo": "Otro Usuario",
            "cedula": "11112222",
        }

        response = await client.post("/api/v1/auth/register", json=user_data)

        assert response.status_code == 400
        assert "ya está registrado" in response.json()["detail"]

    async def test_register_duplicate_cedula_fails(self, client: AsyncClient, db_session: AsyncSession):
        """Test que falla registro con cédula que ya tiene usuario vinculado."""
        from app.models.empleado import Empleado
        from app.core.security import get_password_hash
        from app.models.usuario import Usuario, RolUsuario
        from decimal import Decimal
        from datetime import date

        # Crear empleado SIN usuario
        emp = Empleado(
            cedula="11112222",
            nombres="Duplicado",
            apellidos="Cedula",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 15),
            cargo="Test",
            sueldo_base=Decimal("3000.00"),
            prima_profesionalizacion=Decimal("300.00"),
            prima_antiguedad=Decimal("100.00"),
            prima_hijo=Decimal("50.00"),
            activo=True,
        )
        db_session.add(emp)
        await db_session.flush()

        # Crear usuario vinculado a ese empleado
        user = Usuario(
            email="existente@clebc.gob.ve",
            password_hash=get_password_hash("Pass123!"),
            nombre_completo=emp.nombre_completo,
            cedula=emp.cedula,
            rol=RolUsuario.EMPLEADO,
            activo=True,
        )
        db_session.add(user)
        await db_session.flush()

        # Vincular bidireccionalmente
        user.empleado = emp
        emp.usuario_id = user.id

        await db_session.commit()

        # Intentar registrar con la misma cédula
        user_data = {
            "email": "otro@clebc.gob.ve",
            "password": "OtroPass123!",
            "nombre_completo": "Otro Usuario",
            "cedula": "11112222",
        }

        response = await client.post("/api/v1/auth/register", json=user_data)

        assert response.status_code == 400
        assert "Cédula no registrada en nómina o ya tiene cuenta" in response.json()["detail"]

    async def test_login_success_no_2fa(self, client: AsyncClient, empleado_user):
        """Test login exitoso sin 2FA configurado."""
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "Empleado123!"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["requires_2fa"] is False
        assert data["expires_in"] == 900  # 15 min * 60

    async def test_login_invalid_credentials(self, client: AsyncClient, empleado_user):
        """Test login con credenciales inválidas."""
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "WrongPassword123!"},
        )

        assert response.status_code == 401
        assert "Credenciales inválidas" in response.json()["detail"]

    async def test_login_inactive_user_fails(self, client: AsyncClient, db_session, empleado_user):
        """Test login con usuario inactivo."""
        empleado_user.activo = False
        await db_session.commit()

        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "Empleado123!"},
        )

        assert response.status_code == 401
        assert "inactivo" in response.json()["detail"].lower()

    async def test_login_requires_2fa(self, client: AsyncClient, empleado_with_2fa):
        """Test login que requiere 2FA retorna token temporal."""
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_with_2fa.email, "password": "Empleado123!"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["requires_2fa"] is True
        assert data["refresh_token"] == ""  # No refresh hasta completar 2FA

    async def test_2fa_setup(self, client: AsyncClient, auth_headers_empleado):
        """Test configuración de 2FA - genera secreto y QR."""
        response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert "secret" in data
        assert "qr_code_base64" in data
        assert "backup_codes" in data
        assert len(data["backup_codes"]) == 10
        assert data["issuer"] == "CLEBC-Recibos"
        # Verificar que el QR es base64 válido
        import base64
        base64.b64decode(data["qr_code_base64"])

    async def test_2fa_setup_already_enabled_fails(self, client: AsyncClient, auth_headers_empleado, empleado_user, db_session):
        """Test que falla setup 2FA si ya está habilitado."""
        # Habilitar 2FA primero
        setup_data = pyotp.random_base32()
        empleado_user.two_fa_enabled = True
        empleado_user.two_fa_secret = setup_data
        await db_session.commit()

        response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)

        assert response.status_code == 400
        assert "ya está habilitado" in response.json()["detail"]

    async def test_2fa_confirm_success(self, client: AsyncClient, auth_headers_empleado, helpers):
        """Test confirmación exitosa de configuración 2FA."""
        # 1. Setup 2FA
        setup_response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)
        setup_data = setup_response.json()
        secret = setup_data["secret"]
        backup_codes = setup_data["backup_codes"]

        # 2. Generar código TOTP válido
        totp_code = helpers.get_totp_code(secret)

        # 3. Confirmar
        response = await client.post(
            "/api/v1/auth/2fa/confirm",
            headers=auth_headers_empleado,
            json={"totp_code": totp_code},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["requires_2fa"] is False

    async def test_2fa_confirm_invalid_code_fails(self, client: AsyncClient, auth_headers_empleado, helpers):
        """Test confirmación 2FA con código inválido."""
        setup_response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)
        setup_data = setup_response.json()

        response = await client.post(
            "/api/v1/auth/2fa/confirm",
            headers=auth_headers_empleado,
            json={"totp_code": "000000"},  # Código inválido
        )

        assert response.status_code == 401
        assert "inválido" in response.json()["detail"]

    async def test_2fa_verify_after_login(self, client: AsyncClient, empleado_with_2fa, helpers):
        """Test verificación 2FA después de login que lo requiere."""
        # 1. Login (retorna token temporal requires_2fa=True)
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_with_2fa.email, "password": "Empleado123!"},
        )
        assert login_response.json()["requires_2fa"] is True
        temp_token = login_response.json()["access_token"]

        # 2. Usar token temporal para verificar 2FA
        temp_headers = {"Authorization": f"Bearer {temp_token}"}
        totp_code = helpers.get_totp_code(empleado_with_2fa._2fa_secret)

        verify_response = await client.post(
            "/api/v1/auth/2fa/verify",
            headers=temp_headers,
            json={"totp_code": totp_code},
        )

        assert verify_response.status_code == 200
        data = verify_response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["requires_2fa"] is False

    async def test_2fa_verify_with_backup_code(self, client: AsyncClient, empleado_with_2fa, helpers):
        """Test verificación 2FA usando código de respaldo."""
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_with_2fa.email, "password": "Empleado123!"},
        )
        temp_token = login_response.json()["access_token"]
        temp_headers = {"Authorization": f"Bearer {temp_token}"}

        # Usar primer código de respaldo
        backup_code = empleado_with_2fa._backup_codes[0]

        verify_response = await client.post(
            "/api/v1/auth/2fa/verify",
            headers=temp_headers,
            json={"totp_code": backup_code},
        )

        assert verify_response.status_code == 200
        data = verify_response.json()
        assert data["requires_2fa"] is False

    async def test_2fa_verify_backup_code_consumed(self, client: AsyncClient, empleado_with_2fa, helpers, db_session):
        """Test que código de respaldo se consume al usarse."""
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_with_2fa.email, "password": "Empleado123!"},
        )
        temp_token = login_response.json()["access_token"]
        temp_headers = {"Authorization": f"Bearer {temp_token}"}

        backup_code = empleado_with_2fa._backup_codes[0]

        # Primera vez - debe funcionar
        verify1 = await client.post(
            "/api/v1/auth/2fa/verify",
            headers=temp_headers,
            json={"totp_code": backup_code},
        )
        assert verify1.status_code == 200

        # Segunda vez con mismo código - debe fallar
        # Necesario hacer login de nuevo para obtener token temporal
        login2 = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_with_2fa.email, "password": "Empleado123!"},
        )
        temp_headers2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}

        verify2 = await client.post(
            "/api/v1/auth/2fa/verify",
            headers=temp_headers2,
            json={"totp_code": backup_code},
        )
        assert verify2.status_code == 401

    async def test_2fa_disable_with_totp(self, client: AsyncClient, auth_headers_empleado, helpers, empleado_user, db_session):
        """Test desactivar 2FA con código TOTP."""
        # Primero habilitar 2FA
        setup_data = pyotp.random_base32()
        empleado_user.two_fa_enabled = True
        empleado_user.two_fa_secret = setup_data
        await db_session.commit()

        totp_code = helpers.get_totp_code(setup_data)

        response = await client.post(
            "/api/v1/auth/2fa/disable",
            headers=auth_headers_empleado,
            json={"totp_code": totp_code},
        )

        assert response.status_code == 200
        assert "desactivado" in response.json()["message"].lower()

    async def test_2fa_disable_with_backup_code(self, client: AsyncClient, auth_headers_empleado, helpers, empleado_user, db_session):
        """Test desactivar 2FA con código de respaldo."""
        setup_data = pyotp.random_base32()
        backup_codes = [f"BACKUP{i:02d}" for i in range(10)]
        import json as json_module
        empleado_user.two_fa_enabled = True
        empleado_user.two_fa_secret = setup_data
        empleado_user.two_fa_backup_codes = json_module.dumps(backup_codes)
        await db_session.commit()

        response = await client.post(
            "/api/v1/auth/2fa/disable",
            headers=auth_headers_empleado,
            json={"totp_code": "000000", "backup_code": backup_codes[0]},
        )

        assert response.status_code == 200

    async def test_2fa_disable_invalid_code_fails(self, client: AsyncClient, auth_headers_empleado, empleado_user, db_session):
        """Test desactivar 2FA con código inválido falla."""
        setup_data = pyotp.random_base32()
        empleado_user.two_fa_enabled = True
        empleado_user.two_fa_secret = setup_data
        await db_session.commit()

        response = await client.post(
            "/api/v1/auth/2fa/disable",
            headers=auth_headers_empleado,
            json={"totp_code": "000000"},
        )

        assert response.status_code == 401
        assert "inválido" in response.json()["detail"]

    async def test_refresh_token(self, client: AsyncClient, empleado_user, admin_token):
        """Test refrescar access token."""
        refresh_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZW1haWwiOiJhZG1pbkBjbGViYy5nb2IudmUiLCJleHAiOjE5MDAwMDAwMDAsInR5cGUiOiJyZWZyZXNoIn0.fake"
        # Usar refresh token real
        from app.core.security import create_refresh_token
        real_refresh = create_refresh_token(data={"sub": str(empleado_user.id), "email": empleado_user.email})

        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": real_refresh},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["requires_2fa"] is False

    async def test_refresh_token_expired_fails(self, client: AsyncClient):
        """Test refresh token expirado falla."""
        import jwt
        from app.core.config import settings
        from datetime import datetime, timedelta

        expired_token = jwt.encode(
            {"sub": "1", "email": "test@test.com", "exp": datetime.utcnow() - timedelta(hours=1), "type": "refresh"},
            settings.SECRET_KEY,
            algorithm="HS256"
        )

        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": expired_token},
        )

        assert response.status_code == 401

    async def test_get_me(self, client: AsyncClient, auth_headers_empleado, empleado_user):
        """Test obtener perfil propio."""
        response = await client.get("/api/v1/auth/me", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == empleado_user.email
        assert data["nombre_completo"] == empleado_user.nombre_completo

    async def test_update_me(self, client: AsyncClient, auth_headers_empleado, empleado_user, db_session):
        """Test actualizar perfil propio."""
        response = await client.put(
            "/api/v1/auth/me",
            headers=auth_headers_empleado,
            json={"nombre_completo": "Nombre Actualizado", "telefono": "04129876543"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["nombre_completo"] == "Nombre Actualizado"
        assert data["telefono"] == "04129876543"

    async def test_get_2fa_status(self, client: AsyncClient, auth_headers_empleado, empleado_user, db_session):
        """Test obtener estado 2FA."""
        # Sin 2FA
        response = await client.get("/api/v1/auth/2fa/status", headers=auth_headers_empleado)
        assert response.status_code == 200
        assert response.json()["enabled"] is False
        assert response.json()["configured"] is False

        # Con 2FA configurado pero no confirmado
        setup_data = pyotp.random_base32()
        empleado_user.two_fa_secret = setup_data
        await db_session.commit()

        response = await client.get("/api/v1/auth/2fa/status", headers=auth_headers_empleado)
        assert response.json()["enabled"] is False
        assert response.json()["configured"] is True

        # Con 2FA habilitado
        empleado_user.two_fa_enabled = True
        await db_session.commit()

        response = await client.get("/api/v1/auth/2fa/status", headers=auth_headers_empleado)
        assert response.json()["enabled"] is True
        assert response.json()["configured"] is True


class TestAuthRateLimiting:
    """Tests de rate limiting en endpoints de auth."""

    async def test_login_rate_limit(self, client: AsyncClient, empleado_user):
        """Test rate limit en login (5/min)."""
        for i in range(5):
            response = await client.post(
                "/api/v1/auth/login",
                data={"username": empleado_user.email, "password": "wrongpass"},
            )
            assert response.status_code == 401  # Credenciales inválidas, no rate limit

        # 6ta request debe ser rate limited
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "wrongpass"},
        )
        assert response.status_code == 429

    async def test_register_rate_limit(self, client: AsyncClient):
        """Test rate limit en register (10/min)."""
        for i in range(10):
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"user{i}@test.com",
                    "password": "Pass123!",
                    "nombre_completo": f"User {i}",
                    "cedula": f"100000{i:02d}",
                },
            )
            assert response.status_code in [201, 400]  # 201 o 400 por duplicado, no 429

        # 11va request
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "extra@test.com", "password": "Pass123!", "nombre_completo": "Extra", "cedula": "99999999"},
        )
        assert response.status_code == 429

    async def test_2fa_setup_rate_limit(self, client: AsyncClient, auth_headers_empleado):
        """Test rate limit en 2fa setup (3/min)."""
        for i in range(3):
            response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)
            # La primera puede ser 200, las siguientes 400 (ya configurado)
            assert response.status_code in [200, 400]

        # 4ta request
        response = await client.post("/api/v1/auth/2fa/setup", headers=auth_headers_empleado)
        assert response.status_code == 429


class TestAuthEdgeCases:
    """Tests de casos edge en autenticación."""

    async def test_jwt_token_structure(self, client: AsyncClient, empleado_user):
        """Test que el JWT tiene la estructura correcta."""
        import jwt
        from app.core.config import settings

        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "Empleado123!"},
        )
        token = response.json()["access_token"]

        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert payload["sub"] == str(empleado_user.id)
        assert payload["email"] == empleado_user.email
        assert payload["type"] == "access"
        assert "exp" in payload

    async def test_access_token_expiry(self, client: AsyncClient, empleado_user):
        """Test que access token expira en 15 min."""
        import jwt
        from app.core.config import settings
        from datetime import datetime, timedelta

        response = await client.post(
            "/api/v1/auth/login",
            data={"username": empleado_user.email, "password": "Empleado123!"},
        )
        token = response.json()["access_token"]

        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        exp_time = datetime.fromtimestamp(payload["exp"])
        now = datetime.utcnow()
        diff = exp_time - now
        assert timedelta(minutes=14) < diff < timedelta(minutes=16)

    async def test_protected_endpoint_without_token(self, client: AsyncClient):
        """Test endpoint protegido sin token retorna 401."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_protected_endpoint_with_invalid_token(self, client: AsyncClient):
        """Test endpoint protegido con token inválido."""
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert response.status_code == 401

    async def test_role_based_access_admin_only(self, client: AsyncClient, auth_headers_empleado):
        """Test que empleado no puede acceder a endpoints de admin."""
        response = await client.get("/api/v1/admin/usuarios", headers=auth_headers_empleado)
        assert response.status_code == 403

    async def test_role_based_access_rrhh_allowed(self, client: AsyncClient, auth_headers_rrhh):
        """Test que RRHH puede acceder a endpoints de empleados."""
        response = await client.get("/api/v1/empleados", headers=auth_headers_rrhh)
        assert response.status_code == 200

    async def test_concurrent_login_sessions(self, client: AsyncClient, empleado_user):
        """Test múltiples sesiones concurrentes válidas."""
        tokens = []
        for _ in range(3):
            response = await client.post(
                "/api/v1/auth/login",
                data={"username": empleado_user.email, "password": "Empleado123!"},
            )
            tokens.append(response.json()["access_token"])

        # Todos los tokens deben funcionar
        for token in tokens:
            response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])