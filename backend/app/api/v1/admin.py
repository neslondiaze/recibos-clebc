"""
Endpoints de Administración - Solo ADMIN.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Body, Response, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import datetime, date
from pathlib import Path
from uuid import uuid4

from app.core.database import get_db
from app.core.config import settings
from app.api.v1.auth import get_current_user, require_roles
from app.core.rate_limit import limiter
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.auditoria import AuditoriaLog
from app.models.recibo import Recibo
from app.models.carga import CargaMasiva, EstadoCarga
from app.models.periodo import Periodo
from app.models.tipo_nomina import TipoNomina
from app.models.tipo_empleado import TipoEmpleado
from sqlalchemy import case, func
from app.schemas.usuario import UsuarioResponse, UsuarioUpdate, RolUpdate
from app.schemas.auditoria import AuditoriaLogResponse
from app.schemas.catalogo import (
    TipoNominaCreate,
    TipoNominaUpdate,
    TipoNominaResponse,
    TipoEmpleadoCreate,
    TipoEmpleadoUpdate,
    TipoEmpleadoResponse,
    ConfiguracionResponse,
    ConfiguracionUpdate,
    LogoUploadResponse,
)
from app.services.auditoria import registrar_auditoria, get_auditoria_logs, get_usuarios_paginados
from app.services.configuracion_service import (
    CLAVE_INSTITUCION,
    CLAVE_LOGO_PATH,
    CLAVE_NOMBRE_SISTEMA,
    actualizar_configuracion,
    normalizar_logo_url,
    obtener_configuracion,
)


router = APIRouter()


@router.get("/usuarios", response_model=List[UsuarioResponse])
@limiter.limit("30/minute")
async def list_usuarios(
    request: Request,
    response: Response,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    rol: Optional[RolUsuario] = Query(None),
    activo: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Listar todos los usuarios. Solo ADMIN.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN
    """
    usuarios, total = await get_usuarios_paginados(
        db=db,
        page=page,
        page_size=page_size,
        rol=rol,
        activo=activo,
        search=search,
    )

    # Set header for frontend pagination
    response.headers["x-total-count"] = str(total)

    return usuarios


@router.get("/usuarios/{usuario_id}", response_model=UsuarioResponse)
@limiter.limit("30/minute")
async def get_usuario(
    request: Request,
    usuario_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de un usuario. Solo ADMIN.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN
    """
    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )

    return usuario


@router.put("/usuarios/{usuario_id}", response_model=UsuarioResponse)
@limiter.limit("10/minute")
async def update_usuario(
    request: Request,
    usuario_id: int,
    user_data: UsuarioUpdate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Actualizar usuario (incluye rol y activo). Solo ADMIN.
    
    Rate limit: 10 requests/minute per IP
    Roles: ADMIN
    """
    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )

    # No permitir desactivar al último admin
    if user_data.activo is False and usuario.rol == RolUsuario.ADMIN:
        result = await db.execute(
            select(func.count(Usuario.id)).where(
                Usuario.rol == RolUsuario.ADMIN,
                Usuario.activo == True,
                Usuario.id != usuario_id
            )
        )
        other_admins = result.scalar_one()
        if other_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar el último administrador activo"
            )

    # No permitir cambiar el propio rol a no-admin si eres el último admin
    if user_data.rol and user_data.rol != RolUsuario.ADMIN and current_user.id == usuario_id:
        if current_user.rol == RolUsuario.ADMIN:
            result = await db.execute(
                select(func.count(Usuario.id)).where(
                    Usuario.rol == RolUsuario.ADMIN,
                    Usuario.activo == True,
                    Usuario.id != usuario_id
                )
            )
            other_admins = result.scalar_one()
            if other_admins == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se puede quitar el rol de administrador al último admin activo"
                )

    update_data = user_data.model_dump(exclude_unset=True)
    old_rol = usuario.rol
    old_activo = usuario.activo

    for field, value in update_data.items():
        if field == "rol" and isinstance(value, str):
            value = RolUsuario(value)
        setattr(usuario, field, value)

    await db.commit()
    await db.refresh(usuario)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_USUARIO",
        entidad="usuarios",
        entidad_id=usuario.id,
        detalle={
            "campos_actualizados": list(update_data.keys()),
            "rol_anterior": old_rol.value,
            "rol_nuevo": usuario.rol.value,
            "activo_anterior": old_activo,
            "activo_nuevo": usuario.activo,
        },
        request=request
    )

    return usuario


