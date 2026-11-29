"""
Modelo de Empleado - Datos contractuales y de nómina.
"""
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, Boolean, DateTime, Date, Numeric, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Empleado(Base):
    __tablename__ = "empleados"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        unique=True,
        nullable=True
    )
    cedula: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nombres: Mapped[str] = mapped_column(String(100), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo_nomina: Mapped[str] = mapped_column(String(50), nullable=False)  # 'OBREROS FIJOS', 'ADMINISTRATIVOS', etc.
    tipo_empleado: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # 'FIJO', 'CONTRATADO', 'JUBILADO'
    fecha_ingreso: Mapped[date] = mapped_column(Date, nullable=False)
    cargo: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    departamento: Mapped[str] = mapped_column(
        String(100),
        default="DIRECCIÓN DE TALENTO HUMANO",
        nullable=False
    )
    institucion: Mapped[str] = mapped_column(
        String(150),
        default="CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES",
        nullable=False
    )

    # Valores por defecto para conceptos (pueden sobrescribirse por período)
    sueldo_base: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    prima_profesionalizacion: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    prima_antiguedad: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    prima_hijo: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)

    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relaciones
    usuario: Mapped[Optional["Usuario"]] = relationship(
        "Usuario",
        back_populates="empleado",
        foreign_keys="Empleado.usuario_id"
    )
    recibos: Mapped[List["Recibo"]] = relationship(
        "Recibo",
        back_populates="empleado",
        cascade="all, delete-orphan"
    )

    # Índices
    __table_args__ = (
        Index("ix_empleados_activo_tipo", "activo", "tipo_nomina"),
        Index("ix_empleados_nombres_apellidos", "nombres", "apellidos"),
    )

    @property
    def nombre_completo(self) -> str:
        return f"{self.apellidos} {self.nombres}".strip()

    def __repr__(self) -> str:
        return f"<Empleado(id={self.id}, cedula='{self.cedula}', nombre='{self.nombre_completo}')>"