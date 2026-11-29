"""
Esquemas de Catálogos y Configuración del sistema.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ==================== Tipos de Nómina ====================

class TipoNominaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    activo: bool = True
    orden: int = Field(default=0, ge=0)


class TipoNominaUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    activo: Optional[bool] = None
    orden: Optional[int] = Field(None, ge=0)


class TipoNominaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    activo: bool
    orden: int
    creado_en: datetime


# ==================== Tipos de Empleado ====================

class TipoEmpleadoCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    activo: bool = True
    orden: int = Field(default=0, ge=0)


class TipoEmpleadoUpdate(BaseModel):
    nombre: Optional[str] = Field(None, min_length=1, max_length=100)
    activo: Optional[bool] = None
    orden: Optional[int] = Field(None, ge=0)


class TipoEmpleadoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    activo: bool
    orden: int
    creado_en: datetime


# ==================== Configuración ====================

class ConfiguracionPublica(BaseModel):
    logo_url: Optional[str] = None
    institucion: str
    nombre_sistema: str


class ConfiguracionResponse(BaseModel):
    logo_path: Optional[str] = None
    logo_url: Optional[str] = None
    institucion: str
    nombre_sistema: str


class ConfiguracionUpdate(BaseModel):
    logo_path: Optional[str] = Field(None, max_length=500)
    institucion: Optional[str] = Field(None, min_length=1, max_length=200)
    nombre_sistema: Optional[str] = Field(None, min_length=1, max_length=200)


class LogoUploadResponse(BaseModel):
    logo_url: str