@router.put("/usuarios/{usuario_id}/rol", response_model=UsuarioResponse)
@router.put("/admin/usuarios/{usuario_id}/rol", response_model=UsuarioResponse)
@limiter.limit("10/minute")
async def update_usuario_rol(
    request: Request,
    usuario_id: int,
    rol_data: RolUpdate = Body(...),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Cambiar solo el rol de un usuario. Solo ADMIN."""
    try:
        nuevo_rol = RolUsuario(rol_data.rol)
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Rol invalido")
    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()
    if not usuario:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    usuario.rol = nuevo_rol
    await db.commit()
    await db.refresh(usuario)
    return usuario


@router.delete("/usuarios/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def delete_usuario(
    request: Request,
    usuario_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Desactivar usuario (soft delete). Solo ADMIN.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN
    """
    if usuario_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puede desactivar su propio usuario"
        )

    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )

    # No permitir desactivar al último admin
    if usuario.rol == RolUsuario.ADMIN:
        result = await db.execute(
            select(func.count(Usuario.id)).where(
                Usuario.rol == RolUsuario.ADMIN,
                Usuario.activo == True,
                Usuario.id != usuario_id
            )
        )
        other_admins = result.scalar_one()
        if other_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede desactivar el último administrador activo"
            )

    usuario.activo = False
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_USUARIO",
        entidad="usuarios",
        entidad_id=usuario_id,
        detalle={"email": usuario.email, "rol": usuario.rol.value},
        request=request
    )


