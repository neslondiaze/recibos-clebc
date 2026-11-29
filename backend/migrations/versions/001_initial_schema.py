"""
Migración inicial - Esquema completo de base de datos.
Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-23
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Tabla usuarios
    op.create_table(
        'usuarios',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('nombre_completo', sa.String(length=255), nullable=False),
        sa.Column('cedula', sa.String(length=20), nullable=True),
        sa.Column('rol', sa.Enum('admin', 'rrhh', 'empleado', name='rolusuario'), nullable=False, server_default='empleado'),
        sa.Column('telefono', sa.String(length=20), nullable=True),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('two_fa_secret', sa.String(length=32), nullable=True),
        sa.Column('two_fa_enabled', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('two_fa_backup_codes', sa.Text(), nullable=True),
        sa.Column('ultimo_acceso', sa.DateTime(), nullable=True),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('actualizado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('cedula'),
    )
    op.create_index('ix_usuarios_activo_rol', 'usuarios', ['activo', 'rol'])

    # Tabla empleados
    op.create_table(
        'empleados',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=True),
        sa.Column('cedula', sa.String(length=20), nullable=False),
        sa.Column('nombres', sa.String(length=100), nullable=False),
        sa.Column('apellidos', sa.String(length=100), nullable=False),
        sa.Column('tipo_nomina', sa.String(length=50), nullable=False),
        sa.Column('fecha_ingreso', sa.Date(), nullable=False),
        sa.Column('cargo', sa.String(length=100), nullable=True),
        sa.Column('departamento', sa.String(length=100), nullable=False, server_default='DIRECCIÓN DE TALENTO HUMANO'),
        sa.Column('institucion', sa.String(length=150), nullable=False, server_default='CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES'),
        sa.Column('sueldo_base', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('prima_profesionalizacion', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('prima_antiguedad', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('prima_hijo', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('actualizado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('cedula'),
    )
    op.create_index('ix_empleados_activo_tipo', 'empleados', ['activo', 'tipo_nomina'])
    op.create_index('ix_empleados_nombres_apellidos', 'empleados', ['nombres', 'apellidos'])

    # Tabla conceptos
    op.create_table(
        'conceptos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('codigo', sa.String(length=30), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('tipo', sa.Enum('ASIGNACION', 'DEDUCCION', name='tipoconcepto'), nullable=False),
        sa.Column('es_fijo', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('valor_por_defecto', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('formula', sa.String(length=255), nullable=True),
        sa.Column('orden', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('activo', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('codigo'),
    )
    op.create_index('ix_conceptos_tipo_orden', 'conceptos', ['tipo', 'orden'])

    # Tabla periodos
    op.create_table(
        'periodos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('anio', sa.Integer(), nullable=False),
        sa.Column('mes', sa.Integer(), nullable=False),
        sa.Column('quincena', sa.Integer(), nullable=False),
        sa.Column('fecha_inicio', sa.Date(), nullable=False),
        sa.Column('fecha_fin', sa.Date(), nullable=False),
        sa.Column('fecha_procesamiento', sa.Date(), nullable=True),
        sa.Column('estado', sa.Enum('abierto', 'procesando', 'cerrado', 'publicado', name='estadoperiodo'), nullable=False, server_default='abierto'),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('anio', 'mes', 'quincena', name='uq_periodo_anio_mes_quincena'),
    )
    op.create_index('ix_periodos_estado_fecha', 'periodos', ['estado', 'fecha_inicio'])

    # Tabla recibos
    op.create_table(
        'recibos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('empleado_id', sa.Integer(), nullable=False),
        sa.Column('periodo_id', sa.Integer(), nullable=False),
        sa.Column('fecha_emision', sa.Date(), nullable=False, server_default=sa.text('CURRENT_DATE')),
        sa.Column('total_asignaciones', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('total_deducciones', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('neto_a_cobrar', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('ajuste_centavos', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('estado', sa.Enum('borrador', 'generado', 'entregado', 'anulado', name='estadorecibo'), nullable=False, server_default='borrador'),
        sa.Column('archivo_pdf_path', sa.String(length=500), nullable=True),
        sa.Column('hash_contenido', sa.String(length=64), nullable=True),
        sa.Column('generado_por', sa.Integer(), nullable=True),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('actualizado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['empleado_id'], ['empleados.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['generado_por'], ['usuarios.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['periodo_id'], ['periodos.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('empleado_id', 'periodo_id', name='uq_recibo_empleado_periodo'),
    )
    op.create_index('ix_recibos_estado_fecha', 'recibos', ['estado', 'fecha_emision'])
    op.create_index('ix_recibos_periodo_estado', 'recibos', ['periodo_id', 'estado'])

    # Tabla recibo_detalle
    op.create_table(
        'recibo_detalle',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recibo_id', sa.Integer(), nullable=False),
        sa.Column('concepto_id', sa.Integer(), nullable=False),
        sa.Column('valor', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('orden', sa.Integer(), nullable=False, server_default='0'),
        sa.ForeignKeyConstraint(['concepto_id'], ['conceptos.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['recibo_id'], ['recibos.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_recibo_detalle_recibo_orden', 'recibo_detalle', ['recibo_id', 'orden'])

    # Tabla cargas_masivas
    op.create_table(
        'cargas_masivas',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('archivo_original', sa.String(length=255), nullable=False),
        sa.Column('tipo_archivo', sa.String(length=10), nullable=False),
        sa.Column('registros_procesados', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('registros_exitosos', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('registros_con_error', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('detalles_errores', sa.Text(), nullable=True),
        sa.Column('estado', sa.Enum('pendiente', 'procesando', 'completado', 'fallido', name='estadocarga'), nullable=False, server_default='pendiente'),
        sa.Column('subido_por', sa.Integer(), nullable=True),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('finalizado_en', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['subido_por'], ['usuarios.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_cargas_estado_fecha', 'cargas_masivas', ['estado', 'creado_en'])
    op.create_index('ix_cargas_subido_por', 'cargas_masivas', ['subido_por'])

    # Tabla auditoria_logs
    op.create_table(
        'auditoria_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=True),
        sa.Column('accion', sa.String(length=50), nullable=False),
        sa.Column('entidad', sa.String(length=50), nullable=True),
        sa.Column('entidad_id', sa.Integer(), nullable=True),
        sa.Column('detalle', sa.Text(), nullable=True),
        sa.Column('ip_origen', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('creado_en', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_auditoria_usuario_fecha', 'auditoria_logs', ['usuario_id', 'creado_en'])
    op.create_index('ix_auditoria_accion_fecha', 'auditoria_logs', ['accion', 'creado_en'])
    op.create_index('ix_auditoria_entidad', 'auditoria_logs', ['entidad', 'entidad_id'])


def downgrade() -> None:
    op.drop_table('auditoria_logs')
    op.drop_table('cargas_masivas')
    op.drop_table('recibo_detalle')
    op.drop_table('recibos')
    op.drop_table('periodos')
    op.drop_table('conceptos')
    op.drop_table('empleados')
    op.drop_table('usuarios')