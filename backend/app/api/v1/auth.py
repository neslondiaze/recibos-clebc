"""
Endpoints de Autenticación y Autorización.
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import EmailStr

from app.core.database import get_db
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type,
    setup_2fa,
    verify_totp,
    generate_backup_codes,
)
from app.core.config import settings
from app.core.rate_limit import limiter
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.schemas.usuario import (
    UsuarioCreate,
    UsuarioResponse,
    UsuarioLogin,
    Token,
    TokenRefresh,
    TwoFASetup,
    TwoFAVerify,
    TwoFADisable,
    UsuarioUpdate,
)
from app.services.auditoria import registrar_auditoria


router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
_used_2fa_tokens = set()


# Dependencias de autenticación
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> Usuario:
    """Obtener usuario actual desde token JWT."""
    payload = decode_token(token)
    if not payload or not verify_token_type(token, "access"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(select(Usuario).where(Usuario.id == int(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_current_user_optional(
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> Optional[Usuario]:
    """Obtener usuario actual si hay token, sino None."""
    if not token:
        return None
    try:
        return await get_current_user(token, db)
    except HTTPException:
        return None


def require_roles(*allowed_roles: RolUsuario):
    """Dependency factory para requerir roles específicos."""
    async def role_checker(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        if current_user.rol not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para esta acción"
            )
        return current_user
    return role_checker


# Endpoints
@router.post("/register", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register(
    request: Request,
    user_data: UsuarioCreate,
    db: AsyncSession = Depends(get_db)
):
    """Registrar nuevo usuario vinculado a empleado de nómina.

    Rate limit: 10 requests/minute per IP

    Flujo:
    1. Valida que la cédula exista en tabla empleados
    2. Valida que el empleado NO tenga usuario_id vinculado
    3. Crea Usuario y vincula bidireccionalmente (usuario.empleado_id, empleado.usuario_id)
    """
    # Verificar email único
    result = await db.execute(select(Usuario).where(Usuario.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado"
        )

    # Validar cédula contra tabla empleados (OBLIGATORIA)
    result = await db.execute(
        select(Empleado).where(
            Empleado.cedula == user_data.cedula,
            Empleado.activo == True
        )
    )
    empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cédula no registrada en nómina o ya tiene cuenta"
        )

    # Verificar que el empleado NO tenga usuario vinculado
    if empleado.usuario_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cédula no registrada en nómina o ya tiene cuenta"
        )

    # Verificar cédula única en usuarios (defensa en profundidad)
    result = await db.execute(select(Usuario).where(Usuario.cedula == user_data.cedula))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La cédula ya está registrada"
        )

    # Crear usuario vinculado al empleado
    user = Usuario(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        nombre_completo=empleado.nombre_completo,  # Nombre del empleado, no el del form
        cedula=user_data.cedula,
        telefono=user_data.telefono,
        rol=RolUsuario.EMPLEADO,  # Siempre empleado en registro público
    )

    db.add(user)
    await db.flush()  # Obtener user.id antes de vincular

    # Vinculación bidireccional (FK está en Empleado.usuario_id)
    user.empleado = empleado
    empleado.usuario_id = user.id

    await db.commit()
    await db.refresh(user)

    # Auditoría REGISTER con ambos IDs
    await registrar_auditoria(
        db=db,
        usuario_id=user.id,
        accion="REGISTER",
        entidad="usuarios",
        entidad_id=user.id,
        detalle={"empleado_id": empleado.id, "cedula": user_data.cedula},
        request=request
    )

    return user


@router.post("/login", response_model=Token)
@limiter.limit("5/minute")
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """Iniciar sesión - retorna tokens o requiere 2FA.

    Rate limit: 5 requests/minute per IP
    """
    # Buscar usuario por email
    result = await db.execute(select(Usuario).where(Usuario.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.password_hash):
        await registrar_auditoria(
            db=db,
            usuario_id=user.id if user else None,
            accion="LOGIN_FAILED",
            entidad="usuarios",
            entidad_id=user.id if user else None,
            detalle={"email": form_data.username, "reason": "invalid_credentials"},
            request=request
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario inactivo"
        )

    # Verificar si requiere 2FA
    if user.two_fa_enabled:
        # En este endpoint solo validamos credenciales, el 2FA se verifica en /2fa/verify
        # Retornamos token temporal que requiere 2FA
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email, "requires_2fa": True}
        )
        return Token(
            access_token=access_token,
            refresh_token="",  # No dar refresh hasta completar 2FA
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            requires_2fa=True
        )

    # Login exitoso sin 2FA
    user.ultimo_acceso = datetime.utcnow()
    await db.commit()

    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    refresh_token = create_refresh_token(data={"sub": str(user.id), "email": user.email})

    await registrar_auditoria(
        db=db,
        usuario_id=user.id,
        accion="LOGIN",
        entidad="usuarios",
        entidad_id=user.id,
        request=request
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        requires_2fa=False
    )


@router.post("/2fa/verify", response_model=Token)
@limiter.limit("10/minute")
async def verify_2fa(
    request: Request,
    data: TwoFAVerify,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Verificar código TOTP para completar login con 2FA.

    Rate limit: 10 requests/minute per IP
    """
    authorization = request.headers.get("Authorization", "")
    temp_token = authorization.removeprefix("Bearer ").strip()
    if temp_token and temp_token in _used_2fa_tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 2FA ya fue utilizado"
        )

    if not current_user.two_fa_enabled or not current_user.two_fa_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA no está habilitado para este usuario"
        )

    # Verificar código TOTP
    if not verify_totp(current_user.two_fa_secret, data.totp_code):
        # Verificar códigos de respaldo
        if current_user.two_fa_backup_codes:
            import json
            backup_codes = json.loads(current_user.two_fa_backup_codes)
            if data.totp_code.upper() in backup_codes:
                # Código de respaldo válido - eliminarlo de la lista
                backup_codes.remove(data.totp_code.upper())
                current_user.two_fa_backup_codes = json.dumps(backup_codes)
            else:
                await registrar_auditoria(
                    db=db,
                    usuario_id=current_user.id,
                    accion="2FA_FAILED",
                    entidad="usuarios",
                    entidad_id=current_user.id,
                    request=request
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Código 2FA inválido"
                )
        else:
            await registrar_auditoria(
                db=db,
                usuario_id=current_user.id,
                accion="2FA_FAILED",
                entidad="usuarios",
                entidad_id=current_user.id,
                request=request
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Código 2FA inválido"
            )

    # 2FA exitoso - generar tokens completos
    if temp_token:
        _used_2fa_tokens.add(temp_token)
    current_user.ultimo_acceso = datetime.utcnow()
    await db.commit()

    access_token = create_access_token(data={"sub": str(current_user.id), "email": current_user.email})
    refresh_token = create_refresh_token(data={"sub": str(current_user.id), "email": current_user.email})

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="2FA_VERIFIED",
        entidad="usuarios",
        entidad_id=current_user.id,
        request=request
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        requires_2fa=False
    )


