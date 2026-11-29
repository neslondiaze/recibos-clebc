"""
Esquemas de Auditoría.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class AuditoriaLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: Optional[int]
    usuario_email: Optional[str] = None
    accion: str
    entidad: Optional[str]
    entidad_id: Optional[int]
    detalle: Optional[str]
    ip_origen: Optional[str]
    user_agent: Optional[str]
    creado_en: datetime