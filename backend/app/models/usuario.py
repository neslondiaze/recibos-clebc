"""
Modelo de Usuario - Autenticación y autorización.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Boolean, DateTime, Enum as SQLEnum, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.core.database import Base


class RolUsuario(str, enum.Enum):
    ADMIN = "admin"
    RRHH = "rrhh"
    EMPLEADO = "empleado"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_completo: Mapped[str] = mapped_column(String(255), nullable=False)
    cedula: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True, index=True)
    rol: Mapped[RolUsuario] = mapped_column(
        SQLEnum(RolUsuario),
        nullable=False,
        default=RolUsuario.EMPLEADO
    )
    telefono: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # 2FA
    two_fa_secret: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    two_fa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    two_fa_backup_codes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    # Timestamps
    ultimo_acceso: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relaciones
    empleado: Mapped[Optional["Empleado"]] = relationship(
        "Empleado",
        back_populates="usuario",
        uselist=False
    )
    recibos_generados: Mapped[List["Recibo"]] = relationship(
        "Recibo",
        back_populates="generado_por_usuario",
        foreign_keys="Recibo.generado_por"
    )
    cargas_subidas: Mapped[List["CargaMasiva"]] = relationship(
        "CargaMasiva",
        back_populates="subido_por_usuario"
    )
    auditoria_logs: Mapped[List["AuditoriaLog"]] = relationship(
        "AuditoriaLog",
        back_populates="usuario"
    )
    notificaciones: Mapped[List["Notificacion"]] = relationship(
        "Notificacion",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )

    # Índices compuestos
    __table_args__ = (
        Index("ix_usuarios_activo_rol", "activo", "rol"),
    )

    def __repr__(self) -> str:
        return f"<Usuario(id={self.id}, email='{self.email}', rol='{self.rol.value}')>"