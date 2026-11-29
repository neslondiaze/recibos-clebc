"""
Esquemas de Usuario - Autenticación y perfil.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UsuarioBase(BaseModel):
    email: EmailStr
    nombre_completo: str = Field(..., min_length=2, max_length=255)
    cedula: Optional[str] = Field(None, pattern=r"^\d{7,10}$")
    telefono: Optional[str] = Field(None, max_length=20)
    rol: str = Field(default="empleado", pattern="^(admin|rrhh|empleado)$")


class UsuarioCreate(UsuarioBase):
    cedula: str = Field(..., pattern=r"^\d{7,10}$")
    password: str = Field(..., min_length=8, max_length=100)


class UsuarioUpdate(BaseModel):
    nombre_completo: Optional[str] = Field(None, min_length=2, max_length=255)
    telefono: Optional[str] = Field(None, max_length=20)
    rol: Optional[str] = Field(None, pattern="^(admin|rrhh|empleado)$")
    activo: Optional[bool] = None


class UsuarioResponse(UsuarioBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    activo: bool
    two_fa_enabled: bool
    ultimo_acceso: Optional[datetime]
    creado_en: datetime
    actualizado_en: datetime
    # Override cedula to allow None without pattern validation
    cedula: Optional[str] = None


class UsuarioLogin(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None  # Código 2FA si está habilitado


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos
    requires_2fa: bool = False


class TokenRefresh(BaseModel):
    refresh_token: str


class TwoFASetup(BaseModel):
    secret: str
    qr_code_base64: str
    backup_codes: List[str]
    issuer: str = "CLEBC Recibos"


class TwoFAVerify(BaseModel):
    totp_code: str = Field(..., min_length=6, max_length=20)


class TwoFADisable(BaseModel):
    totp_code: str = Field(..., pattern=r"^\d{6}$")
    # Opcional: usar código de respaldo
    backup_code: Optional[str] = None


class RolUpdate(BaseModel):
    rol: str = Field(..., pattern="^(admin|rrhh|empleado)$")