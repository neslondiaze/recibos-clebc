"""
Endpoints de Notificaciones.
"""
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload
from typing import Optional, List
from pydantic import BaseModel

from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.models.notificacion import Notificacion, TipoNotificacion
from app.models.usuario import Usuario, RolUsuario
from app.schemas.notificacion import NotificacionResponse, NotificacionListParams, NotificacionCreate

router = APIRouter(tags=["Notificaciones"])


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


# ==================== ENDPOINTS ADMIN ====================

class NotificacionAdminCreate(BaseModel):
    """Esquema para crear notificaciones desde admin"""
    tipo: TipoNotificacion
    titulo: str
    mensaje: str
    datos_extra: Optional[str] = None
    usuario_ids: Optional[List[int]] = None  # None = broadcast a todos
    solo_activos: bool = True


@router.post("/admin/crear", response_model=dict)
async def crear_notificacion_admin(
    data: NotificacionAdminCreate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """
    Crear notificación individual o masiva (broadcast).
    Solo ADMIN y RRHH.
    """
    # Determinar destinatarios
    if data.usuario_ids:
        # Notificación individual a usuarios específicos
        query = select(Usuario.id).where(Usuario.id.in_(data.usuario_ids))
        if data.solo_activos:
            query = query.where(Usuario.activo == True)
        result = await db.execute(query)
        destinatarios = result.scalars().all()
        
        if not destinatarios:
            raise HTTPException(400, "No se encontraron usuarios válidos")
    else:
        # Broadcast a todos los usuarios
        query = select(Usuario.id)
        if data.solo_activos:
            query = query.where(Usuario.activo == True)
        result = await db.execute(query)
        destinatarios = result.scalars().all()
    
    # Crear notificaciones en lote
    notificaciones = [
        Notificacion(
            usuario_id=uid,
            tipo=data.tipo,
            titulo=data.titulo,
            mensaje=data.mensaje,
            datos_extra=data.datos_extra,
        )
        for uid in destinatarios
    ]
    
    db.add_all(notificaciones)
    await db.commit()
    
    return {
        "ok": True,
        "enviadas": len(notificaciones),
        "tipo": "individual" if data.usuario_ids else "broadcast"
    }


@router.get("/admin/usuarios", response_model=List[dict])
async def listar_usuarios_para_notificar(
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """
    Listar usuarios para selector de destinatarios.
    Solo ADMIN y RRHH.
    """
    query = select(Usuario.id, Usuario.email, Usuario.nombre_completo, Usuario.rol, Usuario.activo).where(
        Usuario.activo == True
    ).order_by(Usuario.nombre_completo)
    result = await db.execute(query)
    usuarios = result.all()
    
    return [
        {
            "id": u.id,
            "email": u.email,
            "nombre": u.nombre_completo or u.email,
            "rol": u.rol.value if hasattr(u.rol, 'value') else u.rol,
        }
        for u in usuarios
    ]