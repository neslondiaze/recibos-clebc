"""
Tests unitarios para CargaService.
Solo persistencia cruda - SIN cálculos automáticos.
"""
import pytest
import pandas as pd
import io
from decimal import Decimal
from datetime import date
from sqlalchemy import select

from app.services.cargas_service import CargaService
from app.models.carga import CargaMasiva, EstadoCarga
from app.models.empleado import Empleado
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.concepto import Concepto, TipoConcepto
from app.models.recibo import Recibo, EstadoRecibo, ReciboDetalle


class TestCargaServiceParsers:
    """Tests de parsers de archivos."""

    @pytest.mark.asyncio
    async def test_parsear_csv(self, db_session):
        service = CargaService(db_session)
        
        csv_content = b"cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,sueldo_base\n11111111,Juan,Perez,ADMINISTRATIVOS,2023-01-01,1000\n"
        
        df, mapeo = await service.parsear_archivo(csv_content, "CSV")
        
        assert len(df) == 1
        assert "cedula" in mapeo
        assert mapeo["cedula"] == "cedula"
        assert mapeo["nombres"] == "nombres"

    @pytest.mark.asyncio
    async def test_parsear_xlsx(self, db_session):
        service = CargaService(db_session)
        
        # Crear XLSX en memoria
        df_orig = pd.DataFrame({
            "cedula": ["22222222"],
            "nombres": ["Ana"],
            "apellidos": ["Gomez"],
            "tipo_nomina": ["OBREROS FIJOS"],
            "fecha_ingreso": ["2022-06-15"],
            "sueldo_base": [800],
        })
        
        buffer = io.BytesIO()
        df_orig.to_excel(buffer, index=False)
        xlsx_bytes = buffer.getvalue()
        
        df, mapeo = await service.parsear_archivo(xlsx_bytes, "XLSX")
        
        assert len(df) == 1
        assert df.iloc[0]["cedula"] == "22222222"

    @pytest.mark.asyncio
    async def test_detectar_tipo_carga_empleados(self, db_session):
        service = CargaService(db_session)
        
        columnas = ["cedula", "nombres", "apellidos", "tipo_nomina", "fecha_ingreso"]
        tipo = service._detectar_tipo_carga(columnas)
        
        assert tipo == "empleados"

    @pytest.mark.asyncio
    async def test_detectar_tipo_carga_recibos(self, db_session):
        service = CargaService(db_session)
        
        columnas = ["cedula", "periodo_anio", "periodo_mes", "periodo_quincena", "concepto_codigo", "concepto_valor"]
        tipo = service._detectar_tipo_carga(columnas)
        
        assert tipo == "recibos"