@router.post("/usuarios/{usuario_id}/reset-2fa", status_code=status.HTTP_200_OK)
@limiter.limit("5/minute")
async def reset_usuario_2fa(
    request: Request,
    usuario_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Resetear 2FA de un usuario (forzar reconfiguración). Solo ADMIN.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN
    """
    if usuario_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use su propio endpoint /2fa/disable para resetear su 2FA"
        )

    result = await db.execute(select(Usuario).where(Usuario.id == usuario_id))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado"
        )

    usuario.two_fa_enabled = False
    usuario.two_fa_secret = None
    usuario.two_fa_backup_codes = None
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="ADMIN_RESET_2FA",
        entidad="usuarios",
        entidad_id=usuario_id,
        detalle={"target_email": usuario.email},
        request=request
    )

    return {"message": f"2FA reseteado para usuario {usuario.email}"}


@router.get("/auditoria", response_model=List[AuditoriaLogResponse])
@limiter.limit("30/minute")
async def get_auditoria(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    usuario_id: Optional[int] = Query(None),
    accion: Optional[str] = Query(None),
    entidad: Optional[str] = Query(None),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener logs de auditoría. Solo ADMIN.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN
    """
    logs, total = await get_auditoria_logs(
        db=db,
        usuario_id=usuario_id,
        accion=accion,
        entidad=entidad,
        page=page,
        page_size=page_size
    )

    # Enriquecer con email de usuario
    response = []
    for log in logs:
        usuario_email = None
        if log.usuario_id:
            result = await db.execute(select(Usuario.email).where(Usuario.id == log.usuario_id))
            usuario_email = result.scalar_one_or_none()

        response.append(AuditoriaLogResponse(
            id=log.id,
            usuario_id=log.usuario_id,
            usuario_email=usuario_email,
            accion=log.accion,
            entidad=log.entidad,
            entidad_id=log.entidad_id,
            detalle=log.detalle,
            ip_origen=log.ip_origen,
            user_agent=log.user_agent,
            creado_en=log.creado_en
        ))

    return response


@router.get("/estadisticas")
@limiter.limit("60/minute")
async def get_estadisticas(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener estadísticas generales del sistema. Solo ADMIN.
    
    Rate limit: 10 requests/minute per IP
    Roles: ADMIN
    """
    # Total usuarios
    result = await db.execute(select(func.count(Usuario.id)))
    total_usuarios = result.scalar_one()

    # Usuarios por rol
    result = await db.execute(
        select(Usuario.rol, func.count(Usuario.id))
        .group_by(Usuario.rol)
    )
    usuarios_por_rol = {rol.value: count for rol, count in result.all()}

    # Usuarios activos/inactivos
    result = await db.execute(
        select(Usuario.activo, func.count(Usuario.id))
        .group_by(Usuario.activo)
    )
    usuarios_por_estado = {str(activo): count for activo, count in result.all()}

    # Empleados
    result = await db.execute(select(func.count(Empleado.id)).where(Empleado.activo == True))
    empleados_activos = result.scalar_one()

    result = await db.execute(select(func.count(Empleado.id)))
    total_empleados = result.scalar_one()

    # Total recibos generados
    result = await db.execute(select(func.count(Recibo.id)))
    recibos_generados = result.scalar_one()

    # Total cargas masivas procesadas (estado COMPLETADO)
    result = await db.execute(
        select(func.count(CargaMasiva.id))
        .where(CargaMasiva.estado == EstadoCarga.COMPLETADO)
    )
    cargas_procesadas = result.scalar_one()

    # Auditoría - últimas 24h
    from datetime import timedelta
    hace_24h = datetime.utcnow() - timedelta(hours=24)
    result = await db.execute(
        select(func.count(AuditoriaLog.id))
        .where(AuditoriaLog.creado_en >= hace_24h)
    )
    auditoria_24h = result.scalar_one()

    # Logins exitosos últimas 24h
    result = await db.execute(
        select(func.count(AuditoriaLog.id))
        .where(
            AuditoriaLog.accion == "LOGIN",
            AuditoriaLog.creado_en >= hace_24h
        )
    )
    logins_24h = result.scalar_one()

    # Logins fallidos últimas 24h
    result = await db.execute(
        select(func.count(AuditoriaLog.id))
        .where(
            AuditoriaLog.accion == "LOGIN_FAILED",
            AuditoriaLog.creado_en >= hace_24h
        )
    )
    logins_fallidos_24h = result.scalar_one()

    # 2FA verificaciones últimas 24h
    result = await db.execute(
        select(func.count(AuditoriaLog.id))
        .where(
            AuditoriaLog.accion == "2FA_VERIFIED",
            AuditoriaLog.creado_en >= hace_24h
        )
    )
    verificaciones_2fa_24h = result.scalar_one()

    # Períodos por estado
    result = await db.execute(
        select(Periodo.estado, func.count(Periodo.id))
        .group_by(Periodo.estado)
    )
    periodos_por_estado = {estado.value: count for estado, count in result.all()}

    periodos_abiertos = periodos_por_estado.get("abierto", 0)
    periodos_procesando = periodos_por_estado.get("procesando", 0)
    periodos_cerrados = periodos_por_estado.get("cerrado", 0)

    return {
        "total_usuarios": total_usuarios,
        "usuarios_por_rol": usuarios_por_rol,
        "usuarios_por_estado": usuarios_por_estado,
        "empleados_activos": empleados_activos,
        "total_empleados": total_empleados,
        "recibos_generados": recibos_generados,
        "cargas_procesadas": cargas_procesadas,
        "auditoria_ultimas_24h": auditoria_24h,
        "logins_24h": logins_24h,
        "logins_fallidos_24h": logins_fallidos_24h,
        "verificaciones_2fa_24h": verificaciones_2fa_24h,
        "periodos_abiertos": periodos_abiertos,
        "periodos_procesando": periodos_procesando,
        "periodos_cerrados": periodos_cerrados,
    }


# ==================== DASHBOARD ENDPOINTS ====================

@router.get("/trabajadores-breakdown")
@limiter.limit("30/minute")
async def get_trabajadores_breakdown(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db),
):
    """
    Obtener breakdown de trabajadores activos por tipo_empleado.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN, RRHH
    
    Returns:
        {
            "FIJO": 45,
            "CONTRATADO": 12,
            "OBRERO": 30,
            "JUBILADO": 8,
            "PENSIONADO": 5,
            "total": 100
        }
    """
    # Query: count active employees grouped by tipo_empleado
    # Default to 'FIJO' if tipo_empleado is null
    query = select(
        func.coalesce(Empleado.tipo_empleado, 'FIJO').label('tipo_empleado'),
        func.count(Empleado.id).label('count')
    ).where(
        Empleado.activo == True
    ).group_by(
        func.coalesce(Empleado.tipo_empleado, 'FIJO')
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # Build response with all expected types
    breakdown = {
        "FIJO": 0,
        "CONTRATADO": 0,
        "OBRERO": 0,
        "JUBILADO": 0,
        "PENSIONADO": 0,
        "total": 0
    }
    
    for tipo, count in rows:
        if tipo in breakdown:
            breakdown[tipo] = count
        else:
            # Handle unexpected types by adding them
            breakdown[tipo] = count
        breakdown["total"] += count
    
    return breakdown


@router.get("/ultima-carga")
@limiter.limit("30/minute")
async def get_ultima_carga(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db),
):
    """
    Obtener la carga masiva más reciente con todos sus detalles.
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN, RRHH
    
    Returns:
        {
            "id": 184,
            "archivo_original": "RECIBOS_PAGO_10_OCTUBRE_2026.xlsx",
            "tipo_archivo": "XLSX",
            "estado": "completado",
            "registros_procesados": 216,
            "registros_exitosos": 216,
            "registros_con_error": 0,
            "creado_en": "2026-11-29T03:15:22.123Z",
            "finalizado_en": "2026-11-29T03:15:45.456Z",
            "empleados_creados": 108,
            "empleados_actualizados": 2,
            "recibos_creados": 216,
            "recibos_duplicados": 0
        }
    """
    query = select(CargaMasiva).order_by(CargaMasiva.creado_en.desc()).limit(1)
    result = await db.execute(query)
    carga = result.scalar_one_or_none()
    
    if not carga:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay cargas masivas registradas"
        )
    
    # Parse detalles_errores if it exists to get extra stats
    empleados_creados = 0
    empleados_actualizados = 0
    recibos_creados = 0
    recibos_duplicados = 0
    
    if carga.detalles_errores:
        import json
        try:
            detalles = json.loads(carga.detalles_errores)
            if isinstance(detalles, dict):
                empleados_creados = detalles.get("empleados_creados", 0)
                empleados_actualizados = detalles.get("empleados_actualizados", 0)
                recibos_creados = detalles.get("recibos_creados", 0)
                recibos_duplicados = detalles.get("recibos_duplicados", 0)
        except (json.JSONDecodeError, TypeError):
            pass
    
    return {
        "id": carga.id,
        "archivo_original": carga.archivo_original,
        "tipo_archivo": carga.tipo_archivo,
        "estado": carga.estado.value,
        "registros_procesados": carga.registros_procesados,
        "registros_exitosos": carga.registros_exitosos,
        "registros_con_error": carga.registros_con_error,
        "creado_en": carga.creado_en.isoformat() + "Z" if carga.creado_en else None,
        "finalizado_en": carga.finalizado_en.isoformat() + "Z" if carga.finalizado_en else None,
        "empleados_creados": empleados_creados,
        "empleados_actualizados": empleados_actualizados,
        "recibos_creados": recibos_creados,
        "recibos_duplicados": recibos_duplicados,
    }


@router.get("/periodos-meses-cargados")
@limiter.limit("30/minute")
async def get_periodos_meses_cargados(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db),
):
    """
    Obtener lista de meses/años que tienen periodos (para mostrar "meses cargados").
    
    Rate limit: 30 requests/minute per IP
    Roles: ADMIN, RRHH
    
    Returns:
        {
            "meses_cargados": [
                {"anio": 2026, "mes": 1, "nombre": "Enero 2026", "periodos": 2, "estado": "cerrado"},
                {"anio": 2026, "mes": 2, "nombre": "Febrero 2026", "periodos": 2, "estado": "cerrado"},
                {"anio": 2026, "mes": 8, "nombre": "Agosto 2026", "periodos": 2, "estado": "abierto"}
            ]
        }
    """
    # Query to get periods grouped by year/month
    # Count quincenas per month, get most advanced state
    meses_query = select(
        Periodo.anio,
        Periodo.mes,
        func.count(Periodo.id).label('periodos_count'),
        func.max(
            case(
                (Periodo.estado == "publicado", 4),
                (Periodo.estado == "cerrado", 3),
                (Periodo.estado == "procesando", 2),
                (Periodo.estado == "abierto", 1),
                else_=0
            )
        ).label('max_estado_valor')
    ).group_by(
        Periodo.anio,
        Periodo.mes
    ).order_by(
        Periodo.anio.desc(),
        Periodo.mes.desc()
    )
    
    result = await db.execute(meses_query)
    rows = result.all()
    
    meses_nombres = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]
    
    estado_map = {
        4: "publicado",
        3: "cerrado",
        2: "procesando",
        1: "abierto",
        0: "desconocido"
    }
    
    meses_cargados = []
    for anio, mes, periodos_count, max_estado_valor in rows:
        meses_cargados.append({
            "anio": anio,
            "mes": mes,
            "nombre": f"{meses_nombres[mes - 1]} {anio}",
            "periodos": periodos_count,
            "estado": estado_map.get(max_estado_valor, "desconocido")
        })
    
    return {"meses_cargados": meses_cargados}


# ==================== CATÁLOGOS: TIPOS DE NÓMINA ====================

async def _validar_nombre_catalogo_unico(
    db: AsyncSession,
    modelo,
    nombre: str,
    excluir_id: Optional[int] = None,
) -> None:
    """Evitar nombres duplicados (comparación sin distinguir mayúsculas)."""
    query = select(modelo).where(func.lower(modelo.nombre) == nombre.lower())
    if excluir_id is not None:
        query = query.where(modelo.id != excluir_id)
    result = await db.execute(query)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe un registro con el nombre '{nombre}'",
        )


@router.get("/tipos-nomina", response_model=List[TipoNominaResponse])
@limiter.limit("60/minute")
async def list_tipos_nomina(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Listar todos los tipos de nómina (activos e inactivos). Solo ADMIN."""
    result = await db.execute(
        select(TipoNomina).order_by(TipoNomina.orden, TipoNomina.nombre)
    )
    return result.scalars().all()


@router.post(
    "/tipos-nomina",
    response_model=TipoNominaResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("20/minute")
async def create_tipo_nomina(
    request: Request,
    data: TipoNominaCreate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Crear un tipo de nómina. Solo ADMIN."""
    nombre = data.nombre.strip()
    if not nombre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre es obligatorio",
        )

    await _validar_nombre_catalogo_unico(db, TipoNomina, nombre)

    tipo = TipoNomina(nombre=nombre, activo=data.activo, orden=data.orden)
    db.add(tipo)
    await db.flush()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="CREATE_TIPO_NOMINA",
        entidad="tipos_nomina",
        entidad_id=tipo.id,
        detalle={"nombre": nombre},
        request=request,
    )

    await db.commit()
    await db.refresh(tipo)
    return tipo


@router.put("/tipos-nomina/{tipo_id}", response_model=TipoNominaResponse)
@limiter.limit("20/minute")
async def update_tipo_nomina(
    request: Request,
    tipo_id: int,
    data: TipoNominaUpdate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Actualizar un tipo de nómina. Solo ADMIN."""
    result = await db.execute(select(TipoNomina).where(TipoNomina.id == tipo_id))
    tipo = result.scalar_one_or_none()
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de nómina no encontrado",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "nombre" in update_data:
        nombre = (update_data["nombre"] or "").strip()
        if not nombre:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nombre es obligatorio",
            )
        await _validar_nombre_catalogo_unico(db, TipoNomina, nombre, excluir_id=tipo_id)
        update_data["nombre"] = nombre

    for field, value in update_data.items():
        setattr(tipo, field, value)

    await db.flush()
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_TIPO_NOMINA",
        entidad="tipos_nomina",
        entidad_id=tipo.id,
        detalle={"campos_actualizados": list(update_data.keys())},
        request=request,
    )

    await db.commit()
    await db.refresh(tipo)
    return tipo


@router.delete("/tipos-nomina/{tipo_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("10/minute")
async def delete_tipo_nomina(
    request: Request,
    tipo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Eliminar un tipo de nómina. Solo ADMIN."""
    result = await db.execute(select(TipoNomina).where(TipoNomina.id == tipo_id))
    tipo = result.scalar_one_or_none()
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de nómina no encontrado",
        )

    nombre = tipo.nombre
    await db.delete(tipo)
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_TIPO_NOMINA",
        entidad="tipos_nomina",
        entidad_id=tipo_id,
        detalle={"nombre": nombre},
        request=request,
    )
    await db.commit()


# ==================== CATÁLOGOS: TIPOS DE EMPLEADO ====================

@router.get("/tipos-empleado", response_model=List[TipoEmpleadoResponse])
@limiter.limit("60/minute")
async def list_tipos_empleado(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Listar todos los tipos de empleado (activos e inactivos). Solo ADMIN."""
    result = await db.execute(
        select(TipoEmpleado).order_by(TipoEmpleado.orden, TipoEmpleado.nombre)
    )
    return result.scalars().all()


@router.post(
    "/tipos-empleado",
    response_model=TipoEmpleadoResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("20/minute")
async def create_tipo_empleado(
    request: Request,
    data: TipoEmpleadoCreate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Crear un tipo de empleado. Solo ADMIN."""
    nombre = data.nombre.strip()
    if not nombre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre es obligatorio",
        )

    await _validar_nombre_catalogo_unico(db, TipoEmpleado, nombre)

    tipo = TipoEmpleado(nombre=nombre, activo=data.activo, orden=data.orden)
    db.add(tipo)
    await db.flush()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="CREATE_TIPO_EMPLEADO",
        entidad="tipos_empleado",
        entidad_id=tipo.id,
        detalle={"nombre": nombre},
        request=request,
    )

    await db.commit()
    await db.refresh(tipo)
    return tipo


@router.put("/tipos-empleado/{tipo_id}", response_model=TipoEmpleadoResponse)
@limiter.limit("20/minute")
async def update_tipo_empleado(
    request: Request,
    tipo_id: int,
    data: TipoEmpleadoUpdate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Actualizar un tipo de empleado. Solo ADMIN."""
    result = await db.execute(select(TipoEmpleado).where(TipoEmpleado.id == tipo_id))
    tipo = result.scalar_one_or_none()
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de empleado no encontrado",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "nombre" in update_data:
        nombre = (update_data["nombre"] or "").strip()
        if not nombre:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nombre es obligatorio",
            )
        await _validar_nombre_catalogo_unico(db, TipoEmpleado, nombre, excluir_id=tipo_id)
        update_data["nombre"] = nombre

    for field, value in update_data.items():
        setattr(tipo, field, value)

    await db.flush()
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_TIPO_EMPLEADO",
        entidad="tipos_empleado",
        entidad_id=tipo.id,
        detalle={"campos_actualizados": list(update_data.keys())},
        request=request,
    )

    await db.commit()
    await db.refresh(tipo)
    return tipo


@router.delete("/tipos-empleado/{tipo_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("10/minute")
async def delete_tipo_empleado(
    request: Request,
    tipo_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Eliminar un tipo de empleado. Solo ADMIN."""
    result = await db.execute(select(TipoEmpleado).where(TipoEmpleado.id == tipo_id))
    tipo = result.scalar_one_or_none()
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de empleado no encontrado",
        )

    nombre = tipo.nombre
    await db.delete(tipo)
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_TIPO_EMPLEADO",
        entidad="tipos_empleado",
        entidad_id=tipo_id,
        detalle={"nombre": nombre},
        request=request,
    )
    await db.commit()


# ==================== CONFIGURACIÓN ====================

def _construir_respuesta_configuracion(valores: dict) -> ConfiguracionResponse:
    logo_path = valores.get(CLAVE_LOGO_PATH)
    return ConfiguracionResponse(
        logo_path=logo_path,
        logo_url=normalizar_logo_url(logo_path),
        institucion=valores[CLAVE_INSTITUCION],
        nombre_sistema=valores[CLAVE_NOMBRE_SISTEMA],
    )


@router.get("/configuracion", response_model=ConfiguracionResponse)
@limiter.limit("60/minute")
async def get_configuracion_admin(
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Obtener la configuración del sistema. Solo ADMIN."""
    valores = await obtener_configuracion(db)
    return _construir_respuesta_configuracion(valores)


@router.put("/configuracion", response_model=ConfiguracionResponse)
@limiter.limit("20/minute")
async def update_configuracion_admin(
    request: Request,
    data: ConfiguracionUpdate,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Actualizar la configuración del sistema. Solo ADMIN.

    Acepta las claves logo_path, institucion y nombre_sistema.
    Para eliminar el logo configurado envíe logo_path como null.
    """
    cambios = data.model_dump(exclude_unset=True)

    for clave in (CLAVE_INSTITUCION, CLAVE_NOMBRE_SISTEMA):
        if clave in cambios:
            valor = (cambios[clave] or "").strip()
            if not valor:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El campo '{clave}' no puede estar vacío",
                )
            cambios[clave] = valor

    if CLAVE_LOGO_PATH in cambios:
        valor = (cambios[CLAVE_LOGO_PATH] or "").strip() or None
        if valor and not (
            valor.startswith("/storage/")
            or valor.startswith("http://")
            or valor.startswith("https://")
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="logo_path debe ser una ruta /storage/... o una URL http(s)",
            )
        cambios[CLAVE_LOGO_PATH] = valor

    valores = await actualizar_configuracion(db, cambios)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_CONFIGURACION",
        entidad="configuracion",
        detalle={"claves_actualizadas": sorted(cambios.keys())},
        request=request,
    )

    await db.commit()
    return _construir_respuesta_configuracion(valores)


def _detectar_formato_imagen(contenido: bytes) -> Optional[str]:
    """Detectar PNG/JPEG/SVG por firma de bytes (no confiar en el nombre)."""
    if contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if contenido.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if b"<svg" in contenido[:2048].lower():
        return "svg"
    return None


@router.post("/configuracion/logo", response_model=LogoUploadResponse)
@limiter.limit("10/minute")
async def upload_configuracion_logo(
    request: Request,
    file: UploadFile = File(...),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    """Subir el logo institucional. Solo ADMIN.

    Acepta PNG, JPG/JPEG y SVG. Guarda el archivo en storage/logos con un
    nombre único y actualiza la configuración logo_path.
    """
    tipos_declarados = {
        "image/png": "png",
        "image/jpeg": "jpeg",
        "image/jpg": "jpeg",
        "image/svg+xml": "svg",
    }
    extensiones_declaradas = {
        ".png": "png",
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".svg": "svg",
    }
    content_type = (file.content_type or "").lower()
    extension_archivo = Path(file.filename or "").suffix.lower()
    formato_declarado = tipos_declarados.get(content_type) or extensiones_declaradas.get(extension_archivo)
    if formato_declarado is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato no válido. Se permiten PNG, JPG, JPEG o SVG",
        )

    contenido = await file.read()
    if not contenido:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo está vacío",
        )
    if len(contenido) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"El archivo supera el límite de {settings.MAX_UPLOAD_SIZE // (1024 * 1024)} MB",
        )

    formato = _detectar_formato_imagen(contenido)
    if formato is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El contenido del archivo no corresponde a una imagen PNG, JPG/JPEG o SVG válida",
        )

    extension = {"png": ".png", "jpeg": ".jpg", "svg": ".svg"}[formato]
    logos_dir = Path("storage/logos")
    logos_dir.mkdir(parents=True, exist_ok=True)

    nombre_archivo = f"{uuid4().hex}{extension}"
    ruta_archivo = logos_dir / nombre_archivo
    try:
        ruta_archivo.write_bytes(contenido)
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"No se pudo guardar el logo: {exc}",
        )

    logo_url = f"/storage/logos/{nombre_archivo}"
    await actualizar_configuracion(db, {CLAVE_LOGO_PATH: logo_url})

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_CONFIGURACION_LOGO",
        entidad="configuracion",
        detalle={"logo_path": logo_url, "formato": formato},
        request=request,
    )

    await db.commit()
    return LogoUploadResponse(logo_url=logo_url)