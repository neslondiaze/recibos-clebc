"""
Configuración de Rate Limiting para la API.
Usa slowapi con almacenamiento en memoria (desarrollo) o Redis (producción).
"""
import os
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse

from app.core.config import settings


# Función para obtener la clave de rate limiting (IP por defecto)
def get_rate_limit_key(request: Request) -> str:
    """Obtener clave para rate limiting.

    En producción detrás de proxy, usar X-Forwarded-For o X-Real-IP.
    """
    # Verificar headers de proxy
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    # Fallback a IP directa
    return get_remote_address(request)


# Configurar storage URL para rate limiting
# En desarrollo: memoria (None)
# En producción: Redis via variable de entorno RATELIMIT_STORAGE_URL
RATELIMIT_STORAGE_URL = os.getenv("RATELIMIT_STORAGE_URL")

# Instancia del limiter
limiter = Limiter(
    key_func=get_rate_limit_key,
    default_limits=["100/minute"],  # Límite global por defecto
    storage_uri=RATELIMIT_STORAGE_URL,  # None = memoria, redis://... = Redis
    strategy=os.getenv("RATELIMIT_STRATEGY", "fixed-window"),
)


def setup_rate_limiting(app: FastAPI) -> None:
    """Configurar rate limiting en la aplicación FastAPI."""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def get_rate_limit_status() -> dict:
    """Obtener estado del storage de rate limiting para healthcheck."""
    storage_info = {
        "storage_type": "memory" if RATELIMIT_STORAGE_URL is None else "redis",
        "storage_url": RATELIMIT_STORAGE_URL if RATELIMIT_STORAGE_URL else "in-memory",
        "strategy": os.getenv("RATELIMIT_STRATEGY", "fixed-window"),
    }

    # Verificar conexión a Redis si está configurado
    if RATELIMIT_STORAGE_URL and RATELIMIT_STORAGE_URL.startswith("redis"):
        try:
            import redis
            client = redis.from_url(RATELIMIT_STORAGE_URL, socket_connect_timeout=2)
            client.ping()
            storage_info["redis_connected"] = True
        except Exception as e:
            storage_info["redis_connected"] = False
            storage_info["redis_error"] = str(e)

    return storage_info


# Decoradores específicos para endpoints de auth
# Estos se aplican directamente en los endpoints

# Rate limits documentados:
# - POST /api/v1/auth/login: 5 requests/minute per IP
# - POST /api/v1/auth/register: 10 requests/minute per IP
# - POST /api/v1/auth/2fa/verify: 10 requests/minute per IP
# - POST /api/v1/auth/2fa/setup: 3 requests/minute per IP
# - POST /api/v1/auth/2fa/confirm: 5 requests/minute per IP
# - POST /api/v1/auth/2fa/disable: 5 requests/minute per IP
# - POST /api/v1/auth/refresh: 20 requests/minute per IP