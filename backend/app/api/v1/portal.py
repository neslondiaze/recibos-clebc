"""
Endpoints del Portal del Empleado - Solo EMPLEADO (y RRHH/ADMIN para ver otros).
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import date
import io

from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.core.rate_limit import limiter
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.recibo import Recibo, EstadoRecibo
from app.models.periodo import Periodo
from app.schemas.recibo import ReciboPortalResponse
from app.schemas.empleado import EmpleadoResponse
from app.services.auditoria import registrar_auditoria
from app.services.recibos_service import ReciboService


router = APIRouter()


@router.get("/mi-perfil", response_model=EmpleadoResponse)
@limiter.limit("30/minute")
async def get_mi_perfil(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener perfil del empleado autenticado.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado al usuario
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        # Si es RRHH/ADMIN, permitir buscar por cédula del usuario
        if current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
            result = await db.execute(
                select(Empleado).where(Empleado.cedula == current_user.cedula)
            )
            empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró empleado vinculado a este usuario"
        )

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PORTAL_VIEW_PERFIL",
        entidad="empleados",
        entidad_id=empleado.id,
        request=request
    )

    return empleado


@router.get("/mis-recibos", response_model=List[ReciboPortalResponse])
@limiter.limit("30/minute")
async def get_mis_recibos(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    estado: Optional[EstadoRecibo] = Query(None),
    anio: Optional[int] = Query(None, ge=2020, le=2050),
    mes: Optional[int] = Query(None, ge=1, le=12),
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener recibos del empleado autenticado.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró empleado vinculado a este usuario"
        )

    # Construir query
    query = select(Recibo, Periodo).join(
        Periodo, Recibo.periodo_id == Periodo.id
    ).where(Recibo.empleado_id == empleado.id)

    if estado:
        query = query.where(Recibo.estado == estado)

    if anio:
        query = query.where(Periodo.anio == anio)
    if mes:
        query = query.where(Periodo.mes == mes)

    query = query.order_by(Periodo.anio.desc(), Periodo.mes.desc(), Periodo.quincena.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    recibos_data = result.all()

    recibos = []
    for recibo, periodo in recibos_data:
        recibos.append(ReciboPortalResponse(
            id=recibo.id,
            periodo_nombre=periodo.nombre,
            fecha_emision=recibo.fecha_emision,
            neto_a_cobrar=recibo.neto_a_cobrar,
            estado=recibo.estado,
            archivo_pdf_path=recibo.archivo_pdf_path
        ))

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PORTAL_VIEW_RECIBOS",
        entidad="recibos",
        entidad_id=empleado.id,
        request=request
    )

    return recibos


@router.get("/mis-recibos/{recibo_id}", response_model=ReciboPortalResponse)
@limiter.limit("30/minute")
async def get_mi_recibo(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de un recibo propio.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró empleado vinculado a este usuario"
        )

    result = await db.execute(
        select(Recibo, Periodo).join(
            Periodo, Recibo.periodo_id == Periodo.id
        ).options(
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(
            Recibo.id == recibo_id,
            Recibo.empleado_id == empleado.id
        )
    )
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    recibo, periodo = row

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PORTAL_VIEW_RECIBO",
        entidad="recibos",
        entidad_id=recibo.id,
        request=request
    )

    return ReciboPortalResponse(
        id=recibo.id,
        periodo_nombre=periodo.nombre,
        fecha_emision=recibo.fecha_emision,
        neto_a_cobrar=recibo.neto_a_cobrar,
        estado=recibo.estado,
        archivo_pdf_path=recibo.archivo_pdf_path
    )


@router.get("/mis-recibos/{recibo_id}/html", response_class=HTMLResponse)
@limiter.limit("30/minute")
async def ver_mi_recibo_html(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Ver recibo propio en formato HTML para impresión.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró empleado vinculado a este usuario"
        )

    result = await db.execute(
        select(Recibo, Periodo).join(
            Periodo, Recibo.periodo_id == Periodo.id
        ).options(
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(
            Recibo.id == recibo_id,
            Recibo.empleado_id == empleado.id
        )
    )
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    recibo, periodo = row

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PORTAL_VIEW_RECIBO_HTML",
        entidad="recibos",
        entidad_id=recibo.id,
        request=request
    )

    # Importar la función de generación de HTML
    from app.api.v1.recibos import generar_html_recibo
    html_content = generar_html_recibo(recibo)
    
    return HTMLResponse(content=html_content)


@router.get("/mis-recibos/{recibo_id}/pdf")
@limiter.limit("30/minute")
async def descargar_mi_recibo_pdf(
    request: Request,
    recibo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Descargar recibo propio en formato PDF.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró empleado vinculado a este usuario"
        )

    result = await db.execute(
        select(Recibo, Periodo).join(
            Periodo, Recibo.periodo_id == Periodo.id
        ).options(
            selectinload(Recibo.detalles).selectinload(Recibo.detalles.property.mapper.class_.concepto)
        ).where(
            Recibo.id == recibo_id,
            Recibo.empleado_id == empleado.id
        )
    )
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recibo no encontrado"
        )

    recibo, periodo = row

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PORTAL_DOWNLOAD_PDF",
        entidad="recibos",
        entidad_id=recibo.id,
        request=request
    )

    # Usar servicio unificado para obtener PDF bytes
    from app.services.recibos_service import ReciboService
    service = ReciboService(db)
    pdf_bytes = await service.obtener_pdf_bytes(recibo_id)

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=recibo_{recibo.empleado.cedula}_{recibo.id}.pdf"}
    )


@router.get("/recibos-disponibles/anios", response_model=List[int])
@limiter.limit("30/minute")
async def get_anios_disponibles(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener años con recibos disponibles para el empleado.
    
    Rate limit: 30 requests/minute per IP
    Roles: EMPLEADO, RRHH, ADMIN
    """
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        return []

    result = await db.execute(
        select(Periodo.anio)
        .join(Recibo, Recibo.periodo_id == Periodo.id)
        .where(Recibo.empleado_id == empleado.id)
        .distinct()
        .order_by(Periodo.anio.desc())
    )
    anios = [row[0] for row in result.all()]

    return anios


@router.get("/recibos-disponibles/periodos", response_model=List[dict])
@limiter.limit("30/minute")
async def get_periodos_disponibles(
    request: Request,
    anio: int = Query(..., ge=2020, le=2050),
    current_user: Usuario = Depends(require_roles(RolUsuario.EMPLEADO, RolUsuario.RRHH, RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener períodos disponibles para un año específico del empleado."""
    # Buscar empleado vinculado
    result = await db.execute(
        select(Empleado).where(Empleado.usuario_id == current_user.id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado and current_user.rol in [RolUsuario.RRHH, RolUsuario.ADMIN] and current_user.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == current_user.cedula)
        )
        empleado = result.scalar_one_or_none()

    if not empleado:
        return []

    result = await db.execute(
        select(Periodo.id, Periodo.anio, Periodo.mes, Periodo.quincena)
        .join(Recibo, Recibo.periodo_id == Periodo.id)
        .where(Recibo.empleado_id == empleado.id)
        .where(Periodo.anio == anio)
        .distinct()
        .order_by(Periodo.mes.desc(), Periodo.quincena.desc())
    )
    
    meses = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]
    
    periodos = [
        {
            "id": row[0], 
            "anio": row[1], 
            "mes": row[2], 
            "quincena": row[3],
            "nombre": f"{'1ª Quincena' if row[3] == 1 else '2ª Quincena'} {meses[row[2] - 1]} {row[1]}"
        }
        for row in result.all()
    ]

    return periodos