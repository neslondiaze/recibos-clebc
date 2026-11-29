"""
Agregar catálogos configurables, configuración clave-valor y tipo_empleado.

Revision ID: 003_configuracion_catalogos
Revises: 001_initial_schema
Create Date: 2026-11-26
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '003_configuracion_catalogos'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def _tablas_existentes() -> set:
    inspector = sa.inspect(op.get_bind())
    return set(inspector.get_table_names())


def _columnas_existentes(tabla: str) -> set:
    inspector = sa.inspect(op.get_bind())
    return {columna["name"] for columna in inspector.get_columns(tabla)}


def upgrade() -> None:
    tablas = _tablas_existentes()

    if 'tipos_nomina' not in tablas:
        op.create_table(
            'tipos_nomina',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('nombre', sa.String(length=100), nullable=False),
            sa.Column('activo', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('orden', sa.Integer(), nullable=False, server_default='0'),
            sa.Column(
                'creado_en',
                sa.DateTime(),
                nullable=False,
                server_default=sa.text('CURRENT_TIMESTAMP'),
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_tipos_nomina_nombre', 'tipos_nomina', ['nombre'], unique=True)

    if 'tipos_empleado' not in tablas:
        op.create_table(
            'tipos_empleado',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('nombre', sa.String(length=100), nullable=False),
            sa.Column('activo', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('orden', sa.Integer(), nullable=False, server_default='0'),
            sa.Column(
                'creado_en',
                sa.DateTime(),
                nullable=False,
                server_default=sa.text('CURRENT_TIMESTAMP'),
            ),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_tipos_empleado_nombre', 'tipos_empleado', ['nombre'], unique=True)

    if 'configuracion' not in tablas:
        op.create_table(
            'configuracion',
            sa.Column('clave', sa.String(length=100), nullable=False),
            sa.Column('valor', sa.Text(), nullable=True),
            sa.Column(
                'actualizado_en',
                sa.DateTime(),
                nullable=False,
                server_default=sa.text('CURRENT_TIMESTAMP'),
            ),
            sa.PrimaryKeyConstraint('clave'),
        )

    columnas_empleados = _columnas_existentes('empleados')
    if 'tipo_empleado' not in columnas_empleados:
        op.add_column(
            'empleados',
            sa.Column('tipo_empleado', sa.String(length=50), nullable=True),
        )


def downgrade() -> None:
    columnas_empleados = _columnas_existentes('empleados')
    if 'tipo_empleado' in columnas_empleados:
        op.drop_column('empleados', 'tipo_empleado')

    tablas = _tablas_existentes()
    if 'configuracion' in tablas:
        op.drop_table('configuracion')
    if 'tipos_empleado' in tablas:
        op.drop_index('ix_tipos_empleado_nombre', table_name='tipos_empleado')
        op.drop_table('tipos_empleado')
    if 'tipos_nomina' in tablas:
        op.drop_index('ix_tipos_nomina_nombre', table_name='tipos_nomina')
        op.drop_table('tipos_nomina')