class TestCargaServiceValidacion:
    """Tests de validación de filas."""

    @pytest.mark.asyncio
    async def test_validar_fila_empleado_valida(self, db_session):
        service = CargaService(db_session)
        
        mapeo = {
            "cedula": "cedula",
            "nombres": "nombres",
            "apellidos": "apellidos",
            "tipo_nomina": "tipo_nomina",
            "fecha_ingreso": "fecha_ingreso",
            "sueldo_base": "sueldo_base",
        }
        
        fila = {
            "cedula": "33333333",
            "nombres": "Carlos",
            "apellidos": "Ruiz",
            "tipo_nomina": "ADMINISTRATIVOS",
            "fecha_ingreso": "2023-01-01",
            "sueldo_base": "1000",
        }
        
        valido, errores, datos = await service._validar_fila_empleado(fila, mapeo, 2)
        
        assert valido is True
        assert errores == []
        assert datos["cedula"] == "33333333"
        assert datos["sueldo_base"] == Decimal("1000")

    @pytest.mark.asyncio
    async def test_validar_fila_empleado_cedula_duplicada(self, db_session, test_empleado):
        service = CargaService(db_session)
        
        mapeo = {
            "cedula": "cedula",
            "nombres": "nombres",
            "apellidos": "apellidos",
            "tipo_nomina": "tipo_nomina",
            "fecha_ingreso": "fecha_ingreso",
        }
        
        fila = {
            "cedula": "12345678",  # Ya existe
            "nombres": "Otro",
            "apellidos": "Nombre",
            "tipo_nomina": "ADMINISTRATIVOS",
            "fecha_ingreso": "2023-01-01",
        }
        
        valido, errores, _ = await service._validar_fila_empleado(fila, mapeo, 2)
        
        assert valido is False
        assert any("ya existe" in e or "ya registrada" in e for e in errores)

    @pytest.mark.asyncio
    async def test_validar_fila_empleado_sueldo_negativo(self, db_session):
        service = CargaService(db_session)
        
        mapeo = {
            "cedula": "cedula",
            "nombres": "nombres",
            "apellidos": "apellidos",
            "tipo_nomina": "tipo_nomina",
            "fecha_ingreso": "fecha_ingreso",
            "sueldo_base": "sueldo_base",
        }
        
        fila = {
            "cedula": "44444444",
            "nombres": "Test",
            "apellidos": "Negativo",
            "tipo_nomina": "ADMINISTRATIVOS",
            "fecha_ingreso": "2023-01-01",
            "sueldo_base": "-500",
        }
        
        valido, errores, _ = await service._validar_fila_empleado(fila, mapeo, 2)
        
        assert valido is False
        assert any("negativo" in e for e in errores)

    @pytest.mark.asyncio
    async def test_validar_fila_recibo_valida(self, db_session, test_empleado, test_periodo, test_conceptos):
        service = CargaService(db_session)
        
        mapeo = {
            "cedula": "cedula",
            "periodo_anio": "periodo_anio",
            "periodo_mes": "periodo_mes",
            "periodo_quincena": "periodo_quincena",
            "concepto_codigo": "concepto_codigo",
            "concepto_valor": "concepto_valor",
        }
        
        fila = {
            "cedula": "12345678",
            "periodo_anio": "2024",
            "periodo_mes": "1",
            "periodo_quincena": "1",
            "concepto_codigo": "IVSS",
            "concepto_valor": "120",
        }
        
        valido, errores, datos = await service._validar_fila_recibo(fila, mapeo, 2)
        
        assert valido is True
        assert datos["empleado_id"] == test_empleado.id
        assert datos["periodo_id"] == test_periodo.id
        assert datos["concepto_codigo"] == "IVSS"
        assert datos["valor"] == Decimal("120")


class TestCargaServiceFuzzyMatching:
    """Tests de matching fuzzy para empleados."""

    @pytest.mark.asyncio
    async def test_buscar_similares_cedula(self, db_session, test_empleado):
        service = CargaService(db_session)
        emp_service = service.empleado_service
        
        # Búsqueda exacta
        resultados = await emp_service.buscar_similares(cedula="12345678")
        assert len(resultados) == 1
        assert resultados[0][1] == 100
        
        # Búsqueda parcial
        resultados = await emp_service.buscar_similares(cedula="12345")
        assert len(resultados) >= 1

    @pytest.mark.asyncio
    async def test_buscar_similares_nombre(self, db_session, test_empleado):
        service = CargaService(db_session)
        emp_service = service.empleado_service
        
        resultados = await emp_service.buscar_similares(nombre="Pérez Juan")
        assert len(resultados) >= 1
        assert resultados[0][0].id == test_empleado.id
        assert resultados[0][1] > 70


