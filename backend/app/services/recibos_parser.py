"""
Parser de archivos XLSX de recibos de pago (CLEBC).

Módulo PURO: convierte las hojas del libro en objetos `ReciboXLSX` sin
acceder a la base de datos ni a FastAPI. La persistencia (upserts de
empleado/periodo/recibo/detalles) vive en `app/api/v1/cargas.py`
(`procesar_carga`).

Estructura esperada de cada hoja (ver assets/RECIBOS.xlsx):
    A2 -> institución          A3 -> departamento / dirección
    G4 -> fecha de emisión
    C6 -> tipo de nómina       E6 -> etiqueta "FECHA DE INGRESO" (sin valor)
    C7 -> apellidos y nombres  F7 -> etiqueta "CÉDULA DE IDENTIDAD:", G7 -> cédula
    Fila con 'CONCEPTO' en col A: encabezado (F='ASIGNACIÓN', G='DEDUCCIÓN')
    Filas entre el encabezado y la fila de totales: conceptos
        (col A nombre, col F asignación, col G deducción; 0 es un valor válido)
    Fila con 'TOTAL ASIGNACIONES...' en col A: F total asignaciones, G total deducciones
    Fila con 'PERIODO' en col A: C inicio, E fin, G neto a cobrar

Hoja DATOS (fuente maestra por cédula):
    Fila 1-3: títulos
    Fila 4: headers (A=N°, B=Cédula, C=Apellidos y nombres, D=Nº de cuenta,
                E=Tipo de nómina, F=Fecha de ingreso, G=Sueldo 1ra qna,
                H=Sueldo 2da qna, I=Complemento 1ra qna, J=Complemento 2da qna,
                K=Prima profesionalización, L=Prima antigüedad, M=Prima por hijo,
                N=Ret. CATRACLEC 1ra qna, O=Ret. CATRACLEC 2da qna,
                P=Aplica S.S.O./P.F., Q=Aplica F.A.O.V., R=Aplica F.J.P., S=Aplica sindicato)
    Fila 5 en adelante: datos por empleado (hasta fila vacía en col B)

Reglas de parseo:
- Las filas de conceptos están acotadas estrictamente entre el encabezado y la
  fila de totales; cualquier fila posterior (p. ej. notas tras 'PERIODO') se
  ignora.
- Una hoja sin nombre (C7) NI cédula (G7) se considera vacía y se omite
  (`HojaVacia`); si tiene uno de los dos pero falta el otro, es un error.
- La fecha_ingreso NO está en las hojas individuales; se obtiene de la hoja DATOS.
- Sueldo base y primas también vienen de DATOS (promedio 1ra/2da qna para sueldo).

Limitación conocida del formato: el nombre llega en una sola celda sin
etiquetar campos, por lo que se asume 'NOMBRES APELLIDO' tomando el ÚLTIMO
token como apellido. Nombres compuestos ("MARIA PEREZ GOMEZ") se parten como
nombres='MARIA PEREZ' / apellidos='GOMEZ' y apellidos compuestos antes del
nombre ("PEREZ GOMEZ MARIA") quedan mal repartidos. Corregirlo requiere una
fuente externa de nombres.
"""
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional

import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

# Columnas fijas del formato
COL_CONCEPTO = 1   # A
COL_ASIGNACION = 6  # F
COL_DEDUCCION = 7   # G

FILA_INSTITUCION = 2    # A2
FILA_DEPARTAMENTO = 3   # A3
FILA_FECHA_EMISION = 4  # G4
FILA_IDENTIDAD = 6      # C6 tipo nómina, E6 etiqueta "FECHA DE INGRESO"
FILA_PERSONA = 7        # C7 nombre, F7 etiqueta "CÉDULA:", G7 cédula

