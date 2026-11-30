"""
Endpoints de Gestión de Recibos de Pago.
"""
from typing import Optional, List
import io
import json
import os
import hmac
import hashlib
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
from app.services.recibo_verificacion import (
    generar_datos_verificacion,
    generar_verification_code,
)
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
    
    recibo_encontrado = None
    for r in recibos:
        # Usar función unificada para generar código de verificación
        calculated_code = generar_verification_code(r)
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
    """Generar HTML para visualización del recibo con logo, verificación y QR.
    Layout idéntico al modelo oficial del CLEBC (primera imagen): tabla de 4 columnas
    (Concepto | Asignaciones | Concepto | Deducciones), código de verificación + QR,
    y NETO A COBRAR destacado.
    """
    import qrcode
    import base64
    import html
    import secrets
    from decimal import Decimal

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

    # Formatear moneda al estilo del recibo oficial (puntos para miles, coma para decimales)
    def fmt_moneda(valor: Decimal) -> str:
        return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # Obtener logo en base64
    logo_b64 = _get_logo_base64()

    # Usar módulo unificado para verificación y QR
    datos_verificacion = generar_datos_verificacion(recibo, empleado, periodo)
    verification_code = datos_verificacion["verification_code"]
    qr_base64 = datos_verificacion["qr_base64"]

    # CSP nonce
    csp_nonce = secrets.token_urlsafe(16)

    # Escapar todos los valores para HTML
    institucion_escaped = h("CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES")
    direccion_escaped = h("DIRECCIÓN DE TALENTO HUMANO")
    verification_code_escaped = h(verification_code)
    periodo_nombre_escaped = h(periodo.nombre if periodo else "N/A")

    # Datos del empleado
    empleado_nombre = h((empleado.nombres + " " + empleado.apellidos) if empleado else "N/A")
    empleado_cedula = h(empleado.cedula if empleado else "N/A")
    cargo_escaped = h(empleado.cargo if empleado and empleado.cargo else "—")
    departamento_escaped = h(empleado.departamento if empleado else "N/A")
    tipo_nomina_escaped = h(empleado.tipo_nomina if empleado else "N/A")
    fecha_ingreso_escaped = h(empleado.fecha_ingreso.strftime('%d/%m/%Y') if empleado and empleado.fecha_ingreso else "N/A")
    fecha_emision = h(recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A')
    periodo_tabla = h(periodo.nombre if periodo else "N/A")
    hash_completo_escaped = h(recibo.hash_contenido if recibo.hash_contenido else 'N/A')
    creado_en_str = h(recibo.creado_en.strftime('%d/%m/%Y %H:%M') if recibo.creado_en else '')
    
    # HTML con CSP, sin onerror inline, valores escapados
    html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'self' data:; style-src 'self' 'unsafe-inline'; img-src 'self' data:; script-src 'self' 'nonce-{csp_nonce}';">
    <title>Recibo de Pago - {recibo.id}</title>
    <style>
        @page {{ size: A4; margin: 10mm 12mm 12mm 12mm; }}
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; font-size: 11px; color: #000; }}
        .page {{ width: 780px; margin: 0 auto; }}
        .header-institucion {{ text-align: center; margin-bottom: 6px; }}
        .header-institucion h2 {{ margin: 0; font-size: 15px; font-weight: bold; color: #003366; letter-spacing: 0.5px; }}
        .header-institucion p {{ margin: 1px 0; font-size: 9.5px; color: #0056a0; }}
        .linea-separadora {{ border: 0; border-top: 2px solid #003366; margin: 6px 0 4px 0; }}
        .titulo-recibo {{ text-align: center; margin: 4px 0 2px 0; }}
        .titulo-recibo h1 {{ margin: 0; font-size: 16px; font-weight: bold; color: #003366; }}
        .subtitulo-recibo {{ text-align: center; margin: 0 0 8px 0; font-size: 10px; color: #333; }}
        .tabla-datos {{ width: 100%; border-collapse: collapse; margin: 0 0 8px 0; font-size: 10px; }}
        .tabla-datos td {{ border: 0.5px solid #999; padding: 3px 5px; vertical-align: middle; }}
        .tabla-datos .label {{ font-weight: bold; width: 22%; background: #f5f5f5; }}
        .tabla-datos .valor {{ width: 28%; }}
        .verif-qr {{ width: 100%; border-collapse: collapse; margin: 6px 0 10px 0; }}
        .verif-qr td {{ border: 0.5px solid #999; padding: 5px; vertical-align: middle; }}
        .verif-label {{ font-weight: bold; font-size: 9px; width: 42%; }}
        .verif-codigo {{ font-family: monospace; font-weight: bold; font-size: 11px; text-align: center; width: 28%; }}
        .qr-cell {{ width: 30%; text-align: center; }}
        .tabla-principal {{ width: 100%; border-collapse: collapse; margin: 4px 0 6px 0; font-size: 10px; }}
        .tabla-principal th {{ border: 0.5px solid #003366; background: #003366; color: #fff; font-weight: bold; padding: 4px; text-align: center; font-size: 9.5px; }}
        .tabla-principal td {{ border: 0.5px solid #999; padding: 3px 5px; vertical-align: top; }}
        .tabla-principal td.num {{ text-align: right; }}
        .tabla-principal col.concepto {{ width: 33%; }}
        .tabla-principal col.valor {{ width: 17%; }}
        .fila-total {{ background: #e8f0fe; font-weight: bold; }}
        .fila-total td {{ border-top: 1.5px solid #003366; }}
        .fila-neto {{ background: #006600; color: #fff; font-weight: bold; font-size: 11px; }}
        .fila-neto td {{ border-top: 1.5px solid #003366; text-align: center; }}
        .pie {{ margin-top: 14px; font-size: 8px; color: #555; border-top: 0.5px solid #999; padding-top: 5px; }}
        .pie p {{ margin: 2px 0; }}
        .firma {{ margin-top: 10px; font-size: 8px; color: #333; }}
        .firma p {{ margin: 1px 0; text-align: center; }}
        @media print {{
            body {{ margin: 0; padding: 0; }}
            .no-print {{ display: none; }}
        }}
    </style>
</head>
<body>
    <div class="page">
        <!-- ENCABEZADO INSTITUCIONAL -->
        <div class="header-institucion">
            <img src="data:image/png;base64,{logo_b64}" alt="Logo CLEBC" style="width: 55px; height: 55px; float: left; margin-right: 10px;" />
            <h2>{institucion_escaped}</h2>
            <p>{direccion_escaped}</p>
        </div>
        <hr class="linea-separadora" />

        <!-- TÍTULO DEL RECIBO -->
        <div class="titulo-recibo">
            <h1>RECIBO DE PAGO DE NÓMINA</h1>
            <p class="subtitulo-recibo">{periodo_nombre_escaped}</p>
        </div>

        <!-- DATOS DEL EMPLEADO (tabla 4 columnas) -->
        <table class="tabla-datos">
            <tr>
                <td class="label">Cédula:</td>
                <td class="valor">{empleado_cedula}</td>
                <td class="label">Nombres:</td>
                <td class="valor">{empleado_nombre}</td>
            </tr>
            <tr>
                <td class="label">Cargo:</td>
                <td class="valor">{cargo_escaped}</td>
                <td class="label">Departamento:</td>
                <td class="valor">{departamento_escaped}</td>
            </tr>
            <tr>
                <td class="label">Tipo Nómina:</td>
                <td class="valor">{tipo_nomina_escaped}</td>
                <td class="label">Fecha Ingreso:</td>
                <td class="valor">{fecha_ingreso_escaped}</td>
            </tr>
            <tr>
                <td class="label">Período:</td>
                <td class="valor">{periodo_tabla}</td>
                <td class="label">Fecha Emisión:</td>
                <td class="valor">{fecha_emision}</td>
            </tr>
        </table>

        <!-- CÓDIGO DE VERIFICACIÓN + QR -->
        <table class="verif-qr">
            <tr>
                <td class="verif-label">CÓDIGO DE VERIFICACIÓN</td>
                <td class="verif-codigo">{verification_code_escaped}</td>
                <td class="qr-cell">
                    <img src="data:image/png;base64,{qr_base64}" alt="QR verificación" style="width: 34px; height: 34px;" />
                </td>
            </tr>
        </table>

        <!-- TABLA PRINCIPAL: CONCEPTO | ASIGNACIONES | CONCEPTO | DEDUCCIONES -->
        <table class="tabla-principal">
            <colgroup>
                <col class="concepto">
                <col class="valor">
                <col class="concepto">
                <col class="valor">
            </colgroup>
            <thead>
                <tr>
                    <th>CONCEPTO</th>
                    <th>ASIGNACIONES</th>
                    <th>CONCEPTO</th>
                    <th>DEDUCCIONES</th>
                </tr>
            </thead>
            <tbody>
    """
    
    # Construir filas combinadas (asignaciones a la izquierda, deducciones a la derecha)
    max_filas = max(len(asignaciones), len(deducciones))
    for i in range(max_filas):
        html_content += "<tr>"
        # Asignación (par izquierda)
        if i < len(asignaciones):
            a = asignaciones[i]
            concepto_nombre = h(a.concepto.nombre if a.concepto else 'N/A')
            html_content += f"<td>{concepto_nombre}</td><td class='num'>{fmt_moneda(a.valor)}</td>"
        else:
            html_content += "<td></td><td></td>"
        # Deducción (par derecha)
        if i < len(deducciones):
            d = deducciones[i]
            concepto_nombre = h(d.concepto.nombre if d.concepto else 'N/A')
            html_content += f"<td>{concepto_nombre}</td><td class='num'>{fmt_moneda(d.valor)}</td>"
        else:
            html_content += "<td></td><td></td>"
        html_content += "</tr>"
    
    # Filas de totales en la tabla principal de 4 columnas
    html_content += f"""
                <tr class="fila-total">
                    <td>TOTAL ASIGNACIONES</td>
                    <td class="num">{fmt_moneda(Decimal(str(total_asignaciones)))}</td>
                    <td>TOTAL DEDUCCIONES</td>
                    <td class="num">{fmt_moneda(Decimal(str(total_deducciones)))}</td>
                </tr>
                <tr class="fila-neto">
                    <td colspan="4">NETO A COBRAR &nbsp;&nbsp;|&nbsp;&nbsp; {fmt_moneda(Decimal(str(neto)))}</td>
                </tr>
            </tbody>
        </table>

        <!-- PIE DE PÁGINA -->
        <div class="pie">
            <p>Este recibo fue generado automáticamente el {creado_en_str} por el Sistema de Nómina del CLEBC.</p>
            <p>Hash de integridad (SHA-256): {hash_completo_escaped}</p>
            <p>Documento válido sin firma física según normativa vigente.</p>
        </div>

        <div class="firma">
            <p>_________________________________                    _________________________________</p>
            <p>Recibí Conforme                                                    Autorizado por Talento Humano</p>
            <p>Cédula: {empleado_cedula}                                                            Fecha: {fecha_emision}</p>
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