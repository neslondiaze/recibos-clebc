"""
Endpoints públicos de configuración del sistema.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rate_limit import limiter
from app.schemas.catalogo import ConfiguracionPublica
from app.services.configuracion_service import (
    CLAVE_INSTITUCION,
    CLAVE_LOGO_PATH,
    CLAVE_NOMBRE_SISTEMA,
    normalizar_logo_url,
    obtener_configuracion,
)


router = APIRouter()


@router.get("/publica", response_model=ConfiguracionPublica)
@limiter.limit("60/minute")
async def get_configuracion_publica(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Obtener configuración pública (logo, institución y nombre del sistema).

    No requiere autenticación: la usan el login y el encabezado de la aplicación.
    """
    valores = await obtener_configuracion(db)

    return ConfiguracionPublica(
        logo_url=normalizar_logo_url(valores.get(CLAVE_LOGO_PATH)),
        institucion=valores[CLAVE_INSTITUCION],
        nombre_sistema=valores[CLAVE_NOMBRE_SISTEMA],
    )
