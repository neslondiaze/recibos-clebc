"""
Esquemas de Carga Masiva.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
import enum


class EstadoCarga(str, enum.Enum):
    PENDIENTE = "pendiente"
    PROCESANDO = "procesando"
    COMPLETADO = "completado"
    FALLIDO = "fallido"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            normalized = value.lower()
            for member in cls:
                if member.value == normalized:
                    return member
        return None


class CargaMasivaBase(BaseModel):
    archivo_original: str
    tipo_archivo: str = Field(..., pattern="^(CSV|XLSX|PDF)$")


class CargaMasivaResponse(CargaMasivaBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    registros_procesados: int
    registros_exitosos: int
    registros_con_error: int
    estado: EstadoCarga
    subido_por: Optional[int]
    creado_en: datetime
    finalizado_en: Optional[datetime]
    # Métricas extendidas del parser de recibos (default 0 para cargas legacy;
    # procesar_carga las setea como atributos transitorios del ORM).
    empleados_creados: int = 0
    empleados_actualizados: int = 0
    periodos_creados: int = 0
    recibos_creados: int = 0
    recibos_duplicados: int = 0


class CargaErrorDetalle(BaseModel):
    fila: int
    campo: Optional[str] = None
    valor: Optional[str] = None
    error: str


class CargaMasivaDetalle(CargaMasivaResponse):
    detalles_errores: Optional[List[CargaErrorDetalle]] = None