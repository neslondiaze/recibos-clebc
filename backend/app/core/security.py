"""
Utilidades de seguridad: hashing, JWT, 2FA TOTP.
"""
from datetime import datetime, timedelta
from typing import Optional, List
import secrets
import pyotp
import qrcode
from io import BytesIO
import base64

from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import BaseModel

from app.core.config import settings


# Password hashing
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verificar contraseña en texto plano contra hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generar hash sha256_crypt de contraseña."""
    return pwd_context.hash(password)


# JWT Tokens
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Crear token de acceso JWT."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict) -> str:
    """Crear token de refresco JWT."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    """Decodificar y validar token JWT."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return {}


def verify_token_type(token: str, expected_type: str) -> bool:
    """Verificar que el token sea del tipo esperado."""
    payload = decode_token(token)
    return payload.get("type") == expected_type


# 2FA TOTP
class TwoFASetup(BaseModel):
    """Respuesta para configuración 2FA."""
    secret: str
    qr_code_base64: str
    backup_codes: List[str]
    issuer: str = settings.TOTP_ISSUER


def generate_2fa_secret() -> str:
    """Generar secreto base32 para TOTP."""
    return pyotp.random_base32()


def generate_backup_codes(count: int = 10) -> List[str]:
    """Generar códigos de respaldo para 2FA."""
    return [secrets.token_hex(4).upper() for _ in range(count)]


def get_totp_uri(secret: str, email: str, issuer: str = None) -> str:
    """Generar URI para código QR de TOTP."""
    if issuer is None:
        issuer = settings.TOTP_ISSUER
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def generate_qr_code_base64(uri: str) -> str:
    """Generar código QR en base64."""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()


def verify_totp(secret: str, token: str, window: int = 2) -> bool:
    """Verificar código TOTP con ventana de tolerancia."""
    totp = pyotp.TOTP(secret)
    return totp.verify(token, valid_window=window)


def setup_2fa(email: str) -> TwoFASetup:
    """Configurar 2FA completo para un usuario."""
    secret = generate_2fa_secret()
    backup_codes = generate_backup_codes()
    uri = get_totp_uri(secret, email)
    qr_code = generate_qr_code_base64(uri)
    return TwoFASetup(
        secret=secret,
        qr_code_base64=qr_code,
        backup_codes=backup_codes
    )