"""
Endpoints de Gestión de Empleados.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.v1.auth import get_current_user, require_roles
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.tipo_nomina import TipoNomina
from app.models.tipo_empleado import TipoEmpleado
from app.schemas.empleado import (
    EmpleadoCreate,
    EmpleadoUpdate,
    EmpleadoResponse,
    EmpleadoList,
    EmpleadoImportRow,
    EmpleadoImportResult,
)
from fastapi import UploadFile, File
from app.services.auditoria import registrar_auditoria


router = APIRouter()


@router.get("", response_model=List[EmpleadoList])
async def list_empleados(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None, description="Buscar por nombre, apellido o cédula"),
    tipo_nomina: Optional[str] = Query(None),
    activo: Optional[bool] = Query(None),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Listar empleados con paginación y filtros."""
    query = select(Empleado)

    # Filtros
    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Empleado.nombres.ilike(search_term),
                Empleado.apellidos.ilike(search_term),
                Empleado.cedula.ilike(search_term),
            )
        )
    if tipo_nomina:
        query = query.where(Empleado.tipo_nomina == tipo_nomina)
    if activo is not None:
        query = query.where(Empleado.activo == activo)

    # Orden y paginación
    query = query.order_by(Empleado.apellidos, Empleado.nombres)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    empleados = result.scalars().all()

    # Construir respuesta con nombre_completo computado (Pydantic no invoca @property en ORM)
    return [
        EmpleadoList(
            id=emp.id,
            cedula=emp.cedula,
            nombres=emp.nombres,
            apellidos=emp.apellidos,
            tipo_nomina=emp.tipo_nomina,
            cargo=emp.cargo,
            activo=emp.activo,
            nombre_completo=emp.nombre_completo,
        )
        for emp in empleados
    ]


@router.get("/tipos-nomina", response_model=List[str])
async def get_tipos_nomina(
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener tipos de nómina activos desde el catálogo configurable."""
    result = await db.execute(
        select(TipoNomina.nombre)
        .where(TipoNomina.activo == True)
        .order_by(TipoNomina.orden, TipoNomina.nombre)
    )
    return [row[0] for row in result.all()]


@router.get("/tipos-empleado", response_model=List[str])
async def get_tipos_empleado(
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener tipos de empleado activos desde el catálogo configurable."""
    result = await db.execute(
        select(TipoEmpleado.nombre)
        .where(TipoEmpleado.activo == True)
        .order_by(TipoEmpleado.orden, TipoEmpleado.nombre)
    )
    return [row[0] for row in result.all()]


@router.get("/{empleado_id}", response_model=EmpleadoResponse)
async def get_empleado(
    empleado_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener detalle de un empleado."""
    result = await db.execute(
        select(Empleado).where(Empleado.id == empleado_id)
    )
    empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empleado no encontrado"
        )

    return empleado


@router.post("", response_model=EmpleadoResponse, status_code=status.HTTP_201_CREATED)
async def create_empleado(
    empleado_data: EmpleadoCreate,
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Crear nuevo empleado."""
    # Verificar cédula única
    result = await db.execute(select(Empleado).where(Empleado.cedula == empleado_data.cedula))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La cédula ya está registrada"
        )

    # Verificar si ya existe usuario con esa cédula
    result = await db.execute(select(Usuario).where(Usuario.cedula == empleado_data.cedula))
    user_exists = result.scalar_one_or_none()

    empleado = Empleado(**empleado_data.model_dump())
    db.add(empleado)
    await db.flush()

    # Si existe usuario con misma cédula, vincularlo
    if user_exists and not user_exists.empleado:
        user_exists.empleado_id = empleado.id
        empleado.usuario_id = user_exists.id

    await db.commit()
    await db.refresh(empleado)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="CREATE_EMPLEADO",
        entidad="empleados",
        entidad_id=empleado.id,
        detalle={"cedula": empleado.cedula, "nombre": empleado.nombre_completo},
        request=request
    )

    return empleado


