"""
Entorno de Alembic para migraciones asíncronas.
"""
import sys
import os
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Agregar path del proyecto
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.core.config import settings
from app.core.database import Base
from app.models import *  # Importar todos los modelos

# Configuración de Alembic
config = context.config

# Interpretar config file para logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata objetivo para autogeneración
target_metadata = Base.metadata


def get_url():
    """Obtener URL de base de datos desde settings."""
    # The DATABASE_URL is sqlite:////data/recibos.db (absolute path with 4 slashes)
    # We need to convert to sqlite+aiosqlite:////data/recibos.db (still 4 slashes)
    url = settings.DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://")
    return url


def run_migrations_offline() -> None:
    """Ejecutar migraciones en modo offline."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Ejecutar migraciones en modo online asíncrono."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Ejecutar migraciones en modo online."""
    import asyncio
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()