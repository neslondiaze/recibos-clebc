"""
Endpoints de Gestión de Recibos de Pago.
"""
from typing import Optional, List
import io
import base64
import json
import hashlib
import hmac
import os
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Response
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from datetime import date

from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.core.rate_limit import limiter
from app.core.config import settings
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.recibo import Recibo, EstadoRecibo
from app.models.periodo import Periodo
from app.models.concepto import Concepto
from app.schemas.recibo import (
    ReciboResponse,
    ReciboFiltros,
    ReciboDetalleResponse,
    ReciboPortalResponse,
)
from app.services.auditoria import registrar_auditoria
from app.services.recibos_service import ReciboService


router = APIRouter()


@router.get("", response_model=List[ReciboResponse])
@limiter.limit("60/minute")
async def list_recibos(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    empleado_id: Optional[int] = Query(None),
    periodo_id: Optional[int] = Query(None),
    estado: Optional[EstadoRecibo] = Query(None),
    fecha_desde: Optional[date] = Query(None),
    fecha_hasta: Optional[date] = Query(None),
    search: Optional[str] = Query(None, description="Buscar por cédula, nombres o apellidos"),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Listar recibos con paginación y filtros.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    query = select(Recibo).options(
        selectinload(Recibo.empleado),
        selectinload(Recibo.periodo),
        selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
    )

    # Filtros
    if empleado_id:
        query = query.where(Recibo.empleado_id == empleado_id)
    if periodo_id:
        query = query.where(Recibo.periodo_id == periodo_id)
    if estado:
        query = query.where(Recibo.estado == estado)
    if fecha_desde:
        query = query.where(Recibo.fecha_emision >= fecha_desde)
    if fecha_hasta:
        query = query.where(Recibo.fecha_emision <= fecha_hasta)
    if search:
        # Búsqueda por cédula, nombres o apellidos del empleado
        search_term = f"%{search}%"
        query = query.join(Empleado).where(
            or_(
                Empleado.cedula.ilike(search_term),
                Empleado.nombres.ilike(search_term),
                Empleado.apellidos.ilike(search_term),
            )
        )

    # Orden y paginación
    query = query.order_by(Recibo.fecha_emision.desc(), Recibo.id.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    recibos = result.scalars().all()

    # Construir respuesta con datos relacionados
    response = []
    for recibo in recibos:
        response.append(ReciboResponse(
            id=recibo.id,
            empleado_id=recibo.empleado_id,
            empleado_nombre=recibo.empleado.nombre_completo if recibo.empleado else "N/A",
            empleado_cedula=recibo.empleado.cedula if recibo.empleado else "N/A",
            periodo_id=recibo.periodo_id,
            periodo_nombre=recibo.periodo.nombre if recibo.periodo else "N/A",
            fecha_emision=recibo.fecha_emision,
            total_asignaciones=recibo.total_asignaciones,
            total_deducciones=recibo.total_deducciones,
            neto_a_cobrar=recibo.neto_a_cobrar,
            ajuste_centavos=recibo.ajuste_centavos,
            estado=recibo.estado,
            archivo_pdf_path=recibo.archivo_pdf_path,
            hash_contenido=recibo.hash_contenido,
            generado_por=recibo.generado_por,
            creado_en=recibo.creado_en,
            actualizado_en=recibo.actualizado_en,
            detalles=[
                ReciboDetalleResponse(
                    id=d.id,
                    concepto_id=d.concepto_id,
                    concepto_codigo=d.concepto.codigo if d.concepto else "",
                    concepto_nombre=d.concepto.nombre if d.concepto else "",
                    concepto_tipo=d.concepto.tipo.value if d.concepto else "",
                    valor=d.valor,
                    orden=d.orden
                )
                for d in recibo.detalles
            ]
        ))

    return response


@router.get("/{recibo_id}", response_model=ReciboResponse)
@limiter.limit("60/minute")
async def get_recibo(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de un recibo.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(
        select(Recibo).options(
            selectinload(Recibo.empleado),
            selectinload(Recibo.periodo),
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(Recibo.id == recibo_id)
    )
    recibo = result.scalar_one_or_none()

    if not recibo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    return ReciboResponse(
        id=recibo.id,
        empleado_id=recibo.empleado_id,
        empleado_nombre=recibo.empleado.nombre_completo if recibo.empleado else "N/A",
        empleado_cedula=recibo.empleado.cedula if recibo.empleado else "N/A",
        periodo_id=recibo.periodo_id,
        periodo_nombre=recibo.periodo.nombre if recibo.periodo else "N/A",
        fecha_emision=recibo.fecha_emision,
        total_asignaciones=recibo.total_asignaciones,
        total_deducciones=recibo.total_deducciones,
        neto_a_cobrar=recibo.neto_a_cobrar,
        ajuste_centavos=recibo.ajuste_centavos,
        estado=recibo.estado,
        archivo_pdf_path=recibo.archivo_pdf_path,
        hash_contenido=recibo.hash_contenido,
        generado_por=recibo.generado_por,
        creado_en=recibo.creado_en,
        actualizado_en=recibo.actualizado_en,
        detalles=[
            ReciboDetalleResponse(
                id=d.id,
                concepto_id=d.concepto_id,
                concepto_codigo=d.concepto.codigo if d.concepto else "",
                concepto_nombre=d.concepto.nombre if d.concepto else "",
                concepto_tipo=d.concepto.tipo.value if d.concepto else "",
                valor=d.valor,
                orden=d.orden
            )
            for d in recibo.detalles
        ]
    )


@router.get("/{recibo_id}/html", response_class=HTMLResponse)
@limiter.limit("60/minute")
async def ver_recibo_html(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Ver recibo en formato HTML para impresión.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(
        select(Recibo).options(
            selectinload(Recibo.empleado),
            selectinload(Recibo.periodo),
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(Recibo.id == recibo_id)
    )
    recibo = result.scalar_one_or_none()

    if not recibo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    # Generar HTML del recibo
    html_content = generar_html_recibo(recibo)
    
    return HTMLResponse(content=html_content)


@router.get("/{recibo_id}/pdf")
@limiter.limit("30/minute")
async def descargar_recibo_pdf(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Descargar recibo en formato PDF.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    service = ReciboService(db)
    
    # Verificar que el recibo existe y el usuario tiene acceso
    recibo = await service.obtener_por_id(recibo_id)
    if not recibo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )
    
    pdf_bytes = await service.obtener_pdf_bytes(recibo_id)
    
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=recibo_{recibo.empleado.cedula}_{recibo.id}.pdf"}
    )

@router.get("/verificar/{verification_code}")
@limiter.limit("30/minute")
async def verificar_recibo(
    request: Request,
    verification_code: str,
    db: AsyncSession = Depends(get_db)
):
    """Verificar autenticidad de un recibo mediante código de verificación.
    
    Rate limit: 30 requests/minute per IP
    Acceso público (sin autenticación requerida)
    """
    # Buscar por código de verificación calculado (optimizado con selectinload para evitar N+1)
    result = await db.execute(
        select(Recibo).options(
            selectinload(Recibo.empleado),
            selectinload(Recibo.periodo),
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        )
    )
    recibos = result.scalars().all()
    
    # Obtener SECRET_KEY para HMAC (igual que en generar_html_recibo)
    secret_key = settings.SECRET_KEY.get_secret_value() if hasattr(settings.SECRET_KEY, 'get_secret_value') else str(settings.SECRET_KEY)
    
    recibo_encontrado = None
    for r in recibos:
        verification_data = f"{r.id}-{r.empleado_id}-{r.periodo_id}-{r.neto_a_cobrar}-{r.creado_en}"
        calculated_code = hmac.new(secret_key.encode(), verification_data.encode(), hashlib.sha256).hexdigest()[:16].upper()
        if calculated_code == verification_code.upper():
            recibo_encontrado = r
            break
    
    if not recibo_encontrado:
        return {
            "valido": False,
            "hash_valido": False,
            "verification_code": verification_code,
            "recibo": None,
            "mensaje": "Recibo no encontrado o código de verificación inválido"
        }
    
    # Verificar integridad del hash
    hash_data = {
        'id': recibo_encontrado.id,
        'empleado_id': recibo_encontrado.empleado_id,
        'periodo_id': recibo_encontrado.periodo_id,
        'fecha_emision': recibo_encontrado.fecha_emision.isoformat() if recibo_encontrado.fecha_emision else None,
        'total_asignaciones': str(recibo_encontrado.total_asignaciones),
        'total_deducciones': str(recibo_encontrado.total_deducciones),
        'neto_a_cobrar': str(recibo_encontrado.neto_a_cobrar),
        'ajuste_centavos': str(recibo_encontrado.ajuste_centavos),
        'estado': recibo_encontrado.estado.value,
        'detalles': [
            {
                'concepto_id': d.concepto_id,
                'concepto_nombre': d.concepto.nombre if d.concepto else "N/A",
                'concepto_codigo': d.concepto.codigo if d.concepto else "",
                'concepto_tipo': d.concepto.tipo.value if d.concepto else "ASIGNACION",
                'valor': float(d.valor),
                'orden': d.orden
            }
            for d in recibo_encontrado.detalles
        ]
    }
    
    hash_calculado = ReciboService(db)._calcular_hash_contenido(hash_data)
    hash_valido = hash_calculado == recibo_encontrado.hash_contenido
    
    return {
        "valido": True,
        "hash_valido": hash_valido,
        "verification_code": verification_code,
        "recibo": {
            "id": recibo_encontrado.id,
            "empleado": {
                "id": recibo_encontrado.empleado.id,
                "nombre": recibo_encontrado.empleado.nombre_completo,
                "cedula": recibo_encontrado.empleado.cedula
            },
            "periodo": {
                "id": recibo_encontrado.periodo.id,
                "nombre": recibo_encontrado.periodo.nombre
            },
            "fecha_emision": recibo_encontrado.fecha_emision.isoformat() if recibo_encontrado.fecha_emision else None,
            "total_asignaciones": float(recibo_encontrado.total_asignaciones),
            "total_deducciones": float(recibo_encontrado.total_deducciones),
            "neto_a_cobrar": float(recibo_encontrado.neto_a_cobrar),
            "estado": recibo_encontrado.estado.value,
            "hash_contenido": recibo_encontrado.hash_contenido,
            "hash_valido": hash_valido,
            "verification_code": verification_code
        }
    }


def generar_html_recibo(recibo: Recibo) -> str:
    """Generar HTML para visualización del recibo con logo, verificación y QR."""
    import qrcode
    import base64
    import json
    import hashlib
    import hmac
    import html
    from io import BytesIO
    from decimal import Decimal
    import os
    import secrets
    from app.core.config import settings
    
    empleado = recibo.empleado
    periodo = recibo.periodo
    detalles = recibo.detalles
    
    # Separar asignaciones y deducciones
    asignaciones = [d for d in detalles if d.concepto and d.concepto.tipo.value == "ASIGNACION"]
    deducciones = [d for d in detalles if d.concepto and d.concepto.tipo.value == "DEDUCCION"]
    
    total_asignaciones = sum(d.valor for d in asignaciones)
    total_deducciones = sum(d.valor for d in deducciones)
    neto = total_asignaciones - total_deducciones
    
    # Helper para escapar HTML
    def h(text: str) -> str:
        return html.escape(str(text), quote=True)
    
    # Obtener logo en base64
    logo_b64 = _get_logo_base64()
    
    # Generar código de verificación/autenticación con HMAC-SHA256
    secret_key = settings.SECRET_KEY.get_secret_value() if hasattr(settings.SECRET_KEY, 'get_secret_value') else str(settings.SECRET_KEY)
    verification_data = f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
    verification_code = hmac.new(
        secret_key.encode(), 
        verification_data.encode(), 
        hashlib.sha256
    ).hexdigest()[:16].upper()
    
    # Datos QR: solo campos requeridos
    qr_data = {
        "empleado": h(empleado.nombre_completo if empleado else "N/A"),
        "recibo_numero": recibo.id,
        "quincena": h(periodo.nombre if periodo else "N/A"),
        "fecha_emision": recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A',
        "verification_code": verification_code,
        "hash": recibo.hash_contenido if recibo.hash_contenido else 'N/A'
    }
    
    # Generar QR code
    qr_json = json.dumps(qr_data, separators=(',', ':'), ensure_ascii=False)
    qr = qrcode.QRCode(version=None, box_size=6, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(qr_json)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    
    # Convertir QR a base64
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_base64 = base64.b64encode(qr_buffer.getvalue()).decode()
    
    # CSP nonce para scripts inline (si los hay)
    import secrets
    csp_nonce = secrets.token_urlsafe(16)
    
    # Escapar todos los valores para HTML
    institucion_escaped = h("CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES")
    verification_code_escaped = h(verification_code)
    periodo_nombre_escaped = h(periodo.nombre if periodo else "N/A")
    empleado_nombre = h(empleado.nombre_completo if empleado else "N/A")
    empleado_cedula = h(empleado.cedula if empleado else "N/A")
    cargo_escaped = h(empleado.cargo if empleado and empleado.cargo else "N/A")
    tipo_nomina_escaped = h(empleado.tipo_nomina if empleado else "N/A")
    fecha_ingreso_escaped = h(empleado.fecha_ingreso.strftime('%d/%m/%Y') if empleado and empleado.fecha_ingreso else "N/A")
    fecha_emision = h(recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A')
    hash_completo_escaped = h(recibo.hash_contenido if recibo.hash_contenido else 'N/A')
    
    # HTML con CSP, sin onerror inline, valores escapados
    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'self' data:; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self' 'nonce-{csp_nonce}';">
    <meta charset="UTF-8">
    <title>Recibo de Pago - {recibo.id}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; font-size: 12px; }}
        .page {{ max-width: 800px; margin: 0 auto; border: 1px solid #ddd; padding: 20px; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; border-bottom: 2px solid #333; padding-bottom: 15px; }}
        .header-left {{ display: flex; align-items: center; gap: 15px; }}
        .logo {{ max-width: 80px; max-height: 80px; }}
        .institution {{ text-align: left; }}
        .institution h2 {{ margin: 0; font-size: 16px; font-weight: bold; color: #1a3c6e; }}
        .institution p {{ margin: 2px 0; font-size: 11px; color: #555; }}
        .verification {{ text-align: right; }}
        .verification-code {{ font-family: monospace; font-size: 11px; background: #f5f5f5; padding: 5px 10px; border-radius: 4px; border: 1px solid #ddd; }}
        .verification-label {{ font-size: 10px; color: #666; margin-bottom: 3px; display: block; }}
        .title {{ text-align: center; margin: 20px 0; }}
        .title h1 {{ margin: 0; font-size: 22px; font-weight: bold; color: #1a3c6e; }}
        .title p {{ margin: 5px 0 0; font-size: 14px; color: #666; }}
        .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 20px 0; }}
        .info-item {{ padding: 5px 0; }}
        .label {{ font-weight: bold; color: #666; font-size: 11px; }}
        .value {{ font-weight: bold; font-size: 12px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 6px; text-align: left; font-size: 11px; }}
        th {{ background-color: #1a3c6e; color: white; font-weight: bold; padding: 8px; }}
        .asignacion {{ background-color: #f0fff0; }}
        .deduccion {{ background-color: #fff0f0; }}
        .total-row {{ display: flex; justify-content: space-between; padding: 8px; font-weight: bold; font-size: 12px; }}
        .neto {{ background-color: #1a3c6e; color: white; padding: 12px; font-size: 14px; text-align: right; }}
        .qr-section {{ text-align: center; margin-top: 30px; padding-top: 20px; border-top: 2px solid #333; }}
        .qr-code {{ margin: 0 auto 10px; }}
        .qr-label {{ font-size: 10px; color: #666; margin-top: 5px; }}
        .footer {{ margin-top: 30px; padding-top: 15px; border-top: 2px solid #333; text-align: center; font-size: 9px; color: #666; }}
        @media print {{
            @page {{ margin: 0; }}
            body {{ margin: 0; }}
            .no-print {{ display: none; }}
        }}
    </style>
</head>
<body>
    <div class="page">
        <!-- HEADER CON LOGO, INSTITUCIÓN Y CÓDIGO DE VERIFICACIÓN -->
        <div class="header">
            <div class="header-left">
                <img src="data:image/png;base64,{logo_b64}" class="logo" alt="Logo" />
                <div class="institution">
                    <h2>{institucion_escaped}</h2>
                    <p>Sistema de Gestión de Nómina</p>
                    <p>Recibo de Pago de Nómina</p>
                </div>
            </div>
            <div class="verification">
                <span class="verification-label">CÓDIGO DE VERIFICACIÓN Y AUTENTICACIÓN</span>
                <div class="verification-code">{verification_code_escaped}</div>
            </div>
        </div>
        
        <!-- TÍTULO DEL RECIBO -->
        <div class="title">
            <h1>RECIBO DE PAGO DE NÓMINA</h1>
            <p>N° {recibo.id} - {periodo_nombre_escaped}</p>
        </div>
        
        <!-- DATOS DEL EMPLEADO -->
        <div class="info-grid">
            <div class="info-item">
                <span class="label">Empleado:</span>
                <span class="value">{empleado_nombre}</span>
            </div>
            <div class="info-item">
                <span class="label">Cédula:</span>
                <span class="value">{empleado_cedula}</span>
            </div>
            <div class="info-item">
                <span class="label">Período:</span>
                <span class="value">{periodo_nombre_escaped}</span>
            </div>
            <div class="info-item">
                <span class="label">Fecha Emisión:</span>
                <span class="value">{fecha_emision}</span>
            </div>
            <div class="info-item">
                <span class="label">Cargo:</span>
                <span class="value">{cargo_escaped}</span>
            </div>
            <div class="info-item">
                <span class="label">Tipo Nómina:</span>
                <span class="value">{tipo_nomina_escaped}</span>
            </div>
            <div class="info-item">
                <span class="label">Fecha Ingreso:</span>
                <span class="value">{fecha_ingreso_escaped}</span>
            </div>
        </div>
            
            <!-- ASIGNACIONES -->
            <h3 style="color: #1a3c6e; border-bottom: 1px solid #1a3c6e; padding-bottom: 5px;">ASIGNACIONES</h3>
            <table>
                <thead>
                    <tr>
                        <th>Concepto</th>
                        <th style="text-align: right;">Valor</th>
                    </tr>
                </thead>
                <tbody>
    """
    
    # Agregar filas de asignaciones
    for d in asignaciones:
        concepto_nombre = h(d.concepto.nombre if d.concepto else 'N/A')
        html_content += f"""
            <tr class="asignacion">
                <td>{concepto_nombre}</td>
                <td style="text-align: right;">{d.valor:,.2f}</td>
            </tr>
        """
    
    html_content += f"""
                </tbody>
            </table>
            
            <div style="display: flex; justify-content: space-between; font-weight: bold; padding: 10px; background-color: #f0fff0; border: 1px solid #ddd; margin-bottom: 10px;">
                <span>TOTAL ASIGNACIONES</span>
                <span>{total_asignaciones:,.2f}</span>
            </div>
            
            <h3 style="color: #1a3c6e; border-bottom: 1px solid #1a3c6e; padding-bottom: 5px;">DEDUCCIONES</h3>
            <table>
                <thead>
                    <tr>
                        <th>Concepto</th>
                        <th style="text-align: right;">Valor</th>
                    </tr>
                </thead>
                <tbody>
        """
    
    # Agregar filas de deducciones
    for d in deducciones:
        concepto_nombre = h(d.concepto.nombre if d.concepto else 'N/A')
        html_content += f"""
            <tr class="deduccion">
                <td>{concepto_nombre}</td>
                <td style="text-align: right;">{d.valor:,.2f}</td>
            </tr>
        """
    
    html_content += f"""
                </tbody>
            </table>
            
            <div style="display: flex; justify-content: space-between; font-weight: bold; padding: 10px; background-color: #fff0f0; border: 1px solid #ddd; margin-bottom: 10px;">
                <span>TOTAL DEDUCCIONES</span>
                <span>{total_deducciones:,.2f}</span>
            </div>
            
            <div style="display: flex; justify-content: space-between; padding: 12px; background-color: #1a3c6e; color: white; font-size: 14px; font-weight: bold; border-radius: 4px;">
                <span>NETO A COBRAR</span>
                <span>{neto:,.2f}</span>
            </div>
            
            <!-- CÓDIGO QR CON DATOS REQUERIDOS -->
            <div class="qr-section">
                <div class="qr-code">
                    <img src="data:image/png;base64,{qr_base64}" alt="Código QR de verificación" style="width: 120px; height: 120px;" />
                </div>
                <p class="qr-label">Escanee para verificar la autenticidad del recibo</p>
            </div>
            
            <!-- FOOTER CON HASH Y VERIFICACIÓN -->
            <div class="footer">
                <p>Documento generado automáticamente - {recibo.creado_en.strftime('%d/%m/%Y %H:%M') if recibo.creado_en else ''}</p>
                <p>Hash de integridad (SHA-256): {hash_completo_escaped}</p>
                <p>Código de verificación: {verification_code_escaped}</p>
                <p>Este documento es válido sin firma física según normativa vigente. Verifique en: sistema.clebc.gob.ve/verificar/{verification_code_escaped}</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_content


def _get_logo_base64() -> str:
    """Obtener logo en base64 desde configuración o archivo por defecto."""
    import base64
    import os
    # Intentar leer logo desde configuración o archivo estático
    logo_path = "/app/assets/logo.png"
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    # Retornar SVG por defecto si no hay logo
    return base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80" viewBox="0 0 80 80"><circle cx="40" cy="40" r="35" fill="#1a3c6e"/><text x="40" y="48" text-anchor="middle" fill="white" font-size="24" font-weight="bold">CLEBC</text></svg>').decode()


@router.put("/{recibo_id}/estado", response_model=ReciboResponse)
@limiter.limit("20/minute")
async def update_recibo_estado(
    request: Request,
    recibo_id: int,
    estado: EstadoRecibo,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Actualizar estado de un recibo.
    
    Rate limit: 20 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(
        select(Recibo).options(
            selectinload(Recibo.empleado),
            selectinload(Recibo.periodo),
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(Recibo.id == recibo_id)
    )
    recibo = result.scalar_one_or_none()

    if not recibo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    estado_anterior = recibo.estado
    recibo.estado = estado
    await db.commit()
    await db.refresh(recibo)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_RECIBO_ESTADO",
        entidad="recibos",
        entidad_id=recibo.id,
        detalle={"estado_anterior": estado_anterior.value, "estado_nuevo": estado.value},
        request=request
    )

    return ReciboResponse(
        id=recibo.id,
        empleado_id=recibo.empleado_id,
        empleado_nombre=recibo.empleado.nombre_completo,
        empleado_cedula=recibo.empleado.cedula,
        periodo_id=recibo.periodo_id,
        periodo_nombre=recibo.periodo.nombre,
        fecha_emision=recibo.fecha_emision,
        total_asignaciones=recibo.total_asignaciones,
        total_deducciones=recibo.total_deducciones,
        neto_a_cobrar=recibo.neto_a_cobrar,
        ajuste_centavos=recibo.ajuste_centavos,
        estado=recibo.estado,
        archivo_pdf_path=recibo.archivo_pdf_path,
        hash_contenido=recibo.hash_contenido,
        generado_por=recibo.generado_por,
        creado_en=recibo.creado_en,
        actualizado_en=recibo.actualizado_en,
        detalles=[
            ReciboDetalleResponse(
                id=d.id,
                concepto_id=d.concepto_id,
                concepto_codigo=d.concepto.codigo if d.concepto else "",
                concepto_nombre=d.concepto.nombre if d.concepto else "",
                concepto_tipo=d.concepto.tipo.value if d.concepto else "",
                valor=d.valor,
                orden=d.orden
            )
            for d in recibo.detalles
        ]
    )


@router.delete("/{recibo_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def delete_recibo(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Eliminar recibo (anular). Solo ADMIN.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN
    """
    result = await db.execute(select(Recibo).where(Recibo.id == recibo_id))
    recibo = result.scalar_one_or_none()

    if not recibo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    recibo.estado = EstadoRecibo.ANULADO
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="ANULAR_RECIBO",
        entidad="recibos",
        entidad_id=recibo_id,
        detalle={"empleado_id": recibo.empleado_id, "periodo_id": recibo.periodo_id},
        request=request
    )