"""
Modelo de Período - Quincenas de nómina.
"""
from datetime import datetime, date
from typing import Optional, List
from enum import Enum
from sqlalchemy import String, DateTime, Date, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EstadoPeriodo(str, Enum):
    ABIERTO = "abierto"
    CERRADO = "cerrado"
    PROCESANDO = "procesando"
    PAGADO = "pagado"


class Periodo(Base):
    __tablename__ = "periodos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    anio: Mapped[int] = mapped_column(nullable=False)
    mes: Mapped[int] = mapped_column(nullable=False)  # 1-12
    quincena: Mapped[int] = mapped_column(nullable=False)  # 1 = 1-15, 2 = 16-fin
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_fin: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_pago: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fecha_procesamiento: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    estado: Mapped[EstadoPeriodo] = mapped_column(
        SQLEnum(EstadoPeriodo), default=EstadoPeriodo.ABIERTO, nullable=False
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # Relaciones
    recibos: Mapped[List["Recibo"]] = relationship(
        "Recibo",
        back_populates="periodo",
        cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        Index("ix_periodos_anio_mes_quincena", "anio", "mes", "quincena", unique=True),
    )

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

    def __repr__(self) -> str:
        return f"<Periodo({self.nombre})>"