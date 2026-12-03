"""
Esquemas de Período - Quincenas de nómina.
"""
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class PeriodoBase(BaseModel):
    anio: int = Field(..., ge=2020, le=2050)
    mes: int = Field(..., ge=1, le=12)
    quincena: int = Field(..., ge=1, le=2)
    fecha_inicio: date
    fecha_fin: date
    fecha_pago: Optional[date] = None


class PeriodoCreate(PeriodoBase):
    pass


class PeriodoUpdate(BaseModel):
    anio: Optional[int] = Field(None, ge=2020, le=2050)
    mes: Optional[int] = Field(None, ge=1, le=12)
    quincena: Optional[int] = Field(None, ge=1, le=2)
    fecha_inicio: Optional[date] = None
    fecha_fin: Optional[date] = None
    fecha_pago: Optional[date] = None
    estado: Optional[str] = None


class PeriodoResponse(PeriodoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    estado: str
    fecha_procesamiento: Optional[date]
    creado_en: datetime

    @property
    def nombre(self) -> str:
        meses = [
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]
        quincena_str = "1ª Quincena" if self.quincena == 1 else "2ª Quincena"
        return f"{quincena_str} {meses[self.mes - 1]} {self.anio}"

    @property
    def periodo_key(self) -> str:
        return f"{self.anio}-{self.mes:02d}-Q{self.quincena}"