"""
Servicio de Cargas Masivas - Procesamiento inteligente de archivos RRHH.
Solo persistencia de datos crudos (raw data), SIN cálculos automáticos.
"""
from datetime import date, datetime
from typing import Optional, List, Dict, Any, Tuple
from decimal import Decimal
import pandas as pd
import pdfplumber
import io
import json
from rapidfuzz import fuzz, process
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.models.carga import CargaMasiva, EstadoCarga
from app.models.empleado import Empleado
from app.models.periodo import Periodo
from app.models.recibo import Recibo, EstadoRecibo, ReciboDetalle
from app.models.concepto import Concepto
from app.schemas.carga import CargaErrorDetalle
from app.services.auditoria import registrar_auditoria
from app.services.empleados_service import EmpleadoService
from app.services.recibos_service import ReciboService
from app.services.recibos_parser import dividir_nombre


class CargaService:
    """Procesamiento inteligente de cargas masivas CSV/XLSX/PDF - SOLO raw data."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.empleado_service = EmpleadoService(db)
        self.recibo_service = ReciboService(db)

    # ==================== DETECCIÓN AUTOMÁTICA DE COLUMNAS ====================

    MAPEO_COLUMNAS_EMPLEADOS = {
        # Cédula
        "cedula": ["cedula", "cédula", "ci", "identificacion", "identificación", "dni", "documento"],
        "nombres": ["nombres", "nombre", "first_name", "primer_nombre"],
        "apellidos": ["apellidos", "apellido", "last_name", "primer_apellido"],
        "tipo_nomina": ["tipo_nomina", "tipo nómina", "tipo_nomina", "nomina", "nómina", "tipo"],
        "fecha_ingreso": ["fecha_ingreso", "fecha ingreso", "ingreso", "fecha_ing", "start_date"],
        "cargo": ["cargo", "puesto", "position", "job_title"],
        "departamento": ["departamento", "depto", "department", "area", "área"],
        "sueldo_base": ["sueldo_base", "sueldo base", "salario", "salary", "sueldo", "base"],
        "prima_profesionalizacion": ["prima_prof", "prima profesionalizacion", "prima prof", "prima_profesional"],
        "prima_antiguedad": ["prima_ant", "prima antiguedad", "prima antigüedad", "antiguedad"],
        "prima_hijo": ["prima_hijo", "prima hijo", "hijos", "prima_familiar"],
        # Retenciones
        "retencion_sso": ["sso", "seguro_social", "ivss", "ret_sso"],
        "retencion_pf": ["pf", "pension", "pensión", "faov_pension"],
        "retencion_faov": ["faov", "fondo_vivienda", "ret_faov"],
        "retencion_fjp": ["fjp", "jubilacion", "jubilación"],
        "retencion_catraclec": ["catraclec", "cale", "ret_catraclec"],
        "retencion_siun": ["siun", "inpsasel", "ret_siun"],
    }

    MAPEO_COLUMNAS_RECIBOS = {
        **MAPEO_COLUMNAS_EMPLEADOS,
        "nombre_completo": ["nombre_completo", "apellidos_nombres", "empleado", "nombre_completo_empleado", "apellidosynombres"],
        "periodo_anio": ["anio", "año", "year", "periodo_anio"],
        "periodo_mes": ["mes", "month", "periodo_mes"],
        "periodo_quincena": ["quincena", "periodo_quincena"],
        "concepto_codigo": ["concepto", "codigo", "código", "code", "concepto_codigo"],
        "concepto_valor": ["valor", "monto", "amount", "importe", "concepto_valor"],
    }

    def _normalizar_nombre_columna(self, nombre: str) -> str:
        """Normalizar nombre de columna para matching."""
        return (
            nombre.lower()
            .strip()
            .replace(" ", "_")
            .replace("á", "a")
            .replace("é", "e")
            .replace("í", "i")
            .replace("ó", "o")
            .replace("ú", "u")
            .replace("ñ", "n")
            .replace(".", "")
            .replace("-", "_")
        )

    def _detectar_mapeo_columnas(self, columnas: List[str], tipo_carga: str) -> Dict[str, str]:
        """
        Detectar automáticamente qué columna corresponde a cada campo.
        Retorna dict {campo_interno: nombre_columna_archivo}.
        """
        mapeo_ref = self.MAPEO_COLUMNAS_RECIBOS if tipo_carga == "recibos" else self.MAPEO_COLUMNAS_EMPLEADOS
        columnas_norm = {self._normalizar_nombre_columna(c): c for c in columnas}

        mapeo_detectado = {}
        for campo_interno, posibles_nombres in mapeo_ref.items():
            for nombre_posible in posibles_nombres:
                nombre_norm = self._normalizar_nombre_columna(nombre_posible)
                if nombre_norm in columnas_norm:
                    mapeo_detectado[campo_interno] = columnas_norm[nombre_norm]
                    break

        return mapeo_detectado

    # ==================== PARSERS ====================

    async def parsear_archivo(self, archivo_bytes: bytes, tipo_archivo: str) -> Tuple[pd.DataFrame, Dict[str, str]]:
        """
        Parsear archivo y retornar DataFrame + mapeo de columnas detectado.
        """
        if tipo_archivo == "CSV":
            df = pd.read_csv(io.BytesIO(archivo_bytes), dtype=str, encoding="utf-8")
        elif tipo_archivo == "XLSX":
            df = pd.read_excel(io.BytesIO(archivo_bytes), dtype=str)
        elif tipo_archivo == "PDF":
            df = await self._parsear_pdf(archivo_bytes)
        else:
            raise ValueError(f"Tipo de archivo no soportado: {tipo_archivo}")

        # Limpiar nombres de columnas
        df.columns = [self._normalizar_nombre_columna(c) for c in df.columns]

        # Detectar tipo de carga basado en columnas
        tipo_carga = self._detectar_tipo_carga(df.columns.tolist())
        mapeo = self._detectar_mapeo_columnas(df.columns.tolist(), tipo_carga)

        return df, mapeo

    def _detectar_tipo_carga(self, columnas: List[str]) -> str:
        """Detectar si es carga de empleados o recibos basado en columnas."""
        columnas_norm = [self._normalizar_nombre_columna(c) for c in columnas]
        if any(c in columnas_norm for c in ["periodo_anio", "periodo_mes", "periodo_quincena", "concepto_codigo"]):
            return "recibos"
        return "empleados"

    async def _parsear_pdf(self, archivo_bytes: bytes) -> pd.DataFrame:
        """Extraer tablas de PDF usando pdfplumber."""
        tablas = []
        with pdfplumber.open(io.BytesIO(archivo_bytes)) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                for table in tables:
                    if table and len(table) > 1:
                        # Primera fila como header
                        headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(table[0])]
                        for row in table[1:]:
                            if any(cell and str(cell).strip() for cell in row):
                                tablas.append(dict(zip(headers, row)))

        if not tablas:
            raise ValueError("No se encontraron tablas válidas en el PDF")

        return pd.DataFrame(tablas)

    # ==================== VALIDACIÓN CRUZADA ====================

    async def _validar_fila_empleado(
        self,
        fila: Dict[str, Any],
        mapeo: Dict[str, str],
        fila_num: int,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        """Validar una fila de datos de empleado."""
        errores = []
        datos_limpios = {}

        def get_val(campo: str) -> Optional[str]:
            col = mapeo.get(campo)
            return str(fila.get(col, "")).strip() if col and fila.get(col) else None

        # Cédula (requerida)
        cedula = get_val("cedula")
        if not cedula:
            errores.append("Cédula requerida")
        else:
            # Validar formato
            if not cedula.isdigit() or len(cedula) < 7 or len(cedula) > 10:
                errores.append(f"Cédula inválida: {cedula}")
            elif not await self.empleado_service.validar_cedula_unica(cedula):
                errores.append(f"Cédula {cedula} ya registrada")
            datos_limpios["cedula"] = cedula

        # Nombres
        nombres = get_val("nombres")
        if not nombres:
            errores.append("Nombres requeridos")
        datos_limpios["nombres"] = nombres or ""

        # Apellidos
        apellidos = get_val("apellidos")
        if not apellidos:
            errores.append("Apellidos requeridos")
        datos_limpios["apellidos"] = apellidos or ""

        # Tipo nómina
        tipo_nomina = get_val("tipo_nomina")
        if not tipo_nomina:
            errores.append("Tipo nómina requerido")
        datos_limpios["tipo_nomina"] = tipo_nomina or ""

        # Fecha ingreso
        fecha_str = get_val("fecha_ingreso")
        if not fecha_str:
            errores.append("Fecha ingreso requerida")
        else:
            try:
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
                    try:
                        fecha_ingreso = datetime.strptime(fecha_str, fmt).date()
                        break
                    except ValueError:
                        continue
                else:
                    raise ValueError("Formato no reconocido")

                valido, msg = await self.empleado_service.validar_fechas_coherentes(fecha_ingreso)
                if not valido:
                    errores.append(msg)
                datos_limpios["fecha_ingreso"] = fecha_ingreso
            except ValueError:
                errores.append(f"Formato fecha inválido: {fecha_str}")

        # Cargo (opcional)
        datos_limpios["cargo"] = get_val("cargo")

        # Sueldos y primas - GUARDAR TAL CUAL VIENEN (sin calcular)
        for campo in ["sueldo_base", "prima_profesionalizacion", "prima_antiguedad", "prima_hijo"]:
            val_str = get_val(campo)
            if val_str:
                try:
                    val = Decimal(val_str.replace(",", "."))
                    if val < 0:
                        errores.append(f"{campo} no puede ser negativo")
                    datos_limpios[campo] = val
                except Exception:
                    errores.append(f"{campo} inválido: {val_str}")
            else:
                datos_limpios[campo] = Decimal("0")

        return len(errores) == 0, errores, datos_limpios

    async def _validar_fila_recibo(
        self,
        fila: Dict[str, Any],
        mapeo: Dict[str, str],
        fila_num: int,
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        """Validar una fila de datos de recibo (concepto por empleado/período).
        
        Si el empleado no existe, lo crea (upsert) con los datos disponibles.
        NO calcula primas - guarda valores crudos.
        """
        errores = []
        datos_limpios = {}

        def get_val(campo: str) -> Optional[str]:
            col = mapeo.get(campo)
            return str(fila.get(col, "")).strip() if col and fila.get(col) else None

        # Identificar empleado (por cédula o nombre)
        cedula = get_val("cedula")
        nombres = get_val("nombres")
        apellidos = get_val("apellidos")
        tipo_nomina = get_val("tipo_nomina")
        cargo = get_val("cargo")
        fecha_ingreso_str = get_val("fecha_ingreso")

        # Si hay nombre completo en una sola columna y faltan nombres/apellidos por separado, intentar dividir
        nombre_completo_col = get_val("nombre_completo") or get_val("apellidos_nombres") or get_val("empleado")
        if nombre_completo_col and (not nombres or not apellidos):
            # Intentar dividir el nombre completo
            try:
                nombres, apellidos = dividir_nombre(nombre_completo_col)
            except ValueError:
                errores.append(f"Nombre completo inválido: {nombre_completo_col}")

        # Primero intentar buscar empleado existente por cédula
        empleado = None
        if cedula:
            empleado = await self.empleado_service.obtener_por_cedula(cedula)
            if empleado and not empleado.activo:
                errores.append(f"Empleado {cedula} está inactivo")
                empleado = None
        elif nombres and apellidos:
            # Fallback: buscar por nombre si no hay cédula
            nombre_completo = f"{apellidos} {nombres}"
            similares = await self.empleado_service.buscar_similares(nombre=nombre_completo)
            if similares:
                empleado = similares[0][0]
                if similares[0][1] < 90:
                    errores.append(f"Coincidencia aproximada: {empleado.nombre_completo} ({similares[0][1]}%)")
            else:
                errores.append(f"Empleado no encontrado: {nombre_completo}")

        # Validar datos mínimos: cédula siempre requerida
        if not cedula:
            errores.append("Cédula requerida para identificación del empleado")
        
        # Si el empleado NO existe, requerir nombres, apellidos, fecha_ingreso para crearlo
        if not empleado:
            if not nombres:
                errores.append("Nombres requeridos para crear empleado")
            if not apellidos:
                errores.append("Apellidos requeridos para crear empleado")
        
        # Parsear fecha_ingreso si viene
        fecha_ingreso = None
        if fecha_ingreso_str:
            try:
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
                    try:
                        fecha_ingreso = datetime.strptime(fecha_ingreso_str, fmt).date()
                        break
                    except ValueError:
                        continue
                else:
                    raise ValueError("Formato no reconocido")
            except ValueError:
                errores.append(f"Formato fecha_ingreso inválido: {fecha_ingreso_str}")
                fecha_ingreso = None
        elif not empleado:
            # fecha_ingreso requerida para creación
            errores.append("Fecha ingreso requerida para crear empleado")

        # Tipo nómina por defecto si no viene
        if not tipo_nomina:
            if not empleado:
                tipo_nomina = "OBREROS FIJOS"  # Valor por defecto válido del catálogo
            else:
                tipo_nomina = empleado.tipo_nomina

        # Para empleados existentes, usar sus datos actuales si no vienen en la fila
        if empleado:
            nombres = nombres or empleado.nombres
            apellidos = apellidos or empleado.apellidos
            fecha_ingreso = fecha_ingreso or empleado.fecha_ingreso
            cargo = cargo or empleado.cargo

        # Upsert empleado (crear si no existe, actualizar si existe) si no hay errores críticos
        if not errores:
            try:
                # Convertir sueldos si vienen en la fila - SOLO guardar lo que viene
                sueldo_base = Decimal("0")
                prima_profesionalizacion = None
                prima_antiguedad = None
                prima_hijo = None
                
                for campo in ["sueldo_base", "prima_profesionalizacion", "prima_antiguedad", "prima_hijo"]:
                    val_str = get_val(campo)
                    if val_str:
                        try:
                            val = Decimal(val_str.replace(",", "."))
                            if val < 0:
                                errores.append(f"{campo} no puede ser negativo")
                            else:
                                if campo == "sueldo_base":
                                    sueldo_base = val
                                elif campo == "prima_profesionalizacion":
                                    prima_profesionalizacion = val
                                elif campo == "prima_antiguedad":
                                    prima_antiguedad = val
                                elif campo == "prima_hijo":
                                    prima_hijo = val
                        except Exception:
                            errores.append(f"{campo} inválido: {val_str}")

                if not errores:
                    empleado, creado = await self.empleado_service.crear_o_actualizar(
                        cedula=cedula,
                        nombres=nombres,
                        apellidos=apellidos,
                        tipo_nomina=tipo_nomina,
                        fecha_ingreso=fecha_ingreso,
                        cargo=cargo,
                        sueldo_base=sueldo_base,
                        prima_profesionalizacion=prima_profesionalizacion,
                        prima_antiguedad=prima_antiguedad,
                        prima_hijo=prima_hijo,
                    )
                    if creado:
                        # Agregar info a datos_limpios para auditoría/logging
                        datos_limpios["empleado_creado"] = True
                    else:
                        datos_limpios["empleado_actualizado"] = True
            except Exception as e:
                errores.append(f"Error en upsert de empleado: {str(e)}")

        if not empleado:
            return False, errores, datos_limpios

        datos_limpios["empleado_id"] = empleado.id
        datos_limpios["empleado_cedula"] = empleado.cedula

        # Período
        anio_str = get_val("periodo_anio")
        mes_str = get_val("periodo_mes")
        quincena_str = get_val("periodo_quincena")

        if not all([anio_str, mes_str, quincena_str]):
            errores.append("Período incompleto (requiere año, mes, quincena)")
        else:
            try:
                anio = int(anio_str)
                mes = int(mes_str)
                quincena = int(quincena_str)
                if not (1 <= mes <= 12 and quincena in [1, 2]):
                    raise ValueError()
            except ValueError:
                errores.append("Período inválido")
            else:
                # Verificar período existe y está abierto
                query = select(Periodo).where(
                    and_(
                        Periodo.anio == anio,
                        Periodo.mes == mes,
                        Periodo.quincena == quincena,
                    )
                )
                result = await self.db.execute(query)
                periodo = result.scalar_one_or_none()

                if not periodo:
                    errores.append(f"Período {anio}-{mes:02d}-Q{quincena} no existe")
                else:
                    datos_limpios["periodo_id"] = periodo.id

        # Concepto y valor
        concepto_codigo = get_val("concepto_codigo")
        valor_str = get_val("concepto_valor")

        if not concepto_codigo:
            errores.append("Código de concepto requerido")
        else:
            query = select(Concepto).where(Concepto.codigo == concepto_codigo.upper())
            result = await self.db.execute(query)
            concepto = result.scalar_one_or_none()
            if not concepto:
                errores.append(f"Concepto {concepto_codigo} no existe en catálogo")
            elif not concepto.activo:
                errores.append(f"Concepto {concepto_codigo} está inactivo")
            else:
                datos_limpios["concepto_id"] = concepto.id
                datos_limpios["concepto_codigo"] = concepto.codigo
                datos_limpios["concepto_tipo"] = concepto.tipo.value

        if not valor_str:
            errores.append("Valor del concepto requerido")
        else:
            try:
                valor = Decimal(valor_str.replace(",", "."))
                if valor < 0:
                    errores.append("Valor no puede ser negativo")
                datos_limpios["valor"] = valor
            except Exception:
                errores.append(f"Valor inválido: {valor_str}")

        return len(errores) == 0, errores, datos_limpios

    # ==================== PROCESAMIENTO PRINCIPAL ====================

    async def procesar_carga(
        self,
        carga_id: int,
        usuario_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Procesar una carga masiva completa.
        Debe llamarse desde background job.
        NO calcula primas - persiste datos crudos.
        """
        # Obtener carga
        query = select(CargaMasiva).where(CargaMasiva.id == carga_id)
        result = await self.db.execute(query)
        carga = result.scalar_one_or_none()

        if not carga:
            raise ValueError("Carga no encontrada")

        if carga.estado != EstadoCarga.PENDIENTE:
            raise ValueError(f"Carga ya procesada: {carga.estado.value}")

        # Marcar como procesando
        carga.estado = EstadoCarga.PROCESANDO
        await self.db.commit()

        # Leer archivo (en implementación real, leer desde storage)
        # Por ahora simulamos - en producción se lee desde archivo guardado
        archivo_path = carga.archivo_original  # Asumimos path local

        try:
            if archivo_path.endswith(".csv"):
                with open(archivo_path, "rb") as f:
                    archivo_bytes = f.read()
            elif archivo_path.endswith((".xlsx", ".xls")):
                with open(archivo_path, "rb") as f:
                    archivo_bytes = f.read()
            elif archivo_path.endswith(".pdf"):
                with open(archivo_path, "rb") as f:
                    archivo_bytes = f.read()
            else:
                raise ValueError("Formato no soportado")
        except FileNotFoundError:
            # En producción, descargar desde S3/MinIO
            raise ValueError(f"Archivo no encontrado: {archivo_path}")

        # Parsear
        df, mapeo = await self.parsear_archivo(archivo_bytes, carga.tipo_archivo)

        errores_detalle = []
        exitosos = 0
        fallidos = 0

        tipo_carga = self._detectar_tipo_carga(df.columns.tolist())

        for idx, row in df.iterrows():
            fila_num = idx + 2
            fila_dict = row.to_dict()

            try:
                if tipo_carga == "empleados":
                    valido, errores, datos = await self._validar_fila_empleado(fila_dict, mapeo, fila_num)
                    if not valido:
                        raise ValueError("; ".join(errores))

                    # Crear empleado - GUARDAR PRIMAS TAL CUAL VIENEN
                    prima_prof = datos["prima_profesionalizacion"]
                    prima_ant = datos["prima_antiguedad"]
                    prima_h = datos["prima_hijo"]

                    empleado = Empleado(
                        cedula=datos["cedula"],
                        nombres=datos["nombres"],
                        apellidos=datos["apellidos"],
                        tipo_nomina=datos["tipo_nomina"],
                        fecha_ingreso=datos["fecha_ingreso"],
                        cargo=datos.get("cargo"),
                        sueldo_base=datos["sueldo_base"],
                        prima_profesionalizacion=prima_prof,
                        prima_antiguedad=prima_ant,
                        prima_hijo=prima_h,
                    )
                    self.db.add(empleado)
                    await self.db.flush()

                    await registrar_auditoria(
                        self.db,
                        accion="IMPORTAR_EMPLEADO",
                        entidad="empleados",
                        entidad_id=empleado.id,
                        usuario_id=usuario_id,
                        detalle={"carga_id": carga_id, "fila": fila_num}
                    )

                else:  # recibos
                    valido, errores, datos = await self._validar_fila_recibo(fila_dict, mapeo, fila_num)
                    if not valido:
                        raise ValueError("; ".join(errores))

                    # Verificar si ya existe recibo para este empleado/período/concepto
                    # Para recibos, normalmente se agregan conceptos a un recibo existente
                    # o se crea el recibo completo. Aquí asumimos que se crea/actualiza recibo.
                    query_rec = select(Recibo).where(
                        and_(
                            Recibo.empleado_id == datos["empleado_id"],
                            Recibo.periodo_id == datos["periodo_id"],
                        )
                    )
                    result_rec = await self.db.execute(query_rec)
                    recibo = result_rec.scalar_one_or_none()

                    if not recibo:
                        # Generar recibo base SIN cálculos - solo conceptos del catálogo con valor_por_defecto
                        empleado = await self.db.get(Empleado, datos["empleado_id"])
                        periodo = await self.db.get(Periodo, datos["periodo_id"])
                        
                        # Obtener conceptos fijos del catálogo (solo los que tienen valor_por_defecto > 0)
                        from app.models.concepto import TipoConcepto
                        query_conceptos = select(Concepto).where(
                            and_(
                                Concepto.activo == True,
                                Concepto.es_fijo == True,
                                Concepto.valor_por_defecto > 0
                            )
                        ).order_by(Concepto.orden)
                        result_conceptos = await self.db.execute(query_conceptos)
                        conceptos_fijos = result_conceptos.scalars().all()

                        # Calcular totales desde conceptos del catálogo
                        total_asignaciones = Decimal("0")
                        total_deducciones = Decimal("0")
                        detalles_base = []
                        
                        for c in conceptos_fijos:
                            valor = Decimal(str(c.valor_por_defecto))
                            if c.tipo == TipoConcepto.ASIGNACION:
                                total_asignaciones += valor
                            else:
                                total_deducciones += valor
                            
                            if c.id:
                                detalles_base.append({
                                    "concepto_id": c.id,
                                    "valor": valor,
                                    "orden": c.orden,
                                })

                        neto = total_asignaciones - total_deducciones
                        
                        recibo = Recibo(
                            empleado_id=datos["empleado_id"],
                            periodo_id=datos["periodo_id"],
                            fecha_emision=date.today(),
                            total_asignaciones=total_asignaciones,
                            total_deducciones=total_deducciones,
                            neto_a_cobrar=neto,
                            ajuste_centavos=Decimal("0"),
                            estado=EstadoRecibo.BORRADOR,
                            generado_por=usuario_id,
                        )
                        self.db.add(recibo)
                        await self.db.flush()

                        # Agregar detalles base
                        for det in detalles_base:
                            detalle = ReciboDetalle(
                                recibo_id=recibo.id,
                                concepto_id=det["concepto_id"],
                                valor=det["valor"],
                                orden=det["orden"],
                            )
                            self.db.add(detalle)

                    # Agregar/actualizar concepto específico de la carga
                    query_det = select(ReciboDetalle).where(
                        and_(
                            ReciboDetalle.recibo_id == recibo.id,
                            ReciboDetalle.concepto_id == datos["concepto_id"],
                        )
                    )
                    result_det = await self.db.execute(query_det)
                    detalle_existente = result_det.scalar_one_or_none()

                    if detalle_existente:
                        detalle_existente.valor = datos["valor"]
                    else:
                        # Obtener orden máximo
                        query_orden = select(func.max(ReciboDetalle.orden)).where(
                            ReciboDetalle.recibo_id == recibo.id
                        )
                        result_orden = await self.db.execute(query_orden)
                        max_orden = result_orden.scalar_one() or 0

                        detalle = ReciboDetalle(
                            recibo_id=recibo.id,
                            concepto_id=datos["concepto_id"],
                            valor=datos["valor"],
                            orden=max_orden + 1,
                        )
                        self.db.add(detalle)

                    # Recalcular totales del recibo basado en sus detalles actuales
                    await self.db.flush()
                    await self._recalcular_totales_recibo(recibo.id)

                exitosos += 1

            except Exception as e:
                fallidos += 1
                errores_detalle.append(CargaErrorDetalle(
                    fila=fila_num,
                    campo=None,
                    valor=str(fila_dict)[:200],
                    error=str(e),
                ))

        # Actualizar carga
        carga.registros_procesados = len(df)
        carga.registros_exitosos = exitosos
        carga.registros_con_error = fallidos
        if errores_detalle:
            carga.detalles_errores = json.dumps(
                [error.model_dump() for error in errores_detalle],
                ensure_ascii=False,
                default=str,
            )
        else:
            carga.detalles_errores = None
        carga.estado = EstadoCarga.COMPLETADO if fallidos == 0 else EstadoCarga.FALLIDO
        carga.finalizado_en = datetime.utcnow()

        await registrar_auditoria(
            self.db,
            accion="PROCESAR_CARGA",
            entidad="cargas_masivas",
            entidad_id=carga_id,
            usuario_id=usuario_id,
            detalle={
                "tipo": tipo_carga,
                "total": len(df),
                "exitosos": exitosos,
                "fallidos": fallidos,
            }
        )

        await self.db.commit()

        return {
            "carga_id": carga_id,
            "tipo": tipo_carga,
            "total": len(df),
            "exitosos": exitosos,
            "fallidos": fallidos,
            "errores": [e.model_dump() for e in errores_detalle],
        }

    async def _recalcular_totales_recibo(self, recibo_id: int):
        """Recalcular totales de un recibo basado en sus detalles actuales (sin lógica de empleado)."""
        from app.models.concepto import TipoConcepto

        query = select(ReciboDetalle, Concepto).join(
            Concepto, ReciboDetalle.concepto_id == Concepto.id
        ).where(ReciboDetalle.recibo_id == recibo_id)
        result = await self.db.execute(query)
        detalles = result.all()

        total_asig = Decimal("0")
        total_ded = Decimal("0")
        for detalle, concepto in detalles:
            if concepto.tipo == TipoConcepto.ASIGNACION:
                total_asig += detalle.valor
            else:
                total_ded += detalle.valor

        neto = total_asig - total_ded

        query_rec = select(Recibo).where(Recibo.id == recibo_id)
        result_rec = await self.db.execute(query_rec)
        recibo = result_rec.scalar_one_or_none()
        if recibo:
            recibo.total_asignaciones = total_asig
            recibo.total_deducciones = total_ded
            recibo.neto_a_cobrar = neto
            recibo.ajuste_centavos = Decimal("0")
            recibo.actualizado_en = datetime.utcnow()

    # ==================== REPORTE DE ERRORES ====================

    async def obtener_reporte_errores(self, carga_id: int) -> List[CargaErrorDetalle]:
        """Obtener reporte detallado de errores de una carga."""
        query = select(CargaMasiva).where(CargaMasiva.id == carga_id)
        result = await self.db.execute(query)
        carga = result.scalar_one_or_none()

        if not carga or not carga.detalles_errores:
            return []

        import json
        errores = json.loads(carga.detalles_errores)
        return [CargaErrorDetalle(**e) for e in errores]

    async def generar_reporte_sugerencias(self, carga_id: int) -> Dict[str, Any]:
        """Generar reporte con sugerencias para corregir errores."""
        errores = await self.obtener_reporte_errores(carga_id)
        
        sugerencias = {
            "cedula_duplicada": [],
            "empleado_no_encontrado": [],
            "periodo_invalido": [],
            "concepto_no_existe": [],
            "formato_fecha": [],
            "valor_invalido": [],
            "otros": [],
        }

        for err in errores:
            error_lower = err.error.lower()
            if "ya existe" in error_lower or "ya registrada" in error_lower or "duplicada" in error_lower:
                sugerencias["cedula_duplicada"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Verificar si el empleado ya fue cargado anteriormente o usar actualización",
                })
            elif "no encontrado" in error_lower or "empleado no existe" in error_lower:
                sugerencias["empleado_no_encontrado"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Verificar cédula/nombre. Usar búsqueda fuzzy en interfaz",
                })
            elif "período" in error_lower or "periodo" in error_lower:
                sugerencias["periodo_invalido"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Generar el período antes de cargar recibos, o verificar año/mes/quincena",
                })
            elif "concepto" in error_lower:
                sugerencias["concepto_no_existe"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Verificar código en catálogo de conceptos (admin/conceptos)",
                })
            elif "fecha" in error_lower:
                sugerencias["formato_fecha"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Usar formato YYYY-MM-DD o DD/MM/YYYY",
                })
            elif "valor" in error_lower or "número" in error_lower or "decimal" in error_lower:
                sugerencias["valor_invalido"].append({
                    "fila": err.fila,
                    "valor": err.valor,
                    "sugerencia": "Usar punto decimal (.) y números válidos",
                })
            else:
                sugerencias["otros"].append({
                    "fila": err.fila,
                    "error": err.error,
                    "sugerencia": "Revisar formato de fila y datos requeridos",
                })

        return sugerencias