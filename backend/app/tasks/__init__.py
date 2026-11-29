"""
Tasks package - Celery task definitions.
"""
from app.tasks.recibos_tasks import *
from app.tasks.cargas_tasks import *
from app.tasks.notificaciones_tasks import *
from app.tasks.mantenimiento_tasks import *

__all__ = [
    "generar_recibos_masivo_task",
    "regenerar_recibo_task",
    "generar_pdf_recibo_task",
    "procesar_carga_masiva_task",
    "enviar_notificacion_email_task",
    "enviar_notificacion_push_task",
    "cerrar_periodos_vencidos",
    "notificar_cierres_proximos",
    "limpiar_archivos_temporales",
    "generar_periodos_anio_siguiente",
]