# Columnas de la hoja DATOS (1-indexed)
DATOS_COL_NUM = 1           # A: N°
DATOS_COL_CEDULA = 2        # B: Cédula
DATOS_COL_NOMBRE = 3        # C: Apellidos y nombres
DATOS_COL_CUENTA = 4        # D: Nº de cuenta
DATOS_COL_TIPO_NOMINA = 5   # E: Tipo de nómina
DATOS_COL_FECHA_INGRESO = 6 # F: Fecha de ingreso
DATOS_COL_SUELDO_1RA = 7    # G: Sueldo 1ra qna
DATOS_COL_SUELDO_2DA = 8    # H: Sueldo 2da qna
DATOS_COL_COMPL_1RA = 9     # I: Complemento 1ra qna
DATOS_COL_COMPL_2DA = 10    # J: Complemento 2da qna
DATOS_COL_PRIMA_PROF = 11   # K: Prima profesionalización
DATOS_COL_PRIMA_ANT = 12    # L: Prima antigüedad
DATOS_COL_PRIMA_HIJO = 13   # M: Prima por hijo

# Hojas que NO son recibos individuales (se omiten)
HOJAS_NO_RECIBO = {"DATOS", "PARAMETROS", "INDICE", "HOJA1"}


class HojaVacia(Exception):
    """Hoja sin datos de empleado (sin C7 ni G7): debe omitirse."""


def normalizar_texto(valor) -> Optional[str]:
    """Texto limpio (strip); None si viene vacío."""
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto or None


def normalizar_concepto(valor) -> str:
    """Nombre de concepto normalizado: strip, espacios colapsados, mayúsculas.

    Soporta variantes con espacios finales ('RETENCION SIUNTRADELPOLECO ')
    o espacios dobles.
    """
    if valor is None:
        return ""
    return " ".join(str(valor).split()).upper()


def normalizar_cedula(valor, hoja: str) -> str:
    """Cédula normalizada a dígitos (str). Acepta int, float o str con puntos."""
    if valor is None:
        raise ValueError(f"Hoja '{hoja}': cédula (G7) faltante")
    digitos = re.sub(r"\D", "", str(valor))
    if not digitos:
        raise ValueError(f"Hoja '{hoja}': cédula (G7) sin dígitos válidos: {valor!r}")
    return digitos


def a_float(valor, campo: str, hoja: str, fila: Optional[int] = None) -> float:
    """Convertir a float monetario redondeado a 2 decimales. None -> 0.0."""
    if valor is None:
        return 0.0
    if isinstance(valor, bool):
        raise ValueError(_msg(hoja, fila, f"{campo} no es numérico: {valor!r}"))
    if isinstance(valor, (int, float)):
        return round(float(valor), 2)
    texto = str(valor).strip().replace(",", ".")
    try:
        return round(float(texto), 2)
    except ValueError:
        raise ValueError(_msg(hoja, fila, f"{campo} no es numérico: {valor!r}"))


def a_decimal(valor, campo: str, hoja: str, fila: Optional[int] = None) -> Decimal:
    """Convertir a Decimal monetario. None -> Decimal('0')."""
    if valor is None:
        return Decimal("0")
    if isinstance(valor, bool):
        raise ValueError(_msg(hoja, fila, f"{campo} no es numérico: {valor!r}"))
    if isinstance(valor, (int, float, Decimal)):
        return Decimal(str(valor)).quantize(Decimal("0.01"))
    texto = str(valor).strip().replace(",", ".")
    try:
        return Decimal(texto).quantize(Decimal("0.01"))
    except Exception:
        raise ValueError(_msg(hoja, fila, f"{campo} no es numérico: {valor!r}"))