class TestCargaServiceProcesamiento:
    """Tests de procesamiento completo de carga."""

    @pytest.mark.asyncio
    async def test_procesar_carga_empleados_sin_calcular_primas(self, db_session, tmp_path):
        """Procesar carga de empleados NO calcula primas - guarda raw data."""
        service = CargaService(db_session)
        
        # Crear archivo CSV
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,sueldo_base
55555555,Pedro,Martinez,ADMINISTRATIVOS,2023-01-01,1000
66666666,Laura,Fernandez,OBREROS FIJOS,2022-06-15,800
"""
        csv_file = tmp_path / "carga_empleados.csv"
        csv_file.write_text(csv_content)
        
        # Crear registro de carga
        carga = CargaMasiva(
            archivo_original=str(csv_file),
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)
        
        # Procesar
        resultado = await service.procesar_carga(carga.id)
        
        assert resultado["exitosos"] == 2
        assert resultado["fallidos"] == 0
        assert resultado["tipo"] == "empleados"
        
        # Verificar en BD - primas deben ser 0 (no calculadas)
        await db_session.refresh(carga)
        assert carga.estado == EstadoCarga.COMPLETADO
        assert carga.registros_exitosos == 2
        
        # Verificar empleados creados con primas = 0
        result = await db_session.execute(
            select(Empleado).where(Empleado.cedula.in_(["55555555", "66666666"]))
        )
        empleados = result.scalars().all()
        assert len(empleados) == 2
        for emp in empleados:
            assert emp.prima_antiguedad == 0
            assert emp.prima_profesionalizacion == 0
            assert emp.prima_hijo == 0

    @pytest.mark.asyncio
    async def test_procesar_carga_con_errores(self, db_session, tmp_path, test_empleado):
        service = CargaService(db_session)
        
        # CSV con error (cédula duplicada)
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,sueldo_base
12345678,Duplicado,Error,ADMINISTRATIVOS,2023-01-01,1000
77777777,Valido,Correcto,ADMINISTRATIVOS,2023-01-01,1000
"""
        csv_file = tmp_path / "carga_errores.csv"
        csv_file.write_text(csv_content)
        
        carga = CargaMasiva(
            archivo_original=str(csv_file),
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)
        
        resultado = await service.procesar_carga(carga.id)
        
        assert resultado["exitosos"] == 1
        assert resultado["fallidos"] == 1
        
        await db_session.refresh(carga)
        assert carga.estado == EstadoCarga.FALLIDO
        assert carga.registros_con_error == 1


class TestCargaServiceReporteErrores:
    """Tests de reporte de errores con sugerencias."""

    @pytest.mark.asyncio
    async def test_generar_reporte_sugerencias_empleados(self, db_session, tmp_path, test_empleado):
        """Test reporte de sugerencias para carga de EMPLEADOS."""
        service = CargaService(db_session)
        
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,sueldo_base
12345678,Duplicado,Error,ADMINISTRATIVOS,2023-01-01,1000
99999999,NoExiste,Empleado,ADMINISTRATIVOS,2023-01-01,1000
88888888,Fecha,Invalida,ADMINISTRATIVOS,fecha-mala,1000
"""
        csv_file = tmp_path / "carga_sugerencias_empleados.csv"
        csv_file.write_text(csv_content)
        
        carga = CargaMasiva(
            archivo_original=str(csv_file),
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)
        
        await service.procesar_carga(carga.id)
        
        sugerencias = await service.generar_reporte_sugerencias(carga.id)
        
        # Para carga de empleados:
        # - Fila 1: cédula duplicada (test_empleado ya existe con 12345678)
        # - Fila 2: válida (nuevo empleado)
        # - Fila 3: formato fecha inválido
        assert "cedula_duplicada" in sugerencias
        assert "formato_fecha" in sugerencias
        assert len(sugerencias["cedula_duplicada"]) == 1
        assert len(sugerencias["formato_fecha"]) == 1

    @pytest.mark.asyncio
    async def test_generar_reporte_sugerencias_recibos_upsert(self, db_session, tmp_path, test_empleado, test_periodo, test_conceptos):
        """Test reporte de sugerencias para carga de RECIBOS con upsert."""
        service = CargaService(db_session)
        
        # CSV con columnas de recibo + datos de empleado para upsert
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,cargo,periodo_anio,periodo_mes,periodo_quincena,concepto_codigo,concepto_valor
12345678,Juan,Pérez,ADMINISTRATIVOS,2020-01-15,Analista,2024,1,1,IVSS,120
99999999,Nuevo,Empleado,OBREROS FIJOS,2023-01-01,Operario,2024,1,1,IVSS,100
88888888,Otro,Nuevo,ADMINISTRATIVOS,2022-06-15,Asistente,2024,1,1,IVSS,80
"""
        csv_file = tmp_path / "carga_sugerencias_recibos.csv"
        csv_file.write_text(csv_content)
        
        carga = CargaMasiva(
            archivo_original=str(csv_file),
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)
        
        await service.procesar_carga(carga.id)
        
        sugerencias = await service.generar_reporte_sugerencias(carga.id)
        
        # Con upsert, los empleados 99999999 y 88888888 se crean automáticamente
        # No debe haber error "empleado_no_encontrado"
        assert "empleado_no_encontrado" in sugerencias
        assert len(sugerencias["empleado_no_encontrado"]) == 0  # Upsert elimina este error
        # Todos los registros deben procesarse exitosamente
        assert len(sugerencias.get("otros", [])) == 0