@router.put("/{empleado_id}", response_model=EmpleadoResponse)
async def update_empleado(
    empleado_id: int,
    empleado_data: EmpleadoUpdate,
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Actualizar empleado."""
    result = await db.execute(select(Empleado).where(Empleado.id == empleado_id))
    empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empleado no encontrado"
        )

    # Verificar cédula única si se cambia
    if empleado_data.cedula and empleado_data.cedula != empleado.cedula:
        result = await db.execute(
            select(Empleado).where(Empleado.cedula == empleado_data.cedula)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cédula ya está registrada"
            )

    # Actualizar campos
    update_data = empleado_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(empleado, field, value)

    await db.commit()
    await db.refresh(empleado)

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="UPDATE_EMPLEADO",
        entidad="empleados",
        entidad_id=empleado.id,
        detalle=update_data,
        request=request
    )

    return empleado


@router.delete("/{empleado_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_empleado(
    empleado_id: int,
    request: Request,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    """Desactivar empleado (soft delete). Solo ADMIN."""
    result = await db.execute(select(Empleado).where(Empleado.id == empleado_id))
    empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empleado no encontrado"
        )

    empleado.activo = False
    await db.commit()

    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="DELETE_EMPLEADO",
        entidad="empleados",
        entidad_id=empleado.id,
        detalle={"cedula": empleado.cedula},
        request=request
    )


@router.post("/importar", response_model=List[EmpleadoImportResult])
async def importar_empleados(
    request: Request,
    archivo: UploadFile = File(...),
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Importar empleados masivamente desde archivo CSV o XLSX.
    
    Columnas requeridas: CEDULA, NOMBRE Y APELLIDOS, TIPO DE NOMINA, TIPO DE EMPLEADO
    Columnas opcionales: FECHA INGRESO, CARGO, SUELDO BASE, PRIMA PROFESIONALIZACION, 
    PRIMA ANTIGUEDAD, PRIMA HIJO
    """
    import io
    import csv
    import pandas as pd
    from datetime import datetime, date
    from decimal import Decimal
    
    contenido = await archivo.read()
    filename = archivo.filename or ""
    
    # Parsear archivo según extensión
    if filename.lower().endswith('.csv'):
        try:
            texto = contenido.decode('utf-8')
        except UnicodeDecodeError:
            texto = contenido.decode('latin-1')
        
        sniffer = csv.Sniffer()
        dialect = sniffer.sniff(texto[:1024])
        reader = csv.DictReader(io.StringIO(texto), dialect=dialect)
        filas = list(reader)
    elif filename.lower().endswith(('.xlsx', '.xls')):
        df = pd.read_excel(io.BytesIO(contenido), dtype=str)
        df.columns = [c.strip().upper().replace(' ', '_').replace('Á', 'A').replace('É', 'E').replace('Í', 'I').replace('Ó', 'O').replace('Ú', 'U').replace('Ñ', 'N') for c in df.columns]
        filas = df.to_dict('records')
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato no soportado. Use CSV o XLSX"
        )
    
    mapeo_columnas = {
        'CEDULA': 'cedula',
        'NOMBRE_Y_APELLIDOS': 'nombre_completo',
        'NOMBRE Y APELLIDOS': 'nombre_completo',
        'NOMBRE_APELLIDOS': 'nombre_completo',
        'TIPO_DE_NOMINA': 'tipo_nomina',
        'TIPO DE NOMINA': 'tipo_nomina',
        'TIPO_NOMINA': 'tipo_nomina',
        'TIPO_DE_EMPLEADO': 'tipo_empleado',
        'TIPO DE EMPLEADO': 'tipo_empleado',
        'TIPO_EMPLEADO': 'tipo_empleado',
        'FECHA_INGRESO': 'fecha_ingreso',
        'FECHA INGRESO': 'fecha_ingreso',
        'CARGO': 'cargo',
        'SUELDO_BASE': 'sueldo_base',
        'SUELDO BASE': 'sueldo_base',
        'PRIMA_PROFESIONALIZACION': 'prima_profesionalizacion',
        'PRIMA PROFESIONALIZACION': 'prima_profesionalizacion',
        'PRIMA_ANTIGUEDAD': 'prima_antiguedad',
        'PRIMA ANTIGUEDAD': 'prima_antiguedad',
        'PRIMA_HIJO': 'prima_hijo',
        'PRIMA HIJO': 'prima_hijo',
    }
    
    resultados = []
    
    for idx, fila_original in enumerate(filas, start=1):
        fila = {}
        for k, v in fila_original.items():
            if v is None or (isinstance(v, str) and not v.strip()):
                continue
            k_norm = str(k).strip().upper().replace(' ', '_').replace('Á', 'A').replace('É', 'E').replace('Í', 'I').replace('Ó', 'O').replace('Ú', 'U').replace('Ñ', 'N')
            fila[k_norm] = str(v).strip()
        
        fila_mapeada = {}
        for k_orig, v in fila.items():
            k_dest = mapeo_columnas.get(k_orig, k_orig.lower())
            fila_mapeada[k_dest] = v
        
        errores = []
        
        cedula = fila_mapeada.get('cedula')
        if not cedula:
            errores.append("CÉDULA requerida")
        elif not cedula.isdigit() or len(cedula) < 7 or len(cedula) > 10:
            errores.append(f"CÉDULA inválida: {cedula}")
        
        nombre_completo = fila_mapeada.get('nombre_completo')
        if not nombre_completo:
            errores.append("NOMBRE Y APELLIDOS requerido")
        
        tipo_nomina = fila_mapeada.get('tipo_nomina')
        if not tipo_nomina:
            errores.append("TIPO DE NÓMINA requerido")
        
        tipo_empleado_import = fila_mapeada.get('tipo_empleado', 'FIJO')
        
        # Mapear valores de importación a nombres reales de TipoEmpleado en BD
        mapeo_tipo_empleado = {
            'FIJO': 'FIJO',
            'EMPLEADOS FIJOS': 'FIJO',
            'OBRERO': 'OBRERO',
            'OBREROS': 'OBRERO',
            'OBREROS FIJOS': 'OBREROS FIJOS',
            'OBRERO JUBILADO': 'OBREROS JUBILADOS',
            'OBREROS JUBILADOS': 'OBREROS JUBILADOS',
            'JUBILADO': 'EMPLEADOS JUBILADOS',
            'EMPLEADOS JUBILADOS': 'EMPLEADOS JUBILADOS',
            'DIPUTADOS JUBILADOS': 'DIPUTADOS JUBILADOS',
            'PENSIONADO': 'PENSIONADOS',
            'PENSIONADOS': 'PENSIONADOS',
            'CONTRATADO': 'CONTRATADO',
            'CONTRATADOS': 'CONTRATADO',
        }
        
        tipo_empleado = mapeo_tipo_empleado.get(tipo_empleado_import.upper(), 'FIJO')
        
        nombres = ''
        apellidos = ''
        if nombre_completo:
            partes = nombre_completo.split()
            if len(partes) == 1:
                nombres = partes[0]
                apellidos = partes[0]
            else:
                apellidos = partes[-1]
                nombres = ' '.join(partes[:-1])
        
        if cedula:
            result = await db.execute(select(Empleado).where(Empleado.cedula == cedula))
            if result.scalar_one_or_none():
                errores.append(f"Cédula {cedula} ya registrada")
        
        if tipo_nomina:
            result = await db.execute(select(TipoNomina).where(TipoNomina.nombre == tipo_nomina, TipoNomina.activo == True))
            if not result.scalar_one_or_none():
                errores.append(f"Tipo nómina '{tipo_nomina}' no existe o inactivo")
        
        result = await db.execute(select(TipoEmpleado).where(TipoEmpleado.nombre == tipo_empleado, TipoEmpleado.activo == True))
        if not result.scalar_one_or_none():
            tipo_empleado = 'FIJO'
        
        fecha_ingreso = None
        fecha_str = fila_mapeada.get('fecha_ingreso')
        if fecha_str:
            for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d'):
                try:
                    fecha_ingreso = datetime.strptime(fecha_str, fmt).date()
                    break
                except ValueError:
                    continue
            if fecha_ingreso is None:
                errores.append(f"Formato fecha inválido: {fecha_str}")
        
        def parse_decimal(val: Optional[str]) -> Optional[Decimal]:
            if not val:
                return None
            try:
                return Decimal(val.replace(',', '.'))
            except:
                return None
        
        sueldo_base = parse_decimal(fila_mapeada.get('sueldo_base'))
        prima_prof = parse_decimal(fila_mapeada.get('prima_profesionalizacion'))
        prima_ant = parse_decimal(fila_mapeada.get('prima_antiguedad'))
        prima_hijo = parse_decimal(fila_mapeada.get('prima_hijo'))
        
        cargo = fila_mapeada.get('cargo')
        
        resultado = EmpleadoImportResult(row=idx, success=False, errors=errores)
        
        if not errores:
            try:
                result = await db.execute(select(Empleado).where(Empleado.cedula == cedula))
                empleado = result.scalar_one_or_none()
                
                if empleado:
                    empleado.nombres = nombres
                    empleado.apellidos = apellidos
                    empleado.tipo_nomina = tipo_nomina
                    empleado.tipo_empleado = tipo_empleado
                    if fecha_ingreso:
                        empleado.fecha_ingreso = fecha_ingreso
                    if cargo:
                        empleado.cargo = cargo
                    if sueldo_base is not None:
                        empleado.sueldo_base = float(sueldo_base)
                    if prima_prof is not None:
                        empleado.prima_profesionalizacion = float(prima_prof)
                    if prima_ant is not None:
                        empleado.prima_antiguedad = float(prima_ant)
                    if prima_hijo is not None:
                        empleado.prima_hijo = float(prima_hijo)
                    resultado.success = True
                    resultado.empleado_id = empleado.id
                else:
                    nuevo = Empleado(
                        cedula=cedula,
                        nombres=nombres,
                        apellidos=apellidos,
                        tipo_nomina=tipo_nomina,
                        tipo_empleado=tipo_empleado,
                        fecha_ingreso=fecha_ingreso or date.today(),
                        cargo=cargo,
                        sueldo_base=float(sueldo_base) if sueldo_base else 0,
                        prima_profesionalizacion=float(prima_prof) if prima_prof else 0,
                        prima_antiguedad=float(prima_ant) if prima_ant else 0,
                        prima_hijo=float(prima_hijo) if prima_hijo else 0,
                    )
                    db.add(nuevo)
                    await db.flush()
                    resultado.success = True
                    resultado.empleado_id = nuevo.id
                
                await db.commit()
                
            except Exception as e:
                await db.rollback()
                resultado.success = False
                resultado.errors.append(str(e))
        
        resultados.append(resultado)
    
    await registrar_auditoria(
        db=db,
        usuario_id=current_user.id,
        accion="IMPORTAR_EMPLEADOS",
        entidad="empleados",
        detalle={"total_filas": len(filas), "exitosos": sum(1 for r in resultados if r.success), "errores": sum(1 for r in resultados if not r.success)},
        request=request
    )
    
    return resultados