@router.post("/2fa/setup", response_model=TwoFASetup)
@limiter.limit("3/minute")
async def setup_2fa_endpoint(
    request: Request,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Configurar 2FA - generar secreto y QR code.

    Rate limit: 3 requests/minute per IP
    """
    if current_user.two_fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA ya está habilitado. Desactívelo primero para reconfigurar."
        )

    setup_data = setup_2fa(current_user.email)

    # Guardar secreto temporalmente (se confirma al verificar)
    current_user.two_fa_secret = setup_data.secret
    current_user.two_fa_backup_codes = __import__('json').dumps(setup_data.backup_codes)
    await db.commit()

    return setup_data


@router.post("/2fa/confirm", response_model=Token)
@limiter.limit("5/minute")
async def confirm_2fa(
    request: Request,
    data: TwoFAVerify,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Confirmar configuración 2FA verificando el primer código.

    Rate limit: 5 requests/minute per IP
    """
    if not current_user.two_fa_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay configuración 2FA pendiente. Use /2fa/setup primero."
        )

    if not verify_totp(current_user.two_fa_secret, data.totp_code):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código 2FA inválido. Configuración no confirmada."
        )

    # Confirmar 2FA
    current_user.two_fa_enabled = True
    await db.commit()

    # Generar tokens completos
    access_token = create_access_token(data={"sub": str(current_user.id), "email": current_user.email})
    refresh_token = create_refresh_token(data={"sub": str(current_user.id), "email": current_user.email})

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="2FA_ENABLED",
        entidad="usuarios",
        entidad_id=current_user.id,
        request=request
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        requires_2fa=False
    )


