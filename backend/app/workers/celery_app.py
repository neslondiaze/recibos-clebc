"""
Celery App Configuration - Background job processing with Redis.
"""
import os
from celery import Celery
from celery.schedules import crontab
from kombu import Queue

# Configuración de Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Crear app Celery
celery_app = Celery(
    "recibos_clebc",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "app.tasks.recibos_tasks",
        "app.tasks.cargas_tasks",
        "app.tasks.notificaciones_tasks",
        "app.tasks.mantenimiento_tasks",
    ],
)

# Configuración
celery_app.conf.update(
    # Serialización
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_expires=3600,

    # Zona horaria
    timezone="America/Caracas",
    enable_utc=True,

    # Colas
    task_queues=(
        Queue("default", routing_key="default"),
        Queue("recibos", routing_key="recibos.#"),
        Queue("cargas", routing_key="cargas.#"),
        Queue("notificaciones", routing_key="notificaciones.#"),
        Queue("mantenimiento", routing_key="mantenimiento.#"),
    ),
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",

    # Workers
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=100,
    worker_disable_rate_limits=False,

    # Resultados
    result_compression="gzip",
    result_extended=True,

    # Reintentos
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_autoretry_for=(Exception,),
    task_retry_backoff=True,
    task_retry_backoff_max=600,
    task_retry_jitter=True,

    # Beat schedule (tareas programadas)
    beat_schedule={
        # Cerrar períodos vencidos cada día a las 00:30
        "cerrar-periodos-vencidos": {
            "task": "app.tasks.mantenimiento_tasks.cerrar_periodos_vencidos",
            "schedule": crontab(hour=0, minute=30),
            "options": {"queue": "mantenimiento"},
        },
        # Notificar cierres próximos cada día a las 08:00
        "notificar-cierres-proximos": {
            "task": "app.tasks.notificaciones_tasks.notificar_cierres_proximos",
            "schedule": crontab(hour=8, minute=0),
            "options": {"queue": "notificaciones"},
        },
        # Limpiar archivos temporales cada día a las 03:00
        "limpiar-temporales": {
            "task": "app.tasks.mantenimiento_tasks.limpiar_archivos_temporales",
            "schedule": crontab(hour=3, minute=0),
            "options": {"queue": "mantenimiento"},
        },
        # Generar períodos del año siguiente el 15 de diciembre
        "generar-periodos-anio-siguiente": {
            "task": "app.tasks.mantenimiento_tasks.generar_periodos_anio_siguiente",
            "schedule": crontab(hour=10, minute=0, day_of_month=15, month_of_year=12),
            "options": {"queue": "mantenimiento"},
        },
    },
)

# Auto-descubrir tareas
celery_app.autodiscover_tasks(["app.tasks"])


@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Tarea de depuración."""
    print(f"Request: {self.request!r}")


if __name__ == "__main__":
    celery_app.start()