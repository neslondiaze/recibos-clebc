"""
Servicio de Configuración - Lectura y escritura de parámetros clave-valor.
"""
from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.configuracion import Configuracion


DEFAULT_INSTITUCION = "CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES"
DEFAULT_NOMBRE_SISTEMA = "Sistema de Recibos de Pago - CLEBC"

CLAVE_LOGO_PATH = "logo_path"
CLAVE_INSTITUCION = "institucion"
CLAVE_NOMBRE_SISTEMA = "nombre_sistema"

CLAVES_CONFIGURACION = (
    CLAVE_LOGO_PATH,
    CLAVE_INSTITUCION,
    CLAVE_NOMBRE_SISTEMA,
)


def normalizar_logo_url(logo_path: Optional[str]) -> Optional[str]:
    """Convertir el valor almacenado en una URL pública relativa."""
    if not logo_path:
        return None

    valor = logo_path.strip()
    if not valor:
        return None
    if valor.startswith(("http://", "https://")):
        return valor

    ruta = valor.lstrip("/")
    if ruta.startswith("storage/"):
        return f"/{ruta}"
    return f"/storage/{ruta}"


async def obtener_configuracion(db: AsyncSession) -> Dict[str, Optional[str]]:
    """Obtener la configuración efectiva, aplicando valores por defecto."""
    result = await db.execute(select(Configuracion))
    valores = {item.clave: item.valor for item in result.scalars().all()}

    return {
        CLAVE_LOGO_PATH: valores.get(CLAVE_LOGO_PATH),
        CLAVE_INSTITUCION: valores.get(CLAVE_INSTITUCION) or DEFAULT_INSTITUCION,
        CLAVE_NOMBRE_SISTEMA: valores.get(CLAVE_NOMBRE_SISTEMA) or DEFAULT_NOMBRE_SISTEMA,
    }


async def obtener_valor(
    db: AsyncSession,
    clave: str,
    default: Optional[str] = None,
) -> Optional[str]:
    """Obtener un valor de configuración puntual."""
    result = await db.execute(
        select(Configuracion).where(Configuracion.clave == clave)
    )
    item = result.scalar_one_or_none()
    if item is None or item.valor is None:
        return default
    return item.valor


async def actualizar_configuracion(
    db: AsyncSession,
    valores: Dict[str, Optional[str]],
) -> Dict[str, Optional[str]]:
    """Crear o actualizar los valores de configuración indicados."""
    for clave, valor in valores.items():
        result = await db.execute(
            select(Configuracion).where(Configuracion.clave == clave)
        )
        item = result.scalar_one_or_none()
        if item is None:
            db.add(Configuracion(clave=clave, valor=valor))
        else:
            item.valor = valor

    await db.flush()
    return await obtener_configuracion(db)
