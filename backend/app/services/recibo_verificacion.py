"""
Módulo unificado para generación de código de verificación y QR code de recibos.
Usado por tanto HTML view como PDF generator para garantizar consistencia.
"""
from datetime import date
from typing import Dict, Any
import hashlib
import hmac
import json
import qrcode
import base64
import html
from io import BytesIO
from decimal import Decimal

from app.core.config import settings
from app.models.recibo import Recibo
from app.models.empleado import Empleado
from app.models.periodo import Periodo


def h(text: str) -> str:
    """Escape HTML para prevenir XSS."""
    return html.escape(str(text), quote=True)


def generar_verification_code(recibo: Recibo) -> str:
    """
    Generar código de verificación HMAC-SHA256 con SECRET_KEY.
    Unificado para HTML y PDF.
    """
    secret_key = settings.SECRET_KEY.get_secret_value() if hasattr(settings.SECRET_KEY, 'get_secret_value') else str(settings.SECRET_KEY)
    verification_data = f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
    return hmac.new(
        secret_key.encode(),
        verification_data.encode(),
        hashlib.sha256
    ).hexdigest()[:16].upper()


def generar_qr_base64(recibo: Recibo, empleado: Empleado, periodo: Periodo, verification_code: str) -> str:
    """
    Generar QR code en base64 con los datos requeridos.
    Unificado para HTML y PDF.
    """
    qr_data = {
        "empleado": h(f"{empleado.nombres} {empleado.apellidos}"),
        "recibo_numero": recibo.id,
        "quincena": h(periodo.nombre if periodo else "N/A"),
        "fecha_emision": recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A',
        "verification_code": verification_code,
        "hash": recibo.hash_contenido if recibo.hash_contenido else 'N/A'
    }
    qr_json = json.dumps(qr_data, separators=(',', ':'), ensure_ascii=False)
    qr = qrcode.QRCode(version=None, box_size=6, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(qr_json)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    return base64.b64encode(qr_buffer.getvalue()).decode()


def generar_datos_verificacion(recibo: Recibo, empleado: Empleado, periodo: Periodo) -> dict:
    """
    Generar datos unificados de verificación (código + QR) para HTML y PDF.
    Único punto de generación para ambos formatos.
    """
    verification_code = generar_verification_code(recibo)
    qr_base64 = generar_qr_base64(recibo, empleado, periodo, verification_code)
    return {
        "verification_code": verification_code,
        "qr_base64": qr_base64,
        "verification_data": f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
    }


def generar_qr_image_bytes(qr_base64: str) -> bytes:
    """Convertir QR base64 a bytes para ReportLab."""
    import base64
    from io import BytesIO
    return base64.b64decode(qr_base64)