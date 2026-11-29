"""
Modelo de Concepto - Catálogo maestro de asignaciones y deducciones.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, Numeric, Enum as SQLEnum, Index
from sqlalchemy.orm import Mapped, mapped_column
import enum

from app.core.database import Base


class TipoConcepto(str, enum.Enum):
    ASIGNACION = "ASIGNACION"
    DEDUCCION = "DEDUCCION"


class Concepto(Base):
    __tablename__ = "conceptos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo: Mapped[TipoConcepto] = mapped_column(
        SQLEnum(TipoConcepto),
        nullable=False
    )
    es_fijo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    valor_por_defecto: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    formula: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Expresión para cálculo dinámico
    orden: Mapped[int] = mapped_column(default=0, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_conceptos_tipo_orden", "tipo", "orden"),
    )

    def __repr__(self) -> str:
        return f"<Concepto(codigo='{self.codigo}', nombre='{self.nombre}', tipo='{self.tipo.value}')>"