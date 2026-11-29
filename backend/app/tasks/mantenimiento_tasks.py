"""
Tareas Celery para mantenimiento programado (cron jobs).
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, delete, func, and_
import asyncio
import os
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

from app.core.config import settings
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.carga import CargaMasiva, EstadoCarga
from app.models.auditoria import AuditoriaLog
from app.services.auditoria import registrar_auditoria


# Engine y session factory
_engine = None
_session_factory = None


def get_task_db() -> AsyncSession:
    global _engine, _session_factory
    if _engine is None:
        _engine = create_async_engine(
            settings.DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://"),
            echo=False,
            future=True,
            connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
        )
        _session_factory = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory()


# ==================== TAREAS DE MANTENIMIENTO ====================

@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.cerrar_periodos_vencidos",
    queue="mantenimiento",
)
def cerrar_periodos_vencidos(self, dias_antes_cierre: int = 2) -> dict:
    """
    Cerrar automáticamente períodos cuya fecha_fin ya pasó.
    Tarea programada diaria (cron 00:30).
    """
    async def _cerrar():
        async with get_task_db() as db:
            from app.services.periodos_service import PeriodoService
            service = PeriodoService(db)
            
            cerrados = await service.cerrar_periodos_vencidos(dias_antes_cierre)
            
            return {
                "cerrados": len(cerrados),
                "periodos": [{"id": p.id, "nombre": p.nombre} for p in cerrados],
                "fecha_ejecucion": datetime.utcnow().isoformat(),
            }

    try:
        return asyncio.run(_cerrar())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=300)


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.generar_periodos_anio_siguiente",
    queue="mantenimiento",
)
def generar_periodos_anio_siguiente(self) -> dict:
    """
    Generar períodos del año siguiente (ejecutar 15 dic).
    """
    async def _generar():
        async with get_task_db() as db:
            from app.services.periodos_service import PeriodoService
            service = PeriodoService(db)
            
            anio_siguiente = date.today().year + 1
            periodos = await service.generar_periodos_anio(anio_siguiente)
            
            return {
                "anio": anio_siguiente,
                "periodos_creados": len(periodos),
                "periodos": [p.nombre for p in periodos],
            }

    try:
        return asyncio.run(_generar())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=3600)


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.limpiar_archivos_temporales",
    queue="mantenimiento",
)
def limpiar_archivos_temporales(self, dias_antiguedad: int = 7) -> dict:
    """
    Limpiar archivos temporales y PDFs antiguos.
    Tarea programada diaria (cron 03:00).
    """
    async def _limpiar():
        directorios_limpiar = [
            Path("/tmp/recibos_pdf"),
            Path(settings.UPLOAD_DIR) if hasattr(settings, 'UPLOAD_DIR') else Path("/tmp/uploads"),
            Path("/tmp/celery"),
        ]

        archivos_eliminados = 0
        espacio_liberado = 0
        errores = []

        fecha_limite = datetime.now() - timedelta(days=dias_antiguedad)

        for directorio in directorios_limpiar:
            if not directorio.exists():
                continue

            try:
                for archivo in directorio.rglob("*"):
                    if archivo.is_file():
                        try:
                            stat = archivo.stat()
                            mtime = datetime.fromtimestamp(stat.st_mtime)
                            if mtime < fecha_limite:
                                tamaño = stat.st_size
                                archivo.unlink()
                                archivos_eliminados += 1
                                espacio_liberado += tamaño
                        except Exception as e:
                            errores.append(f"{archivo}: {e}")
            except Exception as e:
                errores.append(f"Directorio {directorio}: {e}")

        # Limpiar directorios vacíos
        for directorio in directorios_limpiar:
            try:
                for subdir in sorted(directorio.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                    if subdir.is_dir() and not any(subdir.iterdir()):
                        subdir.rmdir()
            except Exception:
                pass

        return {
            "archivos_eliminados": archivos_eliminados,
            "espacio_liberado_mb": round(espacio_liberado / (1024 * 1024), 2),
            "errores": errores,
            "fecha_ejecucion": datetime.utcnow().isoformat(),
        }

    return asyncio.run(_limpiar())


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.limpiar_cargas_antiguas",
    queue="mantenimiento",
)
def limpiar_cargas_antiguas(self, dias_antiguedad: int = 90) -> dict:
    """
    Eliminar registros de cargas masivas antiguas (fallidas/pendientes).
    Mantener solo COMPLETADO por más tiempo.
    """
    async def _limpiar():
        async with get_task_db() as db:
            fecha_limite = datetime.utcnow() - timedelta(days=dias_antiguedad)

            # Eliminar cargas FALLIDO y PENDIENTE antiguas
            query = delete(CargaMasiva).where(
                and_(
                    CargaMasiva.creado_en < fecha_limite,
                    CargaMasiva.estado.in_([EstadoCarga.FALLIDO, EstadoCarga.PENDIENTE]),
                )
            )
            result = await db.execute(query)
            await db.commit()

            eliminadas = result.rowcount

            return {
                "cargas_eliminadas": eliminadas,
                "fecha_limite": fecha_limite.isoformat(),
            }

    return asyncio.run(_limpiar())


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.limpiar_auditoria_antigua",
    queue="mantenimiento",
)
def limpiar_auditoria_antigua(self, dias_retencion: int = 365) -> dict:
    """
    Limpiar logs de auditoría antiguos (ley de archivo).
    """
    async def _limpiar():
        async with get_task_db() as db:
            fecha_limite = datetime.utcnow() - timedelta(days=dias_retencion)

            query = delete(AuditoriaLog).where(AuditoriaLog.creado_en < fecha_limite)
            result = await db.execute(query)
            await db.commit()

            eliminados = result.rowcount

            return {
                "logs_eliminados": eliminados,
                "fecha_limite": fecha_limite.isoformat(),
            }

    return asyncio.run(_limpiar())


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.actualizar_primas_antiguedad",
    queue="mantenimiento",
)
def actualizar_primas_antiguedad(self) -> dict:
    """
    Actualizar primas de antigüedad de todos los empleados activos.
    Ejecutar mensualmente (ej. día 1 de cada mes).
    """
    async def _actualizar():
        async with get_task_db() as db:
            from app.services.empleados_service import EmpleadoService
            from app.models.empleado import Empleado
            
            service = EmpleadoService(db)
            
            query = select(Empleado).where(Empleado.activo == True)
            result = await db.execute(query)
            empleados = result.scalars().all()

            actualizados = 0
            for emp in empleados:
                try:
                    await service.actualizar_primas_automaticas(emp.id)
                    actualizados += 1
                except Exception as e:
                    print(f"Error actualizando primas empleado {emp.id}: {e}")

            await db.commit()

            return {
                "empleados_procesados": len(empleados),
                "actualizados": actualizados,
                "fecha_ejecucion": datetime.utcnow().isoformat(),
            }

    return asyncio.run(_actualizar())


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.verificar_integridad_recibos",
    queue="mantenimiento",
)
def verificar_integridad_recibos(self, periodo_id: int | None = None) -> dict:
    """
    Verificar integridad (hash SHA256) de recibos periódicamente.
    """
    async def _verificar():
        async with get_task_db() as db:
            from app.services.recibos_service import ReciboService
            
            service = ReciboService(db)
            
            query = select(Recibo.id)
            if periodo_id:
                query = query.where(Recibo.periodo_id == periodo_id)
            
            result = await db.execute(query)
            recibo_ids = [r[0] for r in result.all()]

            validos = 0
            invalidos = []

            for rid in recibo_ids:
                ok, msg = await service.validar_integridad(rid)
                if ok:
                    validos += 1
                else:
                    invalidos.append({"recibo_id": rid, "error": msg})

            # Log en auditoría
            await registrar_auditoria(
                db,
                accion="VERIFICAR_INTEGRIDAD",
                entidad="recibos",
                detalle={
                    "periodo_id": periodo_id,
                    "total": len(recibo_ids),
                    "validos": validos,
                    "invalidos": len(invalidos),
                }
            )
            await db.commit()

            return {
                "total_verificados": len(recibo_ids),
                "validos": validos,
                "invalidos": len(invalidos),
                "detalle_invalidos": invalidos[:10],  # Primeros 10
            }

    return asyncio.run(_verificar())


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.reindexar_busqueda",
    queue="mantenimiento",
)
def reindexar_busqueda(self) -> dict:
    """
    Reindexar datos para búsquedas (si se usa Elasticsearch, Meilisearch, etc.).
    Placeholder para futura implementación.
    """
    return {
        "mensaje": "Reindexación no implementada - requiere motor de búsqueda externo",
        "fecha": datetime.utcnow().isoformat(),
    }


@shared_task(
    bind=True,
    name="app.tasks.mantenimiento_tasks.backup_base_datos",
    queue="mantenimiento",
)
def backup_base_datos(self) -> dict:
    """
    Backup de base de datos (SQLite: copiar archivo; PostgreSQL: pg_dump).
    """
    async def _backup():
        db_url = settings.DATABASE_URL
        
        if "sqlite" in db_url:
            # Para SQLite, copiar archivo
            import shutil
            db_path = db_url.replace("sqlite:///", "").replace("sqlite+aiosqlite:///", "")
            src = Path(db_path)
            
            if src.exists():
                backup_dir = Path("/backups/sqlite")
                backup_dir.mkdir(parents=True, exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                dst = backup_dir / f"recibos_clebc_{timestamp}.db"
                
                shutil.copy2(src, dst)
                
                # Mantener solo últimos 7 backups
                backups = sorted(backup_dir.glob("recibos_clebc_*.db"))
                for old in backups[:-7]:
                    old.unlink()
                
                return {
                    "tipo": "sqlite",
                    "archivo_backup": str(dst),
                    "tamano_mb": round(dst.stat().st_size / (1024 * 1024), 2),
                }
            else:
                return {"error": "Archivo BD no encontrado"}
        else:
            # PostgreSQL - requeriría pg_dump
            return {
                "tipo": "postgresql",
                "mensaje": "Backup PostgreSQL requiere pg_dump configurado",
            }

    return asyncio.run(_backup())