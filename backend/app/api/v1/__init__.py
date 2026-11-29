"""
Routers de la API v1.
"""
from app.api.v1 import auth, empleados, periodos, recibos, cargas, portal, admin, configuracion, notificaciones

__all__ = [
    "auth",
    "empleados",
    "periodos",
    "recibos",
    "cargas",
    "portal",
    "admin",
    "configuracion",
    "notificaciones",
]
