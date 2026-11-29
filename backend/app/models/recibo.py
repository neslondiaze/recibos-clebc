"""
Modelos de Recibo y ReciboDetalle - Recibos de pago generados.
"""
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, DateTime, Date, Numeric, ForeignKey, Enum as SQLEnum, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.core.database import Base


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


class Recibo(Base):
    __tablename__ = "recibos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    empleado_id: Mapped[int] = mapped_column(
        ForeignKey("empleados.id", ondelete="RESTRICT"),
        nullable=False
    )
    periodo_id: Mapped[int] = mapped_column(
        ForeignKey("periodos.id", ondelete="RESTRICT"),
        nullable=False
    )
    fecha_emision: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    total_asignaciones: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    total_deducciones: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    neto_a_cobrar: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    ajuste_centavos: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    estado: Mapped[EstadoRecibo] = mapped_column(
        SQLEnum(EstadoRecibo),
        default=EstadoRecibo.BORRADOR,
        nullable=False
    )
    archivo_pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    hash_contenido: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)  # SHA256
    generado_por: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relaciones
    empleado: Mapped["Empleado"] = relationship(
        "Empleado",
        back_populates="recibos"
    )
    periodo: Mapped["Periodo"] = relationship(
        "Periodo",
        back_populates="recibos"
    )
    generado_por_usuario: Mapped[Optional["Usuario"]] = relationship(
        "Usuario",
        back_populates="recibos_generados",
        foreign_keys=[generado_por]
    )
    detalles: Mapped[List["ReciboDetalle"]] = relationship(
        "ReciboDetalle",
        back_populates="recibo",
        cascade="all, delete-orphan",
        order_by="ReciboDetalle.orden"
    )

    # Constraints
    __table_args__ = (
        Index("ix_recibos_empleado_periodo", "empleado_id", "periodo_id", unique=True),
        Index("ix_recibos_estado_fecha", "estado", "fecha_emision"),
        Index("ix_recibos_periodo_estado", "periodo_id", "estado"),
    )

    def __repr__(self) -> str:
        return f"<Recibo(id={self.id}, empleado_id={self.empleado_id}, periodo_id={self.periodo_id}, neto={self.neto_a_cobrar})>"


class ReciboDetalle(Base):
    __tablename__ = "recibo_detalle"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    recibo_id: Mapped[int] = mapped_column(
        ForeignKey("recibos.id", ondelete="CASCADE"),
        nullable=False
    )
    concepto_id: Mapped[int] = mapped_column(
        ForeignKey("conceptos.id", ondelete="RESTRICT"),
        nullable=False
    )
    valor: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    orden: Mapped[int] = mapped_column(default=0, nullable=False)

    # Relaciones
    recibo: Mapped["Recibo"] = relationship("Recibo", back_populates="detalles")
    concepto: Mapped["Concepto"] = relationship("Concepto")

    __table_args__ = (
        Index("ix_recibo_detalle_recibo_orden", "recibo_id", "orden"),
    )

    def __repr__(self) -> str:
        return f"<ReciboDetalle(recibo_id={self.recibo_id}, concepto_id={self.concepto_id}, valor={self.valor})>"