@router.post("/2fa/disable")
@limiter.limit("5/minute")
async def disable_2fa(
    request: Request,
    data: TwoFADisable,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Desactivar 2FA.

    Rate limit: 5 requests/minute per IP
    """
    if not current_user.two_fa_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA no está habilitado"
        )

    # Verificar código TOTP o backup code
    verified = False
    if verify_totp(current_user.two_fa_secret, data.totp_code):
        verified = True
    elif current_user.two_fa_backup_codes and data.backup_code:
        import json
        backup_codes = json.loads(current_user.two_fa_backup_codes)
        if data.backup_code.upper() in backup_codes:
            backup_codes.remove(data.backup_code.upper())
            current_user.two_fa_backup_codes = json.dumps(backup_codes)
            verified = True

    if not verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código 2FA o de respaldo inválido"
        )

    # Desactivar
    current_user.two_fa_enabled = False
    current_user.two_fa_secret = None
    current_user.two_fa_backup_codes = None
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="2FA_DISABLED",
        entidad="usuarios",
        entidad_id=current_user.id,
        request=request
    )

    return {"message": "2FA desactivado correctamente"}


@router.post("/refresh", response_model=Token)
@limiter.limit("20/minute")
async def refresh_token(
    request: Request,
    token_data: TokenRefresh,
    db: AsyncSession = Depends(get_db)
):
    """Refrescar access token usando refresh token.

    Rate limit: 20 requests/minute per IP
    """
    payload = decode_token(token_data.refresh_token)
    if not payload or not verify_token_type(token_data.refresh_token, "refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado"
        )

    user_id = payload.get("sub")
    result = await db.execute(select(Usuario).where(Usuario.id == int(user_id)))
    user = result.scalar_one_or_none()

    if not user or not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo"
        )

    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    new_refresh_token = create_refresh_token(data={"sub": str(user.id), "email": user.email})

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        requires_2fa=False
    )


@router.get("/me", response_model=UsuarioResponse)
async def get_me(current_user: Usuario = Depends(get_current_user)):
    """Obtener perfil del usuario autenticado."""
    return current_user


@router.put("/me", response_model=UsuarioResponse)
async def update_me(
    user_data: UsuarioUpdate,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Actualizar perfil propio."""
    if user_data.nombre_completo is not None:
        current_user.nombre_completo = user_data.nombre_completo
    if user_data.telefono is not None:
        current_user.telefono = user_data.telefono
    if user_data.activo is not None and current_user.rol == RolUsuario.ADMIN:
        current_user.activo = user_data.activo

    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.get("/2fa/status")
@limiter.limit("30/minute")
async def get_2fa_status(
    request: Request,
    current_user: Usuario = Depends(get_current_user)
):
    """Obtener estado de 2FA del usuario actual.

    Rate limit: 30 requests/minute per IP

    Returns:
        - enabled: bool - si 2FA está activado y confirmado
        - configured: bool - si hay secreto configurado (puede estar pendiente de confirmar)
    """
    return {
        "enabled": current_user.two_fa_enabled,
        "configured": current_user.two_fa_secret is not None
    }


@router.get("/time")
@limiter.limit("60/minute")
async def get_server_time(request: Request):
    """Obtener timestamp del servidor para sincronización TOTP.

    Rate limit: 60 requests/minute per IP
    No requiere autenticación.

    Returns:
        - timestamp: int - Unix timestamp en segundos
        - iso: str - ISO 8601 UTC
    """
    now = datetime.utcnow()
    return {
        "timestamp": int(now.timestamp()),
        "iso": now.isoformat() + "Z"
    }