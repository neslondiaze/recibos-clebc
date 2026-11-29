"""
Esquemas de Recibo - Recibos de pago generados.
"""
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
import enum


class EstadoRecibo(str, enum.Enum):
    BORRADOR = "borrador"
    GENERADO = "generado"
    ENTREGADO = "entregado"
    ANULADO = "anulado"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            normalized = value.lower()
            for member in cls:
                if member.value == normalized:
                    return member
        return None


class ReciboDetalleBase(BaseModel):
    concepto_id: int
    concepto_codigo: str
    concepto_nombre: str
    concepto_tipo: str  # ASIGNACION / DEDUCCION
    valor: Decimal = Field(...)
    orden: int


class ReciboDetalleResponse(ReciboDetalleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ReciboBase(BaseModel):
    empleado_id: int
    periodo_id: int
    fecha_emision: date = Field(default_factory=date.today)


class ReciboGenerarMasivo(BaseModel):
    periodo_id: int
    empleado_ids: Optional[List[int]] = None  # None = todos los activos
    forzar_regeneracion: bool = False


class ReciboFiltros(BaseModel):
    empleado_id: Optional[int] = None
    periodo_id: Optional[int] = None
    estado: Optional[EstadoRecibo] = None
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ReciboResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    empleado_id: int
    empleado_nombre: str
    empleado_cedula: str
    periodo_id: int
    periodo_nombre: str
    fecha_emision: date
    total_asignaciones: Decimal
    total_deducciones: Decimal
    neto_a_cobrar: Decimal
    ajuste_centavos: Decimal
    estado: EstadoRecibo
    archivo_pdf_path: Optional[str]
    hash_contenido: Optional[str]
    generado_por: Optional[int]
    creado_en: datetime
    actualizado_en: datetime
    detalles: List[ReciboDetalleResponse] = []


# Para el portal del empleado (versión simplificada)
class ReciboPortalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    periodo_nombre: str
    fecha_emision: date
    neto_a_cobrar: Decimal
    estado: EstadoRecibo
    archivo_pdf_path: Optional[str]