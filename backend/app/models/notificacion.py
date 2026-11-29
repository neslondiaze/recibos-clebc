"""
Modelo de Notificación - Sistema de notificaciones internas.
"""
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Index
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func
from app.core.database import Base


class TipoNotificacion(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    RECIBO_GENERADO = "recibo_generado"
    RECIBO_ENTREGADO = "recibo_entregado"
    PERIODO_CERCANO = "periodo_cercano"
    CARGA_EXITOSA = "carga_exitosa"
    CARGA_FALLIDA = "carga_fallida"
    SISTEMA = "sistema"


class Notificacion(Base):
    __tablename__ = "notificaciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    tipo: Mapped[TipoNotificacion] = mapped_column(String(30), nullable=False, default=TipoNotificacion.INFO)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    mensaje: Mapped[str] = mapped_column(Text, nullable=False)
    leida: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    datos_extra: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    leida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relaciones
    usuario = relationship("Usuario", back_populates="notificaciones")

    __table_args__ = (
        Index("ix_notificaciones_usuario_leida", "usuario_id", "leida"),
        Index("ix_notificaciones_usuario_creado", "usuario_id", "creado_en"),
    )

    def __repr__(self) -> str:
        return f"<Notificacion(id={self.id}, usuario_id={self.usuario_id}, tipo='{self.tipo.value}', leida={self.leida})>"