"""
Endpoints de Notificaciones.
"""
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload
from typing import Optional, List

from app.core.database import get_db
from app.api.v1.auth import get_current_user
from app.models.notificacion import Notificacion, TipoNotificacion
from app.models.usuario import Usuario
from app.schemas.notificacion import NotificacionResponse, NotificacionListParams

router = APIRouter(prefix="/notificaciones", tags=["Notificaciones"])


@router.get("", response_model=List[NotificacionResponse])
async def listar_notificaciones(
    params: NotificacionListParams = Depends(),
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Notificacion).where(Notificacion.usuario_id == current_user.id)
    if params.leida is not None:
        query = query.where(Notificacion.leida == params.leida)
    if params.tipo:
        query = query.where(Notificacion.tipo == params.tipo)
    query = query.order_by(Notificacion.creado_en.desc())
    query = query.offset((params.page - 1) * params.page_size).limit(params.page_size)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/no-leidas/count")
async def contar_no_leidas(
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(func.count(Notificacion.id)).where(
            Notificacion.usuario_id == current_user.id,
            Notificacion.leida == False
        )
    )
    return {"count": result.scalar()}


@router.put("/{notificacion_id}/leer")
async def marcar_leida(
    notificacion_id: int,
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    notif = await db.execute(
        select(Notificacion).where(
            Notificacion.id == notificacion_id,
            Notificacion.usuario_id == current_user.id
        )
    )
    notif = notif.scalar_one_or_none()
    if not notif:
        raise HTTPException(404, "Notificación no encontrada")
    notif.leida = True
    notif.leida_en = datetime.utcnow()
    await db.commit()
    return {"ok": True}


@router.put("/leer-todas")
async def marcar_todas_leidas(
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    await db.execute(
        update(Notificacion)
        .where(Notificacion.usuario_id == current_user.id, Notificacion.leida == False)
        .values(leida=True, leida_en=datetime.utcnow())
    )
    await db.commit()
    return {"ok": True}