"""
Endpoints de Gestión de Períodos de Nómina.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date

from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.core.rate_limit import limiter
from app.models.usuario import Usuario, RolUsuario
from app.models.periodo import Periodo
from app.schemas.periodo import (
    PeriodoCreate,
    PeriodoUpdate,
    PeriodoResponse,
)
from app.services.auditoria import registrar_auditoria


router = APIRouter()


@router.get("", response_model=List[PeriodoResponse])
@limiter.limit("60/minute")
async def list_periodos(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=100),
    anio: Optional[int] = Query(None, ge=2020, le=2050),
    estado: Optional[str] = Query(None, description="Filtrar por estado: abierto, cerrado, procesando, pagado"),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Listar períodos con paginación y filtros.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    query = select(Periodo)

    # Filtros
    if anio:
        query = query.where(Periodo.anio == anio)
    if estado:
        query = query.where(Periodo.estado == estado)

    # Orden y paginación
    query = query.order_by(Periodo.anio.desc(), Periodo.mes.desc(), Periodo.quincena.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    periodos = result.scalars().all()

    return periodos


@router.get("/{periodo_id}", response_model=PeriodoResponse)
@limiter.limit("60/minute")
async def get_periodo(
    request: Request,
    periodo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de un período.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(select(Periodo).where(Periodo.id == periodo_id))
    periodo = result.scalar_one_or_none()

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Período no encontrado"
        )

    return periodo


@router.post("", response_model=PeriodoResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def create_periodo(
    request: Request,
    periodo_data: PeriodoCreate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Crear nuevo período.
    
    Rate limit: 10 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    # Verificar unicidad
    result = await db.execute(
        select(Periodo).where(
            Periodo.anio == periodo_data.anio,
            Periodo.mes == periodo_data.mes,
            Periodo.quincena == periodo_data.quincena
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ya existe un período para esa quincena"
        )

    periodo = Periodo(**periodo_data.model_dump())
    db.add(periodo)
    await db.commit()
    await db.refresh(periodo)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="CREATE_PERIODO",
        entidad="periodos",
        entidad_id=periodo.id,
        detalle={"anio": periodo.anio, "mes": periodo.mes, "quincena": periodo.quincena},
        request=request
    )

    return periodo


@router.put("/{periodo_id}", response_model=PeriodoResponse)
@limiter.limit("10/minute")
async def update_periodo(
    request: Request,
    periodo_id: int,
    periodo_data: PeriodoUpdate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Actualizar período.
    
    Rate limit: 10 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(select(Periodo).where(Periodo.id == periodo_id))
    periodo = result.scalar_one_or_none()

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Período no encontrado"
        )

    # Verificar unicidad si se cambian anio/mes/quincena
    update_data = periodo_data.model_dump(exclude_unset=True)
    if any(k in update_data for k in ["anio", "mes", "quincena"]):
        new_anio = update_data.get("anio", periodo.anio)
        new_mes = update_data.get("mes", periodo.mes)
        new_quincena = update_data.get("quincena", periodo.quincena)
        result = await db.execute(
            select(Periodo).where(
                Periodo.anio == new_anio,
                Periodo.mes == new_mes,
                Periodo.quincena == new_quincena,
                Periodo.id != periodo_id
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ya existe un período para esa quincena"
            )

    # Actualizar campos
    for field, value in update_data.items():
        setattr(periodo, field, value)

    await db.commit()
    await db.refresh(periodo)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_PERIODO",
        entidad="periodos",
        entidad_id=periodo.id,
        detalle=update_data,
        request=request
    )

    return periodo


@router.delete("/{periodo_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def delete_periodo(
    request: Request,
    periodo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Eliminar período (solo si no tiene recibos). Solo ADMIN.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN
    """
    result = await db.execute(select(Periodo).where(Periodo.id == periodo_id))
    periodo = result.scalar_one_or_none()

    if not periodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Período no encontrado"
        )

    # Verificar que no tenga recibos asociados
    from app.models.recibo import Recibo
    result = await db.execute(select(Recibo).where(Recibo.periodo_id == periodo_id))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar un período con recibos generados"
        )

    await db.delete(periodo)
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_PERIODO",
        entidad="periodos",
        entidad_id=periodo_id,
        detalle={"anio": periodo.anio, "mes": periodo.mes, "quincena": periodo.quincena},
        request=request
    )