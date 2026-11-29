"""
Agregar tabla de notificaciones.
Revision ID: 62f6de71b17b
Revises: 003_configuracion_catalogos
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '62f6de71b17b'
down_revision = '003_configuracion_catalogos'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'notificaciones',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(length=30), nullable=False, server_default='info'),
        sa.Column('titulo', sa.String(length=200), nullable=False),
        sa.Column('mensaje', sa.Text(), nullable=False),
        sa.Column('leida', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('datos_extra', sa.Text(), nullable=True),
        sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('leida_en', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notificaciones_usuario_leida', 'notificaciones', ['usuario_id', 'leida'], unique=False)
    op.create_index('ix_notificaciones_usuario_creado', 'notificaciones', ['usuario_id', 'creado_en'], unique=False)
    op.create_index('ix_notificaciones_usuario_id', 'notificaciones', ['usuario_id'], unique=False)
    op.create_index('ix_notificaciones_leida', 'notificaciones', ['leida'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_notificaciones_leida', table_name='notificaciones')
    op.drop_index('ix_notificaciones_usuario_creado', table_name='notificaciones')
    op.drop_index('ix_notificaciones_usuario_id', table_name='notificaciones')
    op.drop_index('ix_notificaciones_usuario_leida', table_name='notificaciones')
    op.drop_table('notificaciones')