"""
Esquemas Pydantic para Notificaciones.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.notificacion import TipoNotificacion


class NotificacionBase(BaseModel):
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    datos_extra: Optional[str] = None


class NotificacionCreate(NotificacionBase):
    usuario_id: int


class NotificacionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    leida: bool
    datos_extra: Optional[str]
    creado_en: datetime
    leida_en: Optional[datetime]


class NotificacionListParams(BaseModel):
    leida: Optional[bool] = None
    tipo: Optional[TipoNotificacion] = None
    page: int = 1
    page_size: int = 20