@router.get("/{empleado_id}/recibos", response_model=List[dict])
async def get_empleado_recibos(
    empleado_id: int,
    current_user: Usuario = Depends(require_roles(RolUsuario.ADMIN, RolUsuario.RRHH)),
    db: AsyncSession = Depends(get_db)
):
    """Obtener historial de recibos de un empleado."""
    result = await db.execute(select(Empleado).where(Empleado.id == empleado_id))
    empleado = result.scalar_one_or_none()

    if not empleado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empleado no encontrado"
        )

    # Cargar recibos con período
    from app.models.recibo import Recibo
    from app.models.periodo import Periodo

    result = await db.execute(
        select(Recibo, Periodo)
        .join(Periodo, Recibo.periodo_id == Periodo.id)
        .where(Recibo.empleado_id == empleado_id)
        .order_by(Periodo.anio.desc(), Periodo.mes.desc(), Periodo.quincena.desc())
    )

    recibos = []
    for recibo, periodo in result.all():
        recibos.append({
            "id": recibo.id,
            "periodo": periodo.nombre,
            "fecha_emision": recibo.fecha_emision,
            "neto_a_cobrar": float(recibo.neto_a_cobrar),
            "estado": recibo.estado.value,
            "archivo_pdf_path": recibo.archivo_pdf_path,
        })

    return recibos