"""
Servicio de Auditoría - Logging de acciones.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import Request

from app.models.auditoria import AuditoriaLog
from app.models.usuario import Usuario, RolUsuario


async def registrar_auditoria(
    db: AsyncSession,
    accion: str,
    entidad: str,
    entidad_id: Optional[int] = None,
    usuario_id: Optional[int] = None,
    detalle: Optional[Dict[str, Any]] = None,
    request: Optional[Request] = None,
) -> AuditoriaLog:
    """
    Registrar acción en log de auditoría.
    
    Args:
        db: Sesión de base de datos
        accion: Acción realizada (LOGIN, CREATE, UPDATE, DELETE, DOWNLOAD, etc.)
        entidad: Entidad afectada (usuarios, empleados, recibos, etc.)
        entidad_id: ID de la entidad afectada
        usuario_id: ID del usuario que realizó la acción
        detalle: Diccionario con detalles adicionales
        request: Request de FastAPI para obtener IP y User-Agent
    """
    # Obtener IP y User-Agent si hay request
    ip_origen = None
    user_agent = None
    if request:
        ip_origen = request.client.host if request.client else None
        # Manejar proxy headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            ip_origen = forwarded_for.split(",")[0].strip()
        user_agent = request.headers.get("User-Agent")

    # Si no se pasa usuario_id, intentar obtener del request (si tiene auth)
    if usuario_id is None and request and hasattr(request.state, "user"):
        usuario_id = request.state.user.id if request.state.user else None

    log = AuditoriaLog(
        usuario_id=usuario_id,
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        detalle=json.dumps(detalle, default=str) if detalle else None,
        ip_origen=ip_origen,
        user_agent=user_agent,
        creado_en=datetime.utcnow(),
    )

    db.add(log)
    # No hacemos commit aquí - se hace en la transacción del endpoint
    return log


async def get_auditoria_logs(
    db: AsyncSession,
    usuario_id: Optional[int] = None,
    accion: Optional[str] = None,
    entidad: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[AuditoriaLog], int]:
    """Obtener logs de auditoría con filtros y paginación."""
    from sqlalchemy import func, desc

    query = select(AuditoriaLog).order_by(desc(AuditoriaLog.creado_en))
    count_query = select(func.count(AuditoriaLog.id))

    if usuario_id:
        query = query.where(AuditoriaLog.usuario_id == usuario_id)
        count_query = count_query.where(AuditoriaLog.usuario_id == usuario_id)
    if accion:
        query = query.where(AuditoriaLog.accion == accion)
        count_query = count_query.where(AuditoriaLog.accion == accion)
    if entidad:
        query = query.where(AuditoriaLog.entidad == entidad)
        count_query = count_query.where(AuditoriaLog.entidad == entidad)

    # Total count
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Paginación
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return logs, total


async def get_usuarios_paginados(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    rol: Optional[RolUsuario] = None,
    activo: Optional[bool] = None,
    search: Optional[str] = None,
) -> tuple[list[Usuario], int]:
    """Obtener usuarios con filtros y paginación, retornando lista y total."""
    query = select(Usuario).order_by(Usuario.creado_en.desc())
    count_query = select(func.count(Usuario.id))

    # Apply filters to both queries
    if rol:
        query = query.where(Usuario.rol == rol)
        count_query = count_query.where(Usuario.rol == rol)
    if activo is not None:
        query = query.where(Usuario.activo == activo)
        count_query = count_query.where(Usuario.activo == activo)
    if search:
        search_term = f"%{search}%"
        query = query.where(
            (Usuario.email.ilike(search_term)) |
            (Usuario.nombre_completo.ilike(search_term)) |
            (Usuario.cedula.ilike(search_term))
        )
        count_query = count_query.where(
            (Usuario.email.ilike(search_term)) |
            (Usuario.nombre_completo.ilike(search_term)) |
            (Usuario.cedula.ilike(search_term))
        )

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    usuarios = result.scalars().all()

    return usuarios, total