def a_fecha(valor, campo: str, hoja: str) -> date:
    """Convertir a date. Acepta datetime/date de openpyxl o texto dd/mm/yyyy."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        texto = valor.strip()
        for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(texto, formato).date()
            except ValueError:
                continue
    raise ValueError(f"Hoja '{hoja}': {campo} inválida: {valor!r}")


def dividir_nombre(nombre_completo: str) -> tuple[str, str]:
    """Separar 'NOMBRES APELLIDO': último token -> apellidos, resto -> nombres.

    Limitación: no distingue apellidos compuestos (ver docstring del módulo).
    """
    tokens = nombre_completo.split()
    if not tokens:
        raise ValueError("Nombre completo vacío")
    if len(tokens) == 1:
        # Un solo token: se usa como nombres y apellidos (no hay más información).
        return tokens[0], tokens[0]
    return " ".join(tokens[:-1]), tokens[-1]


def _msg(hoja: str, fila: Optional[int], mensaje: str) -> str:
    ubicacion = f" (fila {fila})" if fila else ""
    return f"Hoja '{hoja}'{ubicacion}: {mensaje}"


@dataclass
class ConceptoXLSX:
    """Un concepto de una hoja de recibo."""

    nombre_original: str       # tal cual en el archivo (solo strip)
    nombre_normalizado: str    # para buscar en el catálogo
    tipo: str                  # 'ASIGNACION' | 'DEDUCCION'
    valor: float               # monto del concepto (0 es válido)
    fila: int                  # fila de la hoja donde aparece


def _derivar_tipo_empleado(tipo_nomina: Optional[str]) -> str:
    """Derivar tipo_empleado desde el campo 'Tipo de nómina' (columna E).

    Reglas de mapeo:
    - Contiene "OBRERO"/"OBRERA" → "OBRERO"
    - Contiene "FIJO" → "FIJO"
    - Contiene "JUBILADO"/"JUBILADA" → "JUBILADO"
    - Contiene "PENSIONADO"/"PENSIONADA" → "PENSIONADO"
    - Contiene "CONTRATADO"/"CONTRATADA" → "CONTRATADO"
    - Default → "FIJO"
    """
    if not tipo_nomina:
        return "FIJO"
    
    tn = tipo_nomina.upper()
    
    if "OBRER" in tn:  # OBRERO, OBREROS, OBRERA, OBRERAS
        return "OBRERO"
    if "JUBILAD" in tn:  # JUBILADO, JUBILADA, JUBILADOS
        return "JUBILADO"
    if "PENSIONAD" in tn:  # PENSIONADO, PENSIONADA, PENSIONADOS
        return "PENSIONADO"
    if "CONTRATAD" in tn:  # CONTRATADO, CONTRATADA, CONTRATADOS
        return "CONTRATADO"
    if "FIJO" in tn:
        return "FIJO"
    
    return "FIJO"  # default


@dataclass
class DatosMaestroEmpleado:
    """Datos maestros de un empleado desde la hoja DATOS."""

    cedula: str
    fecha_ingreso: Optional[date] = None
    sueldo_1ra: Decimal = Decimal("0")
    sueldo_2da: Decimal = Decimal("0")
    prima_prof: Decimal = Decimal("0")
    prima_ant: Decimal = Decimal("0")
    prima_hijo: Decimal = Decimal("0")
    tipo_nomina: Optional[str] = None
    cuenta: Optional[str] = None
    tipo_empleado: str = "FIJO"  # Derivado de tipo_nomina

    @property
    def sueldo_base(self) -> Decimal:
        """Promedio de sueldo 1ra y 2da quincena."""
        s1 = self.sueldo_1ra if isinstance(self.sueldo_1ra, Decimal) else Decimal(str(self.sueldo_1ra))
        s2 = self.sueldo_2da if isinstance(self.sueldo_2da, Decimal) else Decimal(str(self.sueldo_2da))
        return (s1 + s2) / Decimal("2")


@dataclass
class ReciboXLSX:
    """Datos de un recibo parseado desde una hoja del XLSX."""

    hoja: str
    institucion: Optional[str]
    departamento: Optional[str]
    tipo_nomina: str
    fecha_ingreso: Optional[date]  # Puede ser None si no está en DATOS ni en la hoja
    fecha_emision: date
    nombre_completo: str
    cedula: str
    conceptos: List[ConceptoXLSX] = field(default_factory=list)
    total_asignaciones: float = 0.0
    total_deducciones: float = 0.0
    neto: float = 0.0
    periodo_inicio: Optional[date] = None
    periodo_fin: Optional[date] = None
    # Datos enriquecidos desde hoja DATOS (opcionales)
    sueldo_base: Optional[Decimal] = None
    prima_profesionalizacion: Optional[Decimal] = None
    prima_antiguedad: Optional[Decimal] = None
    prima_hijo: Optional[Decimal] = None
    tipo_empleado: Optional[str] = None  # Derivado de tipo_nomina en DATOS


@dataclass
class ErrorParseo:
    """Hoja con datos que no pudo parsearse."""

    hoja: str
    mensaje: str


@dataclass
class ResultadoParseo:
    """Resultado de parsear el libro completo."""

    recibos: List[ReciboXLSX] = field(default_factory=list)
    hojas_omitidas: List[str] = field(default_factory=list)  # hojas vacías
    errores: List[ErrorParseo] = field(default_factory=list)  # hojas fallidas


def _localizar_filas(ws: Worksheet, hoja: str) -> tuple[int, int, int]:
    """Localizar (encabezado_conceptos, totales, periodo) escaneando la col A.

    Usa filas fijas (9/20/21) como respaldo si no se encuentran los rótulos.
    """
    encabezado = totales = periodo = None
    max_fila = min(ws.max_row or 0, 200)
    for fila in range(1, max_fila + 1):
        etiqueta = normalizar_concepto(ws.cell(row=fila, column=COL_CONCEPTO).value)
        if not etiqueta:
            continue
        if etiqueta == "CONCEPTO" and encabezado is None:
            encabezado = fila
        elif etiqueta.startswith("TOTAL ASIGNACIONES") and totales is None:
            totales = fila
        elif etiqueta == "PERIODO" and periodo is None:
            periodo = fila
    if encabezado is None:
        encabezado = 9
    if totales is None:
        totales = encabezado + 11
    if periodo is None:
        periodo = totales + 1
    return encabezado, totales, periodo


def _leer_conceptos(ws: Worksheet, hoja: str, encabezado: int, totales: int) -> List[ConceptoXLSX]:
    """Conceptos entre la fila de encabezado y la de totales (excluida)."""
    conceptos: List[ConceptoXLSX] = []
    for fila in range(encabezado + 1, totales):
        nombre = normalizar_texto(ws.cell(row=fila, column=COL_CONCEPTO).value)
        if nombre is None:
            continue
        crudo_asignacion = ws.cell(row=fila, column=COL_ASIGNACION).value
        crudo_deduccion = ws.cell(row=fila, column=COL_DEDUCCION).value

        if crudo_asignacion is not None:
            valor = a_float(crudo_asignacion, f"asignación de '{nombre}'", hoja, fila)
            tipo = "ASIGNACION"
        elif crudo_deduccion is not None:
            valor = a_float(crudo_deduccion, f"deducción de '{nombre}'", hoja, fila)
            tipo = "DEDUCCION"
        else:
            # Fila de concepto sin monto en ninguna columna: no aporta detalle.
            continue

        conceptos.append(
            ConceptoXLSX(
                nombre_original=nombre,
                nombre_normalizado=normalizar_concepto(nombre),
                tipo=tipo,
                valor=valor,
                fila=fila,
            )
        )
    return conceptos


def parsear_hoja_datos(ws: Worksheet) -> Dict[str, DatosMaestroEmpleado]:
    """Parsear la hoja DATOS como fuente maestra por cédula.

    Retorna dict: cedula_normalizada -> DatosMaestroEmpleado
    """
    datos: Dict[str, DatosMaestroEmpleado] = {}

    # Saltar filas 1-3 (títulos), fila 4 = headers, datos desde fila 5
    for fila in range(5, ws.max_row + 1):
        cedula_cruda = ws.cell(row=fila, column=DATOS_COL_CEDULA).value
        if cedula_cruda is None:
            # Fila vacía en columna B = fin de datos
            break

        cedula = normalizar_cedula(cedula_cruda, "DATOS")

        # Fecha de ingreso (col F)
        fecha_ingreso = None
        fecha_cruda = ws.cell(row=fila, column=DATOS_COL_FECHA_INGRESO).value
        if fecha_cruda is not None:
            try:
                fecha_ingreso = a_fecha(fecha_cruda, "fecha de ingreso (col F)", "DATOS")
            except ValueError:
                pass  # Ignorar fechas inválidas

        # Sueldos (col G, H)
        sueldo_1ra = a_decimal(
            ws.cell(row=fila, column=DATOS_COL_SUELDO_1RA).value,
            "sueldo 1ra qna", "DATOS", fila
        )
        sueldo_2da = a_decimal(
            ws.cell(row=fila, column=DATOS_COL_SUELDO_2DA).value,
            "sueldo 2da qna", "DATOS", fila
        )

        # Primas (col K, L, M)
        prima_prof = a_decimal(
            ws.cell(row=fila, column=DATOS_COL_PRIMA_PROF).value,
            "prima profesionalización", "DATOS", fila
        )
        prima_ant = a_decimal(
            ws.cell(row=fila, column=DATOS_COL_PRIMA_ANT).value,
            "prima antigüedad", "DATOS", fila
        )
        prima_hijo = a_decimal(
            ws.cell(row=fila, column=DATOS_COL_PRIMA_HIJO).value,
            "prima por hijo", "DATOS", fila
        )

        # Tipo nómina (col E) y cuenta (col D)
        tipo_nomina = normalizar_texto(ws.cell(row=fila, column=DATOS_COL_TIPO_NOMINA).value)
        cuenta = normalizar_texto(ws.cell(row=fila, column=DATOS_COL_CUENTA).value)
        tipo_empleado = _derivar_tipo_empleado(tipo_nomina)

        datos[cedula] = DatosMaestroEmpleado(
            cedula=cedula,
            fecha_ingreso=fecha_ingreso,
            sueldo_1ra=sueldo_1ra,
            sueldo_2da=sueldo_2da,
            prima_prof=prima_prof,
            prima_ant=prima_ant,
            prima_hijo=prima_hijo,
            tipo_nomina=tipo_nomina,
            cuenta=cuenta,
            tipo_empleado=tipo_empleado,
        )

    return datos


def parsear_hoja(ws: Worksheet, hoja: str, datos_maestros: Dict[str, DatosMaestroEmpleado]) -> ReciboXLSX:
    """Parsear una hoja del libro a ReciboXLSX.

    Lanza HojaVacia si la hoja no tiene datos de empleado y ValueError si
    tiene datos pero están incompletos o corruptos.

    Args:
        ws: Worksheet a parsear
        hoja: Nombre de la hoja
        datos_maestros: Dict cedula -> DatosMaestroEmpleado desde hoja DATOS
    """
    nombre_completo = normalizar_texto(ws.cell(row=FILA_PERSONA, column=3).value)
    cedula_cruda = ws.cell(row=FILA_PERSONA, column=7).value

    if nombre_completo is None and cedula_cruda is None:
        raise HojaVacia(f"Hoja '{hoja}': sin datos de empleado (sin nombre ni cédula)")
    if nombre_completo is None:
        raise ValueError(f"Hoja '{hoja}': nombre del empleado (C7) faltante")

    cedula = normalizar_cedula(cedula_cruda, hoja)
    tipo_nomina = normalizar_texto(ws.cell(row=FILA_IDENTIDAD, column=3).value)
    if tipo_nomina is None:
        raise ValueError(f"Hoja '{hoja}': tipo de nómina (C6) faltante")

    # fecha_ingreso: prioridad 1 = hoja individual (F6, col 6), prioridad 2 = DATOS
    # Nota: en el archivo real F6 tiene la etiqueta "CEDULA DE IDENTIDAD:",
    # por lo que el valor real viene de DATOS.
    fecha_ingreso = None
    fecha_ingreso_cruda = ws.cell(row=FILA_IDENTIDAD, column=6).value  # F6
    if fecha_ingreso_cruda is not None:
        try:
            fecha_ingreso = a_fecha(fecha_ingreso_cruda, "fecha de ingreso (F6)", hoja)
        except ValueError:
            pass

    # Fallback a DATOS si no hay en la hoja individual
    if fecha_ingreso is None and cedula in datos_maestros:
        fecha_ingreso = datos_maestros[cedula].fecha_ingreso

    fecha_emision_cruda = ws.cell(row=FILA_FECHA_EMISION, column=7).value
    if fecha_emision_cruda is None:
        raise ValueError(f"Hoja '{hoja}': fecha de emisión (G4) faltante")

    encabezado, totales, periodo_fila = _localizar_filas(ws, hoja)
    conceptos = _leer_conceptos(ws, hoja, encabezado, totales)
    if not conceptos:
        raise ValueError(f"Hoja '{hoja}': no se encontraron conceptos entre filas {encabezado + 1} y {totales}")

    fecha_inicio_cruda = ws.cell(row=periodo_fila, column=3).value
    fecha_fin_cruda = ws.cell(row=periodo_fila, column=5).value
    if fecha_inicio_cruda is None or fecha_fin_cruda is None:
        raise ValueError(f"Hoja '{hoja}': fechas del período (fila {periodo_fila}) faltantes")

    # Enriquecer con datos de DATOS si están disponibles
    sueldo_base = None
    prima_prof = None
    prima_ant = None
    prima_hijo = None
    tipo_empleado = None

    if cedula in datos_maestros:
        dm = datos_maestros[cedula]
        sueldo_base = dm.sueldo_base
        prima_prof = dm.prima_prof
        prima_ant = dm.prima_ant
        prima_hijo = dm.prima_hijo
        tipo_empleado = dm.tipo_empleado
        # Si tipo_nomina no vino en la hoja individual, usar el de DATOS
        if not tipo_nomina and dm.tipo_nomina:
            tipo_nomina = dm.tipo_nomina

    return ReciboXLSX(
        hoja=hoja,
        institucion=normalizar_texto(ws.cell(row=FILA_INSTITUCION, column=1).value),
        departamento=normalizar_texto(ws.cell(row=FILA_DEPARTAMENTO, column=1).value),
        tipo_nomina=tipo_nomina,
        fecha_ingreso=fecha_ingreso,
        fecha_emision=a_fecha(fecha_emision_cruda, "fecha de emisión (G4)", hoja),
        nombre_completo=nombre_completo,
        cedula=cedula,
        conceptos=conceptos,
        total_asignaciones=a_float(ws.cell(row=totales, column=COL_ASIGNACION).value, "total asignaciones", hoja, totales),
        total_deducciones=a_float(ws.cell(row=totales, column=COL_DEDUCCION).value, "total deducciones", hoja, totales),
        neto=a_float(ws.cell(row=periodo_fila, column=7).value, "neto a cobrar", hoja, periodo_fila),
        periodo_inicio=a_fecha(fecha_inicio_cruda, "fecha inicio del período", hoja),
        periodo_fin=a_fecha(fecha_fin_cruda, "fecha fin del período", hoja),
        sueldo_base=sueldo_base,
        prima_profesionalizacion=prima_prof,
        prima_antiguedad=prima_ant,
        prima_hijo=prima_hijo,
        tipo_empleado=tipo_empleado,
    )


def parsear_recibos_xlsx(contenido: bytes) -> ResultadoParseo:
    """Parsear el libro completo: una hoja = un recibo.

    Las hojas vacías se omiten (quedan en `hojas_omitidas`) y las hojas con
    datos corruptos se reportan en `errores` sin abortar el resto.
    Se omiten automáticamente las hojas que no son recibos (DATOS, PARAMETROS, INDICE, etc.).
    """
    workbook = openpyxl.load_workbook(io.BytesIO(contenido), data_only=True)

    # 1. Primero parsear hoja DATOS como fuente maestra
    datos_maestros: Dict[str, DatosMaestroEmpleado] = {}
    if "DATOS" in workbook.sheetnames:
        ws_datos = workbook["DATOS"]
        datos_maestros = parsear_hoja_datos(ws_datos)

    resultado = ResultadoParseo()
    for nombre_hoja in workbook.sheetnames:
        # Omitir hojas que no son recibos individuales
        if nombre_hoja.upper() in HOJAS_NO_RECIBO:
            resultado.hojas_omitidas.append(nombre_hoja)
            continue
        ws = workbook[nombre_hoja]
        try:
            resultado.recibos.append(parsear_hoja(ws, nombre_hoja, datos_maestros))
        except HojaVacia:
            resultado.hojas_omitidas.append(nombre_hoja)
        except ValueError as exc:
            resultado.errores.append(ErrorParseo(hoja=nombre_hoja, mensaje=str(exc)))
    return resultado