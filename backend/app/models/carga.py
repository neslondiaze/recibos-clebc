"""
Modelo de Carga Masiva - Auditoría de uploads de RRHH.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, Enum as SQLEnum, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.core.database import Base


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


class CargaMasiva(Base):
    __tablename__ = "cargas_masivas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    archivo_original: Mapped[str] = mapped_column(String(255), nullable=False)
    tipo_archivo: Mapped[str] = mapped_column(String(10), nullable=False)  # CSV, XLSX, PDF
    registros_procesados: Mapped[int] = mapped_column(default=0, nullable=False)
    registros_exitosos: Mapped[int] = mapped_column(default=0, nullable=False)
    registros_con_error: Mapped[int] = mapped_column(default=0, nullable=False)
    detalles_errores: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    estado: Mapped[EstadoCarga] = mapped_column(
        SQLEnum(EstadoCarga),
        default=EstadoCarga.PENDIENTE,
        nullable=False
    )
    subido_por: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    finalizado_en: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relaciones
    subido_por_usuario: Mapped[Optional["Usuario"]] = relationship(
        "Usuario",
        back_populates="cargas_subidas"
    )

    __table_args__ = (
        Index("ix_cargas_estado_fecha", "estado", "creado_en"),
        Index("ix_cargas_subido_por", "subido_por"),
    )

    def __repr__(self) -> str:
        return f"<CargaMasiva(id={self.id}, archivo='{self.archivo_original}', estado='{self.estado.value}')>"