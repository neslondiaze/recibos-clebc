"""
Endpoints de Gestión de Cargas Masivas.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import datetime, date
import json

import os
from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.core.rate_limit import limiter
from app.models.usuario import Usuario, RolUsuario
from app.models.carga import CargaMasiva, EstadoCarga
from app.models.empleado import Empleado
from app.models.periodo import Periodo
from app.models.concepto import Concepto, TipoConcepto
from app.models.recibo import Recibo, ReciboDetalle, EstadoRecibo
from app.schemas.carga import (
    CargaMasivaResponse,
    CargaMasivaDetalle,
    CargaErrorDetalle,
)
from app.services.auditoria import registrar_auditoria
from app.services.recibos_parser import (
    ConceptoXLSX,
    ReciboXLSX,
    dividir_nombre,
    normalizar_concepto,
    parsear_recibos_xlsx,
    DatosMaestroEmpleado,
)


router = APIRouter()


# ==================== PERSISTENCIA DEL PARSER DE RECIBOS ====================
# El parseo puro vive en app/services/recibos_parser.py; aquí se orquesta la
# escritura en BD (upserts) con un savepoint por hoja.

_DEPARTAMENTO_DEFAULT = "DIRECCIÓN DE TALENTO HUMANO"
_INSTITUCION_DEFAULT = "CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES"


@dataclass
class _EstadoProcesamiento:
    """Contadores y advertencias acumuladas durante el procesamiento."""

    empleados_creados: int = 0
    empleados_actualizados: int = 0
    periodos_creados: int = 0
    recibos_creados: int = 0
    recibos_duplicados: int = 0
    contador_auto: int = 0
    advertencias: List[dict] = field(default_factory=list)


def _entrada_error(fila: int, hoja: str, mensaje: str) -> dict:
    """Entrada JSON compatible con CargaErrorDetalle."""
    return {"fila": fila, "campo": "hoja", "valor": hoja, "error": mensaje}


async def _cargar_catalogo(db: AsyncSession) -> Dict:
    """Catálogo de conceptos indexado por nombre/código normalizados."""
    result = await db.execute(select(Concepto))
    por_nombre: Dict[str, Concepto] = {}
    por_codigo: Dict[str, Concepto] = {}
    max_auto = 0
    for concepto in result.scalars():
        por_nombre[normalizar_concepto(concepto.nombre)] = concepto
        por_codigo[normalizar_concepto(concepto.codigo)] = concepto
        if concepto.codigo.startswith("AUTO_"):
            try:
                max_auto = max(max_auto, int(concepto.codigo.split("_", 1)[1]))
            except ValueError:
                pass
    return {"por_nombre": por_nombre, "por_codigo": por_codigo, "max_auto": max_auto}


async def _resolver_concepto(
    db: AsyncSession,
    concepto_xlsx: ConceptoXLSX,
    catalogo: Dict,
    estado: _EstadoProcesamiento,
    hoja: str,
    nuevos: Dict[str, Concepto],
) -> Concepto:
    """Buscar el concepto en el catálogo; si no existe, crearlo AUTO_<n>.

    `nuevos` es el overlay de conceptos creados en la hoja actual: se fusiona
    con el catálogo global solo si la hoja completa tiene éxito.
    """
    normalizado = concepto_xlsx.nombre_normalizado
    concepto = nuevos.get(normalizado) or catalogo["por_nombre"].get(normalizado)
    if concepto is None:
        concepto = catalogo["por_codigo"].get(normalizado)
    if concepto is None:
        estado.contador_auto += 1
        tipo = TipoConcepto.ASIGNACION if concepto_xlsx.tipo == "ASIGNACION" else TipoConcepto.DEDUCCION
        concepto = Concepto(
            codigo=f"AUTO_{estado.contador_auto}",
            nombre=concepto_xlsx.nombre_original,
            tipo=tipo,
            es_fijo=False,
            valor_por_defecto=concepto_xlsx.valor,
            orden=0,
        )
        db.add(concepto)
        await db.flush()  # necesita id para el detalle
        nuevos[normalizado] = concepto
        estado.advertencias.append(_entrada_error(
            0, hoja,
            f"Concepto '{concepto_xlsx.nombre_original}' no está en el catálogo; "
            f"creado automáticamente con código {concepto.codigo}"
        ))
    return concepto


async def _procesar_hoja(
    db: AsyncSession,
    recibo_xlsx: ReciboXLSX,
    catalogo: Dict,
    estado: _EstadoProcesamiento,
    usuario_id: Optional[int],
    vistos: Dict[str, str],
) -> tuple[Dict[str, Concepto], Dict[str, str]]:
    """Persistir una hoja parseada: conceptos, empleado, período, recibo y detalles.

    Se ejecuta dentro de un savepoint (`db.begin_nested`) desde `procesar_carga`;
    cualquier excepción revierte la hoja completa sin afectar las demás.
    `vistos` registra las cédulas ya contadas en ESTA carga: cada empleado se
    cuenta una sola vez (creado o actualizado), en la primera hoja donde
    aparece; las hojas siguientes refrescan sus datos sin volver a contar.
    Retorna (overlay de conceptos nuevos creados, cédulas contadas por esta
    hoja); el llamador fusiona ambos solo si la hoja fue persistida.
    """
    hoja = recibo_xlsx.hoja
    nuevos: Dict[str, Concepto] = {}
    vistos_hoja: Dict[str, str] = {}

    # --- Conceptos: resolver o crear AUTO_<n> ---
    pares_concepto: List[tuple[Concepto, float]] = []
    for concepto_xlsx in recibo_xlsx.conceptos:
        concepto = await _resolver_concepto(db, concepto_xlsx, catalogo, estado, hoja, nuevos)
        pares_concepto.append((concepto, concepto_xlsx.valor))

    # --- Empleado: upsert por cédula ---
    nombres, apellidos = dividir_nombre(recibo_xlsx.nombre_completo)
    result = await db.execute(select(Empleado).where(Empleado.cedula == recibo_xlsx.cedula))
    empleado = result.scalar_one_or_none()
    
    # fecha_ingreso: prioridad 1 = hoja individual/DATOS (ya resuelto en parser),
    # prioridad 2 = periodo_inicio, prioridad 3 = default histórico
    fecha_ingreso = recibo_xlsx.fecha_ingreso or recibo_xlsx.periodo_inicio or date(1900, 1, 1)
    
    # tipo_empleado: derivado de DATOS (columna E "Tipo de nómina") via parser
    tipo_empleado = recibo_xlsx.tipo_empleado or "FIJO"
    
    if empleado is None:
        empleado = Empleado(
            cedula=recibo_xlsx.cedula,
            nombres=nombres,
            apellidos=apellidos,
            tipo_nomina=recibo_xlsx.tipo_nomina,
            tipo_empleado=tipo_empleado,
            fecha_ingreso=fecha_ingreso,
            departamento=recibo_xlsx.departamento or _DEPARTAMENTO_DEFAULT,
            institucion=recibo_xlsx.institucion or _INSTITUCION_DEFAULT,
            activo=True,
        )
        db.add(empleado)
        await db.flush()
        if recibo_xlsx.cedula not in vistos and recibo_xlsx.cedula not in vistos_hoja:
            vistos_hoja[recibo_xlsx.cedula] = "creado"
            estado.empleados_creados += 1
    else:
        empleado.nombres = nombres
        empleado.apellidos = apellidos
        empleado.tipo_nomina = recibo_xlsx.tipo_nomina
        empleado.tipo_empleado = tipo_empleado
        empleado.fecha_ingreso = fecha_ingreso
        if recibo_xlsx.departamento:
            empleado.departamento = recibo_xlsx.departamento
        if recibo_xlsx.institucion:
            empleado.institucion = recibo_xlsx.institucion
        if recibo_xlsx.cedula not in vistos and recibo_xlsx.cedula not in vistos_hoja:
            vistos_hoja[recibo_xlsx.cedula] = "actualizado"
            estado.empleados_actualizados += 1

    # Actualizar sueldo/primas del empleado SOLO si vienen explícitamente en DATOS (parser)
    # NO calcular ni inferir desde conceptos del recibo
    if recibo_xlsx.sueldo_base is not None:
        empleado.sueldo_base = float(recibo_xlsx.sueldo_base)
    if recibo_xlsx.prima_profesionalizacion is not None:
        empleado.prima_profesionalizacion = float(recibo_xlsx.prima_profesionalizacion)
    if recibo_xlsx.prima_antiguedad is not None:
        empleado.prima_antiguedad = float(recibo_xlsx.prima_antiguedad)
    if recibo_xlsx.prima_hijo is not None:
        empleado.prima_hijo = float(recibo_xlsx.prima_hijo)

    # --- Período: get_or_create por (anio, mes, quincena) ---
    anio = recibo_xlsx.periodo_inicio.year
    mes = recibo_xlsx.periodo_inicio.month
    quincena = 1 if recibo_xlsx.periodo_inicio.day <= 15 else 2
    result = await db.execute(
        select(Periodo).where(
            Periodo.anio == anio,
            Periodo.mes == mes,
            Periodo.quincena == quincena,
        )
    )
    periodo = result.scalar_one_or_none()
    if periodo is None:
        periodo = Periodo(
            anio=anio,
            mes=mes,
            quincena=quincena,
            fecha_inicio=recibo_xlsx.periodo_inicio,
            fecha_fin=recibo_xlsx.periodo_fin,
        )
        db.add(periodo)
        await db.flush()
        estado.periodos_creados += 1
    elif (
        periodo.fecha_inicio != recibo_xlsx.periodo_inicio
        or periodo.fecha_fin != recibo_xlsx.periodo_fin
    ):
        # Se conservan las fechas existentes y se deja constancia.
        estado.advertencias.append(_entrada_error(
            0, hoja,
            f"El período {anio}-{mes:02d} Q{quincena} ya existía con fechas "
            f"{periodo.fecha_inicio} → {periodo.fecha_fin}; se conservaron las existentes "
            f"(el archivo indica {recibo_xlsx.periodo_inicio} → {recibo_xlsx.periodo_fin})"
        ))

    # --- Recibo: único por (empleado, período); duplicado se omite ---
    result = await db.execute(
        select(Recibo).where(
            Recibo.empleado_id == empleado.id,
            Recibo.periodo_id == periodo.id,
        )
    )
    if result.scalar_one_or_none() is not None:
        estado.recibos_duplicados += 1
        estado.advertencias.append(_entrada_error(
            0, hoja,
            f"Recibo duplicado para cédula {recibo_xlsx.cedula} en el período "
            f"{anio}-{mes:02d} Q{quincena}; no se creó (ya existía)"
        ))
        return nuevos, vistos_hoja

    recibo = Recibo(
        empleado_id=empleado.id,
        periodo_id=periodo.id,
        fecha_emision=recibo_xlsx.fecha_emision,
        total_asignaciones=recibo_xlsx.total_asignaciones,
        total_deducciones=recibo_xlsx.total_deducciones,
        neto_a_cobrar=recibo_xlsx.neto,
        estado=EstadoRecibo.GENERADO,
        generado_por=usuario_id,
    )
    db.add(recibo)
    await db.flush()
    for orden, (concepto, valor) in enumerate(pares_concepto, start=1):
        db.add(ReciboDetalle(
            recibo_id=recibo.id,
            concepto_id=concepto.id,
            valor=valor,
            orden=orden,
        ))
    await db.flush()
    estado.recibos_creados += 1
    return nuevos, vistos_hoja


@router.get("/plantilla", include_in_schema=False)
async def download_plantilla():
    """Descargar plantilla de recibos de nómina."""
    from fastapi.responses import FileResponse
    
    # Ruta absoluta al archivo de plantilla (dentro del contenedor Docker)
    template_path = '/app/assets/RECIBOS.xlsx'
    
    import os
    if os.path.exists(template_path):
        return FileResponse(
            path=template_path,
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            filename='plantilla_recibos.xlsx'
        )
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Plantilla no encontrada"
    )


@router.get("", response_model=List[CargaMasivaResponse])
@limiter.limit("60/minute")
async def list_cargas(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    estado: Optional[EstadoCarga] = Query(None),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Listar cargas masivas con paginación y filtros.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    query = select(CargaMasiva).order_by(CargaMasiva.creado_en.desc())

    if estado:
        query = query.where(CargaMasiva.estado == estado)

    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    cargas = result.scalars().all()

    return cargas


@router.get("/{carga_id}", response_model=CargaMasivaDetalle)
@limiter.limit("60/minute")
async def get_carga(
    request: Request,
    carga_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de una carga masiva con errores.
    
    Rate limit: 60 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(select(CargaMasiva).where(CargaMasiva.id == carga_id))
    carga = result.scalar_one_or_none()

    if not carga:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga masiva no encontrada"
        )

    errores = None
    if carga.detalles_errores:
        try:
            errores_data = json.loads(carga.detalles_errores)
            errores = [CargaErrorDetalle(**e) for e in errores_data]
        except (json.JSONDecodeError, TypeError):
            errores = []

    return CargaMasivaDetalle(
        id=carga.id,
        archivo_original=carga.archivo_original,
        tipo_archivo=carga.tipo_archivo,
        registros_procesados=carga.registros_procesados,
        registros_exitosos=carga.registros_exitosos,
        registros_con_error=carga.registros_con_error,
        estado=carga.estado,
        subido_por=carga.subido_por,
        creado_en=carga.creado_en,
        finalizado_en=carga.finalizado_en,
        detalles_errores=errores
    )


def _detectar_tipo_archivo(filename: str) -> str:
    """Detectar tipo de archivo por extensión."""
    if not filename:
        return "CSV"
    ext = filename.lower().split('.')[-1]
    if ext in ['xlsx', 'xls']:
        return "XLSX"
    elif ext == 'pdf':
        return "PDF"
    return "CSV"


@router.post("/upload", response_model=CargaMasivaResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def upload_carga(
    request: Request,
    archivo: UploadFile = File(...),
    tipo_archivo: str = Form(None),  # Auto-detectar si no se proporciona
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Subir archivo para carga masiva.
    
    Rate limit: 10 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    # Auto-detectar tipo de archivo si no se proporciona
    if tipo_archivo is None:
        tipo_archivo = _detectar_tipo_archivo(archivo.filename or "")
    
    # Validar tipo de archivo
    if tipo_archivo not in ["CSV", "XLSX", "PDF"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tipo de archivo no soportado. Use CSV, XLSX o PDF"
        )

    # Ruta donde guardar archivos subidos
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    
    # Guardar archivo físicamente
    file_path = os.path.join(upload_dir, archivo.filename or "archivo_sin_nombre")
    with open(file_path, "wb") as f:
        contenido = await archivo.read()  # type: ignore
        f.write(contenido)
    
    # Crear registro de carga
    carga = CargaMasiva(
        archivo_original=archivo.filename or "archivo_sin_nombre",
        tipo_archivo=tipo_archivo,
        estado=EstadoCarga.PENDIENTE,
        subido_por=current_user.id,
        # Almacenar path relativo para acceso posterior
        # (se podría adicionar un campo en el modelo si es necesario)
    )
    db.add(carga)
    await db.commit()
    await db.refresh(carga)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPLOAD_CARGA_MASIVA",
        entidad="cargas_masivas",
        entidad_id=carga.id,
        detalle={"archivo": archivo.filename, "tipo": tipo_archivo},
        request=request
    )

    return carga


@router.post("/{carga_id}/procesar", response_model=CargaMasivaResponse)
@limiter.limit("5/minute")
async def procesar_carga(
    request: Request,
    carga_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Procesar una carga masiva pendiente.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN, RRHH
    """
    result = await db.execute(select(CargaMasiva).where(CargaMasiva.id == carga_id))
    carga = result.scalar_one_or_none()

    if not carga:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga masiva no encontrada"
        )

    if carga.estado != EstadoCarga.PENDIENTE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La carga no está en estado pendiente (actual: {carga.estado.value})"
        )

    # Marcar como procesando
    carga.estado = EstadoCarga.PROCESANDO
    await db.commit()

    # Procesar archivo .xlsx con el parser de recibos
    # Ruta donde se guardan los archivos subidos
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, carga.archivo_original)

    # Asegurar que el archivo existe en el directorio de uploads
    if not os.path.exists(file_path):
        # Copiar la plantilla RECIBOS.xlsx si no existe
        template_path = '/app/assets/RECIBOS.xlsx'
        if os.path.exists(template_path):
            import shutil
            shutil.copy(template_path, file_path)
        else:
            raise FileNotFoundError("Plantilla RECIBOS.xlsx no encontrada")

    # Leer el archivo a procesar
    with open(file_path, "rb") as read_f:
        contenido = read_f.read()

    # Parsear el libro completo (una hoja = un recibo). Los errores de lectura
    # global (archivo corrupto) sí abortan la carga; los de hoja individual no.
    try:
        resultado = parsear_recibos_xlsx(contenido)
    except Exception as e:
        carga.estado = EstadoCarga.FALLIDO
        carga.finalizado_en = datetime.utcnow()
        await db.commit()
        await registrar_auditoria(
            db=db,
            usuario_id=current_user.id,
            accion="PROCESAR_CARGA_MASIVA_ERROR",
            entidad="cargas_masivas",
            entidad_id=carga.id,
            detalle={"error": str(e)},
            request=request
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error leyendo el archivo XLSX: {str(e)}"
        )

    catalogo = await _cargar_catalogo(db)
    estado = _EstadoProcesamiento(contador_auto=catalogo["max_auto"])
    detalles_errores: List[dict] = []
    hojas_fallidas = 0

    # Una transacción (savepoint) por hoja: si una hoja falla, se revierte
    # únicamente esa hoja y el resto continúa.
    vistos: Dict[str, str] = {}  # cédulas ya contadas en esta carga (1.er avistamiento)
    for recibo_xlsx in resultado.recibos:
        estado_hoja = _EstadoProcesamiento(contador_auto=estado.contador_auto)
        try:
            async with db.begin_nested():
                nuevos, vistos_hoja = await _procesar_hoja(
                    db, recibo_xlsx, catalogo, estado_hoja, current_user.id, vistos
                )
        except Exception as e:
            hojas_fallidas += 1
            detalles_errores.append(_entrada_error(0, recibo_xlsx.hoja, f"Error al procesar la hoja: {e}"))
            continue
        # Hoja persistida: consolidar métricas y advertencias.
        vistos.update(vistos_hoja)
        estado.empleados_creados += estado_hoja.empleados_creados
        estado.empleados_actualizados += estado_hoja.empleados_actualizados
        estado.periodos_creados += estado_hoja.periodos_creados
        estado.recibos_creados += estado_hoja.recibos_creados
        estado.recibos_duplicados += estado_hoja.recibos_duplicados
        estado.contador_auto = estado_hoja.contador_auto
        catalogo["por_nombre"].update(nuevos)
        catalogo["por_codigo"].update(
            {normalizar_concepto(c.codigo): c for c in nuevos.values()}
        )
        detalles_errores.extend(estado_hoja.advertencias)

    # Hojas con datos que no pudieron parsearse.
    for error_parseo in resultado.errores:
        hojas_fallidas += 1
        detalles_errores.append(_entrada_error(0, error_parseo.hoja, error_parseo.mensaje))

    # Hojas vacías: informativo, no cuentan como error.
    for hoja_omitida in resultado.hojas_omitidas:
        detalles_errores.append(_entrada_error(0, hoja_omitida, "Hoja vacía (sin nombre ni cédula); omitida"))

    # Actualizar estado de carga:
    #   registros_procesados = hojas con datos intentadas
    #   registros_exitosos   = recibos creados
    #   registros_con_error  = hojas fallidas + recibos duplicados
    carga.registros_procesados = len(resultado.recibos) + len(resultado.errores)
    carga.registros_exitosos = estado.recibos_creados
    carga.registros_con_error = hojas_fallidas + estado.recibos_duplicados
    carga.estado = (
        EstadoCarga.COMPLETADO
        if (estado.recibos_creados + estado.recibos_duplicados) > 0
        else EstadoCarga.FALLIDO
    )
    carga.finalizado_en = datetime.utcnow()
    if detalles_errores:
        carga.detalles_errores = json.dumps(detalles_errores, ensure_ascii=False)
    await db.commit()
    await db.refresh(carga)

    # Métricas extendidas como atributos transitorios del ORM (no son columnas);
    # CargaMasivaResponse, con from_attributes, las toma al serializar.
    carga.empleados_creados = estado.empleados_creados
    carga.empleados_actualizados = estado.empleados_actualizados
    carga.periodos_creados = estado.periodos_creados
    carga.recibos_creados = estado.recibos_creados
    carga.recibos_duplicados = estado.recibos_duplicados

    # Registrar auditoría
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="PROCESAR_CARGA_MASIVA",
        entidad="cargas_masivas",
        entidad_id=carga.id,
        detalle={
            "resultado": carga.estado.value,
            "registros_procesados": carga.registros_procesados,
            "registros_exitosos": carga.registros_exitosos,
            "registros_con_error": carga.registros_con_error,
            "empleados_creados": estado.empleados_creados,
            "empleados_actualizados": estado.empleados_actualizados,
            "periodos_creados": estado.periodos_creados,
            "recibos_creados": estado.recibos_creados,
            "recibos_duplicados": estado.recibos_duplicados,
        },
        request=request
    )

    return carga


@router.delete("/{carga_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
async def delete_carga(
    request: Request,
    carga_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Eliminar carga masiva. Solo ADMIN.
    
    Rate limit: 5 requests/minute per IP
    Roles: ADMIN
    """
    result = await db.execute(select(CargaMasiva).where(CargaMasiva.id == carga_id))
    carga = result.scalar_one_or_none()

    if not carga:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga masiva no encontrada"
        )

    await db.delete(carga)
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_CARGA_MASIVA",
        entidad="cargas_masivas",
        entidad_id=carga_id,
        detalle={"archivo": carga.archivo_original},
        request=request
    )