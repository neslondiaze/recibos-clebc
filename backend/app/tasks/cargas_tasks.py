"""
Tareas Celery para procesamiento de cargas masivas.
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select
import asyncio
import os

from app.core.config import settings
from app.models.carga import CargaMasiva, EstadoCarga
from app.services.cargas_service import CargaService
from app.services.auditoria import registrar_auditoria


# Engine y session factory para tasks
_engine = None
_session_factory = None


def get_task_db() -> AsyncSession:
    """Obtener sesión de BD para tasks."""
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


@shared_task(
    bind=True,
    name="app.tasks.cargas_tasks.procesar_carga_masiva_task",
    queue="cargas",
    max_retries=2,
    default_retry_delay=60,
    time_limit=1800,  # 30 min max
)
def procesar_carga_masiva_task(
    self,
    carga_id: int,
    usuario_id: int | None = None,
) -> dict:
    """
    Procesar una carga masiva completa en background.
    
    Args:
        carga_id: ID de la carga masiva a procesar
        usuario_id: ID del usuario que inició la carga
    
    Returns:
        Dict con resultado del procesamiento
    """
    async def _procesar():
        async with get_task_db() as db:
            # Verificar que la carga existe y está pendiente
            query = select(CargaMasiva).where(CargaMasiva.id == carga_id)
            result = await db.execute(query)
            carga = result.scalar_one_or_none()
            
            if not carga:
                return {"error": "Carga no encontrada", "carga_id": carga_id}
            
            if carga.estado != EstadoCarga.PENDIENTE:
                return {"error": f"Carga ya procesada: {carga.estado.value}", "carga_id": carga_id}
            
            # Procesar
            service = CargaService(db)
            resultado = await service.procesar_carga(carga_id, usuario_id)
            
            return resultado

    try:
        return asyncio.run(_procesar())
    except Exception as exc:
        # Marcar carga como fallida antes de reintentar
        async def _marcar_fallida():
            async with get_task_db() as db:
                query = select(CargaMasiva).where(CargaMasiva.id == carga_id)
                result = await db.execute(query)
                carga = result.scalar_one_or_none()
                if carga:
                    carga.estado = EstadoCarga.FALLIDO
                    carga.detalles_errores = f"Error en task: {str(exc)}"
                    await db.commit()
        
        asyncio.run(_marcar_fallida())
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.cargas_tasks.validar_carga_previa_task",
    queue="cargas",
    max_retries=1,
)
def validar_carga_previa_task(
    self,
    archivo_bytes: bytes,
    tipo_archivo: str,
) -> dict:
    """
    Validar estructura de archivo antes de crear carga formal.
    Útil para preview en frontend.
    """
    async def _validar():
        # Usar service sin BD para validación sintáctica
        from app.services.cargas_service import CargaService
        from app.core.database import AsyncSessionLocal
        
        async with AsyncSessionLocal() as db:
            service = CargaService(db)
            df, mapeo = await service.parsear_archivo(archivo_bytes, tipo_archivo)
            
            # Validar primeras 10 filas como muestra
            tipo_carga = service._detectar_tipo_carga(df.columns.tolist())
            errores_muestra = []
            filas_validas = 0
            
            for idx, row in df.head(10).iterrows():
                fila_num = idx + 2
                fila_dict = row.to_dict()
                
                try:
                    if tipo_carga == "empleados":
                        valido, errores, _ = await service._validar_fila_empleado(fila_dict, mapeo, fila_num)
                    else:
                        valido, errores, _ = await service._validar_fila_recibo(fila_dict, mapeo, fila_num)
                    
                    if valido:
                        filas_validas += 1
                    else:
                        errores_muestra.append({"fila": fila_num, "errores": errores})
                except Exception as e:
                    errores_muestra.append({"fila": fila_num, "errores": [str(e)]})
            
            return {
                "tipo_detectado": tipo_carga,
                "columnas_archivo": df.columns.tolist(),
                "mapeo_columnas": mapeo,
                "total_filas": len(df),
                "filas_validas_muestra": filas_validas,
                "filas_con_error_muestra": len(errores_muestra),
                "errores_muestra": errores_muestra,
            }

    try:
        return asyncio.run(_validar())
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name="app.tasks.cargas_tasks.generar_reporte_errores_task",
    queue="cargas",
)
def generar_reporte_errores_task(self, carga_id: int) -> dict:
    """
    Generar reporte detallado de errores con sugerencias.
    """
    async def _reporte():
        async with get_task_db() as db:
            service = CargaService(db)
            sugerencias = await service.generar_reporte_sugerencias(carga_id)
            errores = await service.obtener_reporte_errores(carga_id)
            
            return {
                "carga_id": carga_id,
                "total_errores": len(errores),
                "errores": [e.model_dump() for e in errores],
                "sugerencias": sugerencias,
            }

    return asyncio.run(_reporte())


@shared_task(
    bind=True,
    name="app.tasks.cargas_tasks.reprocesar_carga_fallida_task",
    queue="cargas",
    max_retries=1,
)
def reprocesar_carga_fallida_task(
    self,
    carga_id: int,
    usuario_id: int | None = None,
) -> dict:
    """
    Reprocesar una carga que falló previamente.
    """
    async def _reprocesar():
        async with get_task_db() as db:
            query = select(CargaMasiva).where(CargaMasiva.id == carga_id)
            result = await db.execute(query)
            carga = result.scalar_one_or_none()
            
            if not carga:
                return {"error": "Carga no encontrada"}
            
            # Resetear estado a pendiente
            carga.estado = EstadoCarga.PENDIENTE
            carga.registros_procesados = 0
            carga.registros_exitosos = 0
            carga.registros_con_error = 0
            carga.detalles_errores = None
            carga.finalizado_en = None
            
            await db.commit()
            
            # Lanzar procesamiento
            from app.tasks.cargas_tasks import procesar_carga_masiva_task
            procesar_carga_masiva_task.delay(carga_id, usuario_id)
            
            return {"message": "Reprocesamiento iniciado", "carga_id": carga_id}

    return asyncio.run(_reprocesar())