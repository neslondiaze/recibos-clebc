"""
Modelo de Auditoría - Logs de trazabilidad completa.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AuditoriaLog(Base):
    __tablename__ = "auditoria_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True
    )
    accion: Mapped[str] = mapped_column(String(50), nullable=False)  # LOGIN, UPLOAD, DOWNLOAD, GENERATE, DELETE, etc.
    entidad: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # recibos, empleados, usuarios, etc.
    entidad_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    detalle: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON
    ip_origen: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # Relaciones
    usuario: Mapped[Optional["Usuario"]] = relationship(
        "Usuario",
        back_populates="auditoria_logs"
    )

    __table_args__ = (
        Index("ix_auditoria_usuario_fecha", "usuario_id", "creado_en"),
        Index("ix_auditoria_accion_fecha", "accion", "creado_en"),
        Index("ix_auditoria_entidad", "entidad", "entidad_id"),
    )

    def __repr__(self) -> str:
        return f"<AuditoriaLog(id={self.id}, accion='{self.accion}', entidad='{self.entidad}', usuario_id={self.usuario_id})>"