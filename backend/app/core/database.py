"""
Configuración de base de datos SQLAlchemy asíncrona.
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings
import os


class Base(DeclarativeBase):
    pass


# Engine asíncrono para SQLite
# Usa URI explícita con 4 slashes para path absoluto y modo rwc
engine = create_async_engine(
    "sqlite+aiosqlite:////data/recibos.db?mode=rwc&cache=shared",
    echo=settings.DEBUG,
    future=True,
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    """Dependency para obtener sesión de base de datos."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()