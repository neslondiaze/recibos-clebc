"""
Script de datos semilla para desarrollo y producción.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal

from app.core.database import engine, AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.usuario import Usuario, RolUsuario
from app.models.concepto import Concepto, TipoConcepto
from app.models.tipo_nomina import TipoNomina
from app.models.tipo_empleado import TipoEmpleado
from app.models.configuracion import Configuracion


CONCEPTOS_SEMILLA = [
    # Asignaciones
    {"codigo": "SUELDO", "nombre": "SUELDO", "tipo": TipoConcepto.ASIGNACION, "orden": 1, "valor_por_defecto": 0},
    {"codigo": "PRIMA_PROF", "nombre": "PRIMA DE PROFESIONALIZACION", "tipo": TipoConcepto.ASIGNACION, "orden": 2, "valor_por_defecto": 0},
    {"codigo": "PRIMA_ANT", "nombre": "PRIMA POR ANTIGÜEDAD", "tipo": TipoConcepto.ASIGNACION, "orden": 3, "valor_por_defecto": 0},
    {"codigo": "PRIMA_HIJO", "nombre": "PRIMA POR HIJO", "tipo": TipoConcepto.ASIGNACION, "orden": 4, "valor_por_defecto": 0},
    # Deducciones
    {"codigo": "RET_SSO", "nombre": "RETENCION S.S.O.", "tipo": TipoConcepto.DEDUCCION, "orden": 1, "valor_por_defecto": 0},
    {"codigo": "RET_PF", "nombre": "RETENCION P.F", "tipo": TipoConcepto.DEDUCCION, "orden": 2, "valor_por_defecto": 0},
    {"codigo": "RET_FAOV", "nombre": "RETENCION F.A.O.V.", "tipo": TipoConcepto.DEDUCCION, "orden": 3, "valor_por_defecto": 0},
    {"codigo": "RET_FJP", "nombre": "RETENCION F.J.P", "tipo": TipoConcepto.DEDUCCION, "orden": 4, "valor_por_defecto": 0},
    {"codigo": "RET_CATRACLEC", "nombre": "RETENCION CATRACLEC", "tipo": TipoConcepto.DEDUCCION, "orden": 5, "valor_por_defecto": 0},
    {"codigo": "RET_SIUN", "nombre": "RETENCION SIUNTRADELPOLECO", "tipo": TipoConcepto.DEDUCCION, "orden": 6, "valor_por_defecto": 0},
]

TIPOS_NOMINA_SEMILLA = [
    {"nombre": "ADMINISTRATIVOS", "orden": 1},
    {"nombre": "OBREROS FIJOS", "orden": 2},
    {"nombre": "OBREROS CONTRATADOS", "orden": 3},
    {"nombre": "JUBILADOS", "orden": 4},
    {"nombre": "PENSIONADOS", "orden": 5},
]

TIPOS_EMPLEADO_SEMILLA = [
    {"nombre": "FIJO", "orden": 1},
    {"nombre": "CONTRATADO", "orden": 2},
    {"nombre": "JUBILADO", "orden": 3},
]

CONFIGURACION_SEMILLA = {
    "institucion": "CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES",
    "nombre_sistema": "Sistema de Recibos de Pago - CLEBC",
}


async def seed_conceptos(db: AsyncSession) -> int:
    """Insertar conceptos maestros si no existen."""
    count = 0
    for concepto_data in CONCEPTOS_SEMILLA:
        result = await db.execute(select(Concepto).where(Concepto.codigo == concepto_data["codigo"]))
        if not result.scalar_one_or_none():
            concepto = Concepto(**concepto_data)
            db.add(concepto)
            count += 1
    await db.commit()
    return count


async def seed_tipos_nomina(db: AsyncSession) -> int:
    """Insertar tipos de nómina por defecto si no existen."""
    count = 0
    for tipo_data in TIPOS_NOMINA_SEMILLA:
        result = await db.execute(
            select(TipoNomina).where(
                func.lower(TipoNomina.nombre) == tipo_data["nombre"].lower()
            )
        )
        if not result.scalar_one_or_none():
            db.add(TipoNomina(activo=True, **tipo_data))
            count += 1
    await db.commit()
    return count


async def seed_tipos_empleado(db: AsyncSession) -> int:
    """Insertar tipos de empleado por defecto si no existen."""
    count = 0
    for tipo_data in TIPOS_EMPLEADO_SEMILLA:
        result = await db.execute(
            select(TipoEmpleado).where(
                func.lower(TipoEmpleado.nombre) == tipo_data["nombre"].lower()
            )
        )
        if not result.scalar_one_or_none():
            db.add(TipoEmpleado(activo=True, **tipo_data))
            count += 1
    await db.commit()
    return count


async def seed_configuracion(db: AsyncSession) -> int:
    """Insertar valores de configuración por defecto si no existen."""
    count = 0
    for clave, valor in CONFIGURACION_SEMILLA.items():
        result = await db.execute(
            select(Configuracion).where(Configuracion.clave == clave)
        )
        if not result.scalar_one_or_none():
            db.add(Configuracion(clave=clave, valor=valor))
            count += 1
    await db.commit()
    return count


async def seed_admin_user(db: AsyncSession, email: str = "admin@clebc.gob.ve", password: str = "Admin2026!") -> bool:
    """Crear usuario administrador por defecto."""
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    if result.scalar_one_or_none():
        return False

    admin = Usuario(
        email=email,
        password_hash=get_password_hash(password),
        nombre_completo="Administrador del Sistema",
        cedula=None,
        rol=RolUsuario.ADMIN,
        telefono=None,
        activo=True,
        two_fa_enabled=False,
    )
    db.add(admin)
    await db.commit()
    return True


async def run_seeds():
    """Ejecutar todos los seeds."""
    async with AsyncSessionLocal() as db:
        conceptos_count = await seed_conceptos(db)
        tipos_nomina_count = await seed_tipos_nomina(db)
        tipos_empleado_count = await seed_tipos_empleado(db)
        configuracion_count = await seed_configuracion(db)
        admin_created = await seed_admin_user(db)
        print(
            "✅ Seeds completados: "
            f"{conceptos_count} conceptos, "
            f"{tipos_nomina_count} tipos de nómina, "
            f"{tipos_empleado_count} tipos de empleado, "
            f"{configuracion_count} valores de configuración insertados; "
            f"admin creado: {admin_created}"
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_seeds())
