"""
Servicio de Empleados - Lógica de negocio completa.
Solo persistencia de datos crudos (raw data), SIN cálculos automáticos.
"""
from datetime import date, datetime
from typing import Optional, List, Tuple, Dict, Any
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload
import pandas as pd
from rapidfuzz import fuzz, process

from app.models.empleado import Empleado
from app.models.usuario import Usuario
from app.models.recibo import Recibo
from app.models.concepto import Concepto, TipoConcepto
from app.models.auditoria import AuditoriaLog
from app.schemas.empleado import (
    EmpleadoCreate,
    EmpleadoUpdate,
    EmpleadoImportRow,
    EmpleadoImportResult,
)
from app.services.auditoria import registrar_auditoria


class EmpleadoService:
    """Servicio para gestión completa de empleados - SOLO persistencia cruda."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ==================== VALIDACIONES ====================

    async def validar_cedula_unica(self, cedula: str, exclude_id: Optional[int] = None) -> bool:
        """Verificar que la cédula sea única."""
        query = select(Empleado).where(Empleado.cedula == cedula)
        if exclude_id:
            query = query.where(Empleado.id != exclude_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none() is None

    async def validar_fechas_coherentes(self, fecha_ingreso: date) -> Tuple[bool, str]:
        """Validar que la fecha de ingreso sea coherente (no futura, no muy antigua)."""
        hoy = date.today()
        if fecha_ingreso > hoy:
            return False, "La fecha de ingreso no puede ser futura"
        if fecha_ingreso < date(1980, 1, 1):
            return False, "La fecha de ingreso parece demasiado antigua (antes de 1980)"
        return True, ""

    async def validar_sueldos_no_negativos(self, data: dict) -> Tuple[bool, List[str]]:
        """Validar que todos los sueldos y primas sean >= 0."""
        errores = []
        campos_numericos = [
            "sueldo_base",
            "prima_profesionalizacion",
            "prima_antiguedad",
            "prima_hijo",
        ]
        for campo in campos_numericos:
            valor = data.get(campo, 0)
            if valor is not None and Decimal(str(valor)) < 0:
                errores.append(f"{campo} no puede ser negativo")
        return len(errores) == 0, errores

    # ==================== CRUD BÁSICO ====================

    async def crear(self, data: EmpleadoCreate, usuario_id: Optional[int] = None) -> Empleado:
        """Crear empleado con validaciones completas. NO calcula primas."""
        # Validaciones
        if not await self.validar_cedula_unica(data.cedula):
            raise ValueError(f"Cédula {data.cedula} ya registrada")

        valido, msg = await self.validar_fechas_coherentes(data.fecha_ingreso)
        if not valido:
            raise ValueError(msg)

        valido, errores = await self.validar_sueldos_no_negativos(data.model_dump())
        if not valido:
            raise ValueError("; ".join(errores))

        # Guardar primas tal cual vienen (o 0/None si no vienen)
        empleado = Empleado(
            **data.model_dump(),
        )

        self.db.add(empleado)
        await self.db.flush()

        await registrar_auditoria(
            self.db,
            accion="CREATE",
            entidad="empleados",
            entidad_id=empleado.id,
            usuario_id=usuario_id,
            detalle={"cedula": empleado.cedula, "nombre": empleado.nombre_completo}
        )

        await self.db.commit()
        await self.db.refresh(empleado)
        return empleado

    async def obtener_por_id(self, empleado_id: int) -> Optional[Empleado]:
        """Obtener empleado por ID con relaciones."""
        query = select(Empleado).options(
            selectinload(Empleado.usuario),
            selectinload(Empleado.recibos),
        ).where(Empleado.id == empleado_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def obtener_por_cedula(self, cedula: str) -> Optional[Empleado]:
        """Obtener empleado por cédula."""
        query = select(Empleado).where(Empleado.cedula == cedula)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def listar(
        self,
        page: int = 1,
        page_size: int = 20,
        activo: Optional[bool] = None,
        tipo_nomina: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Empleado], int]:
        """Listar empleados con filtros y paginación."""
        query = select(Empleado)
        count_query = select(func.count(Empleado.id))

        if activo is not None:
            query = query.where(Empleado.activo == activo)
            count_query = count_query.where(Empleado.activo == activo)

        if tipo_nomina:
            query = query.where(Empleado.tipo_nomina == tipo_nomina)
            count_query = count_query.where(Empleado.tipo_nomina == tipo_nomina)

        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Empleado.cedula.ilike(search_term),
                    Empleado.nombres.ilike(search_term),
                    Empleado.apellidos.ilike(search_term),
                )
            )
            count_query = count_query.where(
                or_(
                    Empleado.cedula.ilike(search_term),
                    Empleado.nombres.ilike(search_term),
                    Empleado.apellidos.ilike(search_term),
                )
            )

        # Total
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        # Paginación
        query = query.order_by(Empleado.apellidos, Empleado.nombres)
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        empleados = result.scalars().all()

        return list(empleados), total

    async def actualizar(
        self,
        empleado_id: int,
        data: EmpleadoUpdate,
        usuario_id: Optional[int] = None,
    ) -> Optional[Empleado]:
        """Actualizar empleado con auditoría granular. NO recalcula primas."""
        empleado = await self.obtener_por_id(empleado_id)
        if not empleado:
            return None

        # Guardar valores anteriores para auditoría
        valores_anteriores = {
            "nombres": empleado.nombres,
            "apellidos": empleado.apellidos,
            "tipo_nomina": empleado.tipo_nomina,
            "fecha_ingreso": str(empleado.fecha_ingreso),
            "cargo": empleado.cargo,
            "departamento": empleado.departamento,
            "institucion": empleado.institucion,
            "sueldo_base": float(empleado.sueldo_base),
            "prima_profesionalizacion": float(empleado.prima_profesionalizacion),
            "prima_antiguedad": float(empleado.prima_antiguedad),
            "prima_hijo": float(empleado.prima_hijo),
            "activo": empleado.activo,
        }

        # Validar cédula única si se cambia (no se permite cambiar cédula en update)
        # Validar fechas
        if data.fecha_ingreso and data.fecha_ingreso != empleado.fecha_ingreso:
            valido, msg = await self.validar_fechas_coherentes(data.fecha_ingreso)
            if not valido:
                raise ValueError(msg)

        # Validar sueldos
        update_data = data.model_dump(exclude_unset=True)
        valido, errores = await self.validar_sueldos_no_negativos(update_data)
        if not valido:
            raise ValueError("; ".join(errores))

        # Aplicar cambios - SOLO guardar lo que viene en parámetros
        for campo, valor in update_data.items():
            setattr(empleado, campo, valor)

        empleado.actualizado_en = datetime.utcnow()

        await self.db.flush()

        # Auditoría granular
        valores_nuevos = {
            "nombres": empleado.nombres,
            "apellidos": empleado.apellidos,
            "tipo_nomina": empleado.tipo_nomina,
            "fecha_ingreso": str(empleado.fecha_ingreso),
            "cargo": empleado.cargo,
            "departamento": empleado.departamento,
            "institucion": empleado.institucion,
            "sueldo_base": float(empleado.sueldo_base),
            "prima_profesionalizacion": float(empleado.prima_profesionalizacion),
            "prima_antiguedad": float(empleado.prima_antiguedad),
            "prima_hijo": float(empleado.prima_hijo),
            "activo": empleado.activo,
        }

        cambios = {
            k: {"antes": v, "despues": valores_nuevos[k]}
            for k, v in valores_anteriores.items()
            if v != valores_nuevos[k]
        }

        await registrar_auditoria(
            self.db,
            accion="UPDATE",
            entidad="empleados",
            entidad_id=empleado.id,
            usuario_id=usuario_id,
            detalle={"cambios": cambios}
        )

        await self.db.commit()
        await self.db.refresh(empleado)
        return empleado

    async def eliminar(self, empleado_id: int, usuario_id: Optional[int] = None) -> bool:
        """Eliminar empleado (soft delete - marcar inactivo)."""
        empleado = await self.obtener_por_id(empleado_id)
        if not empleado:
            return False

        # Verificar si tiene recibos
        query = select(func.count(Recibo.id)).where(Recibo.empleado_id == empleado_id)
        result = await self.db.execute(query)
        tiene_recibos = result.scalar_one() > 0

        if tiene_recibos:
            # Soft delete
            empleado.activo = False
            empleado.actualizado_en = datetime.utcnow()
            accion = "DESACTIVAR"
        else:
            # Hard delete si no tiene historial
            await self.db.delete(empleado)
            accion = "DELETE"

        await registrar_auditoria(
            self.db,
            accion=accion,
            entidad="empleados",
            entidad_id=empleado_id,
            usuario_id=usuario_id,
            detalle={"nombre": empleado.nombre_completo, "tenia_recibos": tiene_recibos}
        )

        await self.db.commit()
        return True

    # ==================== IMPORTACIÓN MASIVA ====================

    async def importar_masiva(
        self,
        archivo_path: str,
        usuario_id: Optional[int] = None,
    ) -> Tuple[List[EmpleadoImportResult], Dict[str, int]]:
        """
        Importar empleados desde CSV/XLSX con validación fila a fila.
        Retorna: (resultados_por_fila, resumen_totales)
        NO calcula primas - guarda valores crudos del archivo.
        """
        # Detectar tipo de archivo
        if archivo_path.endswith(".csv"):
            df = pd.read_csv(archivo_path, dtype=str)
        elif archivo_path.endswith((".xlsx", ".xls")):
            df = pd.read_excel(archivo_path, dtype=str)
        else:
            raise ValueError("Formato no soportado. Use CSV o XLSX")

        resultados = []
        exitosos = 0
        fallidos = 0

        for idx, row in df.iterrows():
            fila_num = idx + 2  # +2 por header y base 0
            try:
                # Convertir a modelo de importación
                import_data = EmpleadoImportRow(
                    cedula=row.get("cedula", "").strip(),
                    nombres=row.get("nombres", "").strip(),
                    apellidos=row.get("apellidos", "").strip(),
                    tipo_nomina=row.get("tipo_nomina", "").strip(),
                    fecha_ingreso=row.get("fecha_ingreso", "").strip(),
                    cargo=row.get("cargo", "").strip() if row.get("cargo") else None,
                    sueldo_base=Decimal(row["sueldo_base"]) if row.get("sueldo_base") else None,
                    prima_profesionalizacion=Decimal(row["prima_profesionalizacion"]) if row.get("prima_profesionalizacion") else None,
                    prima_antiguedad=Decimal(row["prima_antiguedad"]) if row.get("prima_antiguedad") else None,
                    prima_hijo=Decimal(row["prima_hijo"]) if row.get("prima_hijo") else None,
                    periodo_anio=int(row["periodo_anio"]) if row.get("periodo_anio") else date.today().year,
                    periodo_mes=int(row["periodo_mes"]) if row.get("periodo_mes") else date.today().month,
                    periodo_quincena=int(row["periodo_quincena"]) if row.get("periodo_quincena") else 1,
                )

                # Validar fila
                errores_fila = []

                # Cédula requerida
                if not import_data.cedula:
                    errores_fila.append("Cédula requerida")

                # Nombres requeridos
                if not import_data.nombres:
                    errores_fila.append("Nombres requeridos")

                if not import_data.apellidos:
                    errores_fila.append("Apellidos requeridos")

                if not import_data.tipo_nomina:
                    errores_fila.append("Tipo nómina requerido")

                # Parsear fecha
                try:
                    fecha_ingreso = datetime.strptime(import_data.fecha_ingreso, "%Y-%m-%d").date()
                except ValueError:
                    try:
                        fecha_ingreso = datetime.strptime(import_data.fecha_ingreso, "%d/%m/%Y").date()
                    except ValueError:
                        errores_fila.append("Formato fecha_ingreso inválido (YYYY-MM-DD o DD/MM/YYYY)")
                        fecha_ingreso = None

                # Validar cédula única
                if import_data.cedula and not await self.validar_cedula_unica(import_data.cedula):
                    errores_fila.append(f"Cédula {import_data.cedula} ya existe")

                # Validar fechas
                if fecha_ingreso:
                    valido, msg = await self.validar_fechas_coherentes(fecha_ingreso)
                    if not valido:
                        errores_fila.append(msg)

                # Validar sueldos
                sueldos_data = {
                    "sueldo_base": import_data.sueldo_base or Decimal("0"),
                    "prima_profesionalizacion": import_data.prima_profesionalizacion or Decimal("0"),
                    "prima_antiguedad": import_data.prima_antiguedad or Decimal("0"),
                    "prima_hijo": import_data.prima_hijo or Decimal("0"),
                }
                valido, errores_sueldos = await self.validar_sueldos_no_negativos(sueldos_data)
                if not valido:
                    errores_fila.extend(errores_sueldos)

                if errores_fila:
                    resultados.append(EmpleadoImportResult(
                        row=fila_num,
                        success=False,
                        errors=errores_fila,
                    ))
                    fallidos += 1
                    continue

                # Crear empleado - GUARDAR PRIMAS TAL CUAL VIENEN (sin calcular)
                prima_prof = import_data.prima_profesionalizacion if import_data.prima_profesionalizacion is not None else Decimal("0")
                prima_ant = import_data.prima_antiguedad if import_data.prima_antiguedad is not None else Decimal("0")
                prima_h = import_data.prima_hijo if import_data.prima_hijo is not None else Decimal("0")

                empleado = Empleado(
                    cedula=import_data.cedula,
                    nombres=import_data.nombres,
                    apellidos=import_data.apellidos,
                    tipo_nomina=import_data.tipo_nomina,
                    fecha_ingreso=fecha_ingreso,
                    cargo=import_data.cargo,
                    sueldo_base=sueldos_data["sueldo_base"],
                    prima_profesionalizacion=prima_prof,
                    prima_antiguedad=prima_ant,
                    prima_hijo=prima_h,
                )

                self.db.add(empleado)
                await self.db.flush()

                await registrar_auditoria(
                    self.db,
                    accion="IMPORTAR",
                    entidad="empleados",
                    entidad_id=empleado.id,
                    usuario_id=usuario_id,
                    detalle={"fila": fila_num, "archivo": archivo_path}
                )

                resultados.append(EmpleadoImportResult(
                    row=fila_num,
                    success=True,
                    empleado_id=empleado.id,
                ))
                exitosos += 1

            except Exception as e:
                resultados.append(EmpleadoImportResult(
                    row=fila_num,
                    success=False,
                    errors=[str(e)],
                ))
                fallidos += 1

        await self.db.commit()

        resumen = {
            "total": len(df),
            "exitosos": exitosos,
            "fallidos": fallidos,
        }

        return resultados, resumen

    # ==================== HISTORIAL / AUDITORÍA ====================

    async def obtener_historial_cambios(self, empleado_id: int) -> List[Dict[str, Any]]:
        """Obtener historial granular de cambios del empleado."""
        query = select(AuditoriaLog).where(
            and_(
                AuditoriaLog.entidad == "empleados",
                AuditoriaLog.entidad_id == empleado_id,
            )
        ).order_by(AuditoriaLog.creado_en.desc())

        result = await self.db.execute(query)
        logs = result.scalars().all()

        historial = []
        for log in logs:
            import json
            detalle = json.loads(log.detalle) if log.detalle else {}
            historial.append({
                "fecha": log.creado_en,
                "accion": log.accion,
                "usuario_id": log.usuario_id,
                "detalle": detalle,
            })

        return historial

    # ==================== UPSERT EMPLEADO (para cargas masivas) ====================

    async def crear_o_actualizar(
        self,
        cedula: str,
        nombres: str,
        apellidos: str,
        tipo_nomina: str,
        fecha_ingreso: Optional[date] = None,
        cargo: Optional[str] = None,
        sueldo_base: Decimal = Decimal("0"),
        prima_profesionalizacion: Optional[Decimal] = None,
        prima_antiguedad: Optional[Decimal] = None,
        prima_hijo: Optional[Decimal] = None,
        tipo_empleado: Optional[str] = None,
        departamento: str = "DIRECCIÓN DE TALENTO HUMANO",
        institucion: str = "CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES",
        usuario_id: Optional[int] = None,
    ) -> Tuple[Empleado, bool]:
        """
        Crear empleado si no existe, o actualizar si ya existe (upsert).
        NO calcula primas - guarda EXACTAMENTE lo que viene en parámetros.
        Retorna: (empleado, creado_nuevo)
        """
        # Buscar por cédula
        empleado = await self.obtener_por_cedula(cedula)
        
        if empleado:
            # Actualizar campos si difieren
            actualizado = False
            
            if empleado.nombres != nombres:
                empleado.nombres = nombres
                actualizado = True
            if empleado.apellidos != apellidos:
                empleado.apellidos = apellidos
                actualizado = True
            if empleado.tipo_nomina != tipo_nomina:
                empleado.tipo_nomina = tipo_nomina
                actualizado = True
            if cargo and empleado.cargo != cargo:
                empleado.cargo = cargo
                actualizado = True
            if tipo_empleado and empleado.tipo_empleado != tipo_empleado:
                empleado.tipo_empleado = tipo_empleado
                actualizado = True
            
            # fecha_ingreso: actualizar si viene y es diferente
            if fecha_ingreso and empleado.fecha_ingreso != fecha_ingreso:
                empleado.fecha_ingreso = fecha_ingreso
                actualizado = True
            
            # sueldo_base: actualizar si viene y es diferente
            if sueldo_base is not None:
                sueldo_base_decimal = Decimal(str(sueldo_base))
                empleado_sueldo_decimal = Decimal(str(empleado.sueldo_base))
                if empleado_sueldo_decimal != sueldo_base_decimal:
                    empleado.sueldo_base = float(sueldo_base_decimal)
                    actualizado = True
            
            # primas: SOLO actualizar si vienen explícitamente en parámetros (no None)
            if prima_profesionalizacion is not None:
                empleado.prima_profesionalizacion = float(prima_profesionalizacion)
                actualizado = True
            if prima_antiguedad is not None:
                empleado.prima_antiguedad = float(prima_antiguedad)
                actualizado = True
            if prima_hijo is not None:
                empleado.prima_hijo = float(prima_hijo)
                actualizado = True
            
            if actualizado:
                empleado.actualizado_en = datetime.utcnow()
                await self.db.flush()
                
                await registrar_auditoria(
                    self.db,
                    accion="UPSERT_EMPLEADO_CARGA",
                    entidad="empleados",
                    entidad_id=empleado.id,
                    usuario_id=usuario_id,
                    detalle={"cedula": cedula, "accion": "actualizado"}
                )
            
            return empleado, False
        
        # Crear nuevo empleado - GUARDAR PRIMAS TAL CUAL VIENEN (o 0 si None)
        prima_prof = prima_profesionalizacion if prima_profesionalizacion is not None else Decimal("0")
        prima_ant = prima_antiguedad if prima_antiguedad is not None else Decimal("0")
        prima_h = prima_hijo if prima_hijo is not None else Decimal("0")
        
        empleado = Empleado(
            cedula=cedula,
            nombres=nombres,
            apellidos=apellidos,
            tipo_nomina=tipo_nomina,
            tipo_empleado=tipo_empleado,
            fecha_ingreso=fecha_ingreso or date.today(),
            cargo=cargo,
            departamento=departamento,
            institucion=institucion,
            sueldo_base=float(sueldo_base),
            prima_profesionalizacion=float(prima_prof),
            prima_antiguedad=float(prima_ant),
            prima_hijo=float(prima_h),
        )
        
        self.db.add(empleado)
        await self.db.flush()
        
        await registrar_auditoria(
            self.db,
            accion="UPSERT_EMPLEADO_CARGA",
            entidad="empleados",
            entidad_id=empleado.id,
            usuario_id=usuario_id,
            detalle={"cedula": cedula, "accion": "creado"}
        )
        
        return empleado, True

    # ==================== FUZZY MATCHING ====================

    async def buscar_similares(
        self,
        nombre: Optional[str] = None,
        cedula: Optional[str] = None,
        limite: int = 5,
    ) -> List[Tuple[Empleado, int]]:
        """
        Búsqueda fuzzy para matching de nombres/cédulas en cargas.
        Retorna lista de (empleado, score_similaridad).
        """
        query = select(Empleado).where(Empleado.activo == True)
        result = await self.db.execute(query)
        empleados = result.scalars().all()

        candidatos = []
        for emp in empleados:
            score = 0
            if cedula:
                # Matching exacto o parcial de cédula
                if emp.cedula == cedula:
                    score = 100
                elif cedula in emp.cedula or emp.cedula in cedula:
                    score = 90
                else:
                    score = fuzz.ratio(emp.cedula, cedula)
            if nombre:
                nombre_completo = emp.nombre_completo
                score_nombre = fuzz.token_sort_ratio(nombre_completo, nombre)
                score = max(score, score_nombre)

            if isinstance(score, (int, float)) and score >= 70:  # Umbral mínimo
                candidatos.append((emp, int(score)))

        # Ordenar por score descendente
        candidatos.sort(key=lambda x: x[1], reverse=True)
        return candidatos[:limite]