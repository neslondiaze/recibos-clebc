"""
Esquemas de Empleado - Datos contractuales y nómina.
"""
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, computed_field
from decimal import Decimal


class EmpleadoBase(BaseModel):
    cedula: str = Field(..., pattern=r"^\d{7,10}$")
    nombres: str = Field(..., min_length=1, max_length=100)
    apellidos: str = Field(..., min_length=1, max_length=100)
    tipo_nomina: str = Field(..., min_length=1, max_length=50)
    tipo_empleado: Optional[str] = Field(None, max_length=50)
    fecha_ingreso: date
    cargo: Optional[str] = Field(None, max_length=100)
    departamento: str = Field(default="DIRECCIÓN DE TALENTO HUMANO", max_length=100)
    institucion: str = Field(
        default="CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES",
        max_length=150
    )
    sueldo_base: Decimal = Field(default=Decimal("0"), ge=0)
    prima_profesionalizacion: Decimal = Field(default=Decimal("0"), ge=0)
    prima_antiguedad: Decimal = Field(default=Decimal("0"), ge=0)
    prima_hijo: Decimal = Field(default=Decimal("0"), ge=0)


class EmpleadoCreate(EmpleadoBase):
    pass


class EmpleadoUpdate(BaseModel):
    cedula: Optional[str] = Field(None, pattern=r"^\d{7,10}$")
    nombres: Optional[str] = Field(None, min_length=1, max_length=100)
    apellidos: Optional[str] = Field(None, min_length=1, max_length=100)
    tipo_nomina: Optional[str] = Field(None, min_length=1, max_length=50)
    tipo_empleado: Optional[str] = Field(None, max_length=50)
    fecha_ingreso: Optional[date] = None
    cargo: Optional[str] = Field(None, max_length=100)
    departamento: Optional[str] = Field(None, max_length=100)
    institucion: Optional[str] = Field(None, max_length=150)
    sueldo_base: Optional[Decimal] = Field(None, ge=0)
    prima_profesionalizacion: Optional[Decimal] = Field(None, ge=0)
    prima_antiguedad: Optional[Decimal] = Field(None, ge=0)
    prima_hijo: Optional[Decimal] = Field(None, ge=0)
    activo: Optional[bool] = None


class EmpleadoResponse(EmpleadoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: Optional[int]
    activo: bool
    creado_en: datetime
    actualizado_en: datetime
    @computed_field
    @property
    def nombre_completo(self) -> str:
        return f"{self.apellidos} {self.nombres}".strip()


class EmpleadoList(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cedula: str
    nombres: str
    apellidos: str
    tipo_nomina: str
    cargo: Optional[str]
    activo: bool
    nombre_completo: str


# Para importaciones masivas
class EmpleadoImportRow(BaseModel):
    cedula: str
    nombres: str
    apellidos: str
    tipo_nomina: str
    fecha_ingreso: str  # Se parseará a date
    cargo: Optional[str] = None
    sueldo_base: Optional[Decimal] = None
    prima_profesionalizacion: Optional[Decimal] = None
    prima_antiguedad: Optional[Decimal] = None
    prima_hijo: Optional[Decimal] = None
    retencion_sso: Optional[Decimal] = None
    retencion_pf: Optional[Decimal] = None
    retencion_faov: Optional[Decimal] = None
    retencion_fjp: Optional[Decimal] = None
    retencion_catraclec: Optional[Decimal] = None
    retencion_siun: Optional[Decimal] = None
    periodo_anio: int
    periodo_mes: int
    periodo_quincena: int


class EmpleadoImportResult(BaseModel):
    row: int
    success: bool
    empleado_id: Optional[int] = None
    recibo_id: Optional[int] = None
    errors: List[str] = []