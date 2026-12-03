"""
Tests unitarios para PDFGenerator.
"""
import pytest
from decimal import Decimal
from datetime import date
from pathlib import Path

from app.services.pdf_generator import PDFGenerator


class TestPDFGenerator:
    """Tests del generador de PDF."""

    @pytest.fixture
    def generator(self, tmp_path):
        return PDFGenerator(output_dir=str(tmp_path / "pdfs"))

    @pytest.fixture
    def mock_data(self):
        """Datos mock para generar PDF de prueba."""
        class MockRecibo:
            id = 1
            empleado_id = 1
            periodo_id = 1
            fecha_emision = date.today()
            total_asignaciones = Decimal("1500.00")
            total_deducciones = Decimal("300.00")
            neto_a_cobrar = Decimal("1200.00")
            ajuste_centavos = Decimal("0.00")
            hash_contenido = "abc123def456789"
            creado_en = date.today()

        class MockEmpleado:
            cedula = "12345678"
            nombres = "Juan Carlos"
            apellidos = "Pérez González"
            cargo = "Analista Administrativo"
            departamento = "DIRECCIÓN DE TALENTO HUMANO"
            tipo_nomina = "ADMINISTRATIVOS"
            fecha_ingreso = date(2020, 1, 15)

        class MockPeriodo:
            anio = 2025
            mes = 1
            quincena = 1
            @property
            def nombre(self):
                return "1ª Quincena Enero 2025"

        detalles = [
            {"concepto_nombre": "Sueldo Base", "concepto_tipo": "ASIGNACION", "valor": Decimal("1000.00")},
            {"concepto_nombre": "Prima Profesionalización", "concepto_tipo": "ASIGNACION", "valor": Decimal("200.00")},
            {"concepto_nombre": "Prima Antigüedad", "concepto_tipo": "ASIGNACION", "valor": Decimal("300.00")},
            {"concepto_nombre": "Seguro Social (IVSS)", "concepto_tipo": "DEDUCCION", "valor": Decimal("120.00")},
            {"concepto_nombre": "Faov", "concepto_tipo": "DEDUCCION", "valor": Decimal("80.00")},
            {"concepto_nombre": "Fondo Jubilaciones", "concepto_tipo": "DEDUCCION", "valor": Decimal("100.00")},
        ]

        return MockRecibo(), MockEmpleado(), MockPeriodo(), detalles

    @pytest.mark.asyncio
    async def test_generar_recibo_pdf(self, generator, mock_data, tmp_path):
        recibo, empleado, periodo, detalles = mock_data
        
        pdf_path = await generator.generar_recibo_pdf(recibo, empleado, periodo, detalles)
        
        # Verificar que el archivo existe
        assert Path(pdf_path).exists()
        assert pdf_path.endswith(".pdf")
        
        # Verificar tamaño razonable (> 1KB)
        size = Path(pdf_path).stat().st_size
        assert size > 1024

    @pytest.mark.asyncio
    async def test_generar_recibo_con_ajuste(self, generator, mock_data):
        recibo, empleado, periodo, detalles = mock_data
        
        # Modificar para tener ajuste
        recibo.ajuste_centavos = Decimal("0.02")
        recibo.neto_a_cobrar = Decimal("1200.02")
        
        pdf_path = await generator.generar_recibo_pdf(recibo, empleado, periodo, detalles)
        
        assert Path(pdf_path).exists()

    @pytest.mark.asyncio
    async def test_formato_moneda(self, generator):
        assert generator._formato_moneda(Decimal("1000")) == "1.000,00"
        assert generator._formato_moneda(Decimal("1000.50")) == "1.000,50"
        assert generator._formato_moneda(Decimal("0.01")) == "0,01"
        assert generator._formato_moneda(Decimal("1234567.89")) == "1.234.567,89"

    @pytest.mark.asyncio
    async def test_formato_fecha(self, generator):
        assert generator._formato_fecha(date(2025, 1, 15)) == "15/01/2025"
        assert generator._formato_fecha(date(2025, 12, 31)) == "31/12/2025"

    @pytest.mark.asyncio
    async def test_meses_espanol(self, generator):
        assert generator._meses_espanol(1) == "Enero"
        assert generator._meses_espanol(6) == "Junio"
        assert generator._meses_espanol(12) == "Diciembre"

    @pytest.mark.asyncio
    async def test_nombre_quincena(self, generator):
        assert generator._nombre_quincena(1) == "Primera Quincena"
        assert generator._nombre_quincena(2) == "Segunda Quincena"

    @pytest.mark.asyncio
    async def test_test_generar_ejemplo(self, generator):
        """Test del método de ejemplo integrado."""
        pdf_path = await generator.test_generar_ejemplo()
        
        assert Path(pdf_path).exists()
        assert "recibo_" in pdf_path


class TestPDFGeneratorEstructura:
    """Tests de estructura del PDF generado."""

    @pytest.fixture
    def mock_data(self):
        """Datos mock para generar PDF de prueba."""
        class MockRecibo:
            id = 1
            empleado_id = 1
            periodo_id = 1
            fecha_emision = date.today()
            total_asignaciones = Decimal("1500.00")
            total_deducciones = Decimal("300.00")
            neto_a_cobrar = Decimal("1200.00")
            ajuste_centavos = Decimal("0.00")
            hash_contenido = "abc123def456789"
            creado_en = date.today()

        class MockEmpleado:
            cedula = "12345678"
            nombres = "Juan Carlos"
            apellidos = "Pérez González"
            cargo = "Analista Administrativo"
            departamento = "DIRECCIÓN DE TALENTO HUMANO"
            tipo_nomina = "ADMINISTRATIVOS"
            fecha_ingreso = date(2020, 1, 15)

        class MockPeriodo:
            anio = 2025
            mes = 1
            quincena = 1
            @property
            def nombre(self):
                return "1ª Quincena Enero 2025"

        detalles = [
            {"concepto_nombre": "Sueldo Base", "concepto_tipo": "ASIGNACION", "valor": Decimal("1000.00")},
            {"concepto_nombre": "Prima Profesionalización", "concepto_tipo": "ASIGNACION", "valor": Decimal("200.00")},
            {"concepto_nombre": "Prima Antigüedad", "concepto_tipo": "ASIGNACION", "valor": Decimal("300.00")},
            {"concepto_nombre": "Seguro Social (IVSS)", "concepto_tipo": "DEDUCCION", "valor": Decimal("120.00")},
            {"concepto_nombre": "Faov", "concepto_tipo": "DEDUCCION", "valor": Decimal("80.00")},
            {"concepto_nombre": "Fondo Jubilaciones", "concepto_tipo": "DEDUCCION", "valor": Decimal("100.00")},
        ]

        return MockRecibo(), MockEmpleado(), MockPeriodo(), detalles

    @pytest.mark.asyncio
    async def test_pdf_contiene_datos_empleado(self, generator, mock_data):
        """Verificar que el PDF contiene los datos esperados."""
        recibo, empleado, periodo, detalles = mock_data
        
        pdf_path = await generator.generar_recibo_pdf(recibo, empleado, periodo, detalles)
        
        # Leer PDF y verificar contenido básico
        import pdfplumber
        
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() or ""
            
            # Verificar elementos clave
            assert "CONSEJO LEGISLATIVO" in text
            assert "DIRECCIÓN DE TALENTO HUMANO" in text
            assert "RECIBO DE PAGO DE NÓMINA" in text
            assert empleado.cedula in text
            assert empleado.nombres in text
            assert empleado.apellidos in text
            assert "Sueldo Base" in text
            assert "Prima Profesionalización" in text
            assert "NETO A COBRAR" in text
            assert "1.200,00" in text or "1200,00" in text  # Formato moneda

    @pytest.mark.asyncio
    async def test_pdf_multiples_paginas_si_muchos_conceptos(self, generator):
        """Verificar que maneja muchos conceptos."""
        class MockRecibo:
            id = 1
            empleado_id = 1
            periodo_id = 1
            fecha_emision = date.today()
            total_asignaciones = Decimal("5000.00")
            total_deducciones = Decimal("1000.00")
            neto_a_cobrar = Decimal("4000.00")
            ajuste_centavos = Decimal("0.00")
            hash_contenido = "hash123"
            creado_en = date.today()

        class MockEmpleado:
            cedula = "11111111"
            nombres = "Test"
            apellidos = "Usuario"
            cargo = "Cargo"
            departamento = "Depto"
            tipo_nomina = "ADMINISTRATIVOS"
            fecha_ingreso = date(2020, 1, 1)

        class MockPeriodo:
            anio = 2025
            mes = 1
            quincena = 1
            @property
            def nombre(self):
                return "1ª Quincena Enero 2025"

        # Muchos conceptos
        detalles = []
        for i in range(30):
            detalles.append({
                "concepto_nombre": f"Concepto {i}",
                "concepto_tipo": "ASIGNACION" if i % 2 == 0 else "DEDUCCION",
                "valor": Decimal("100.00"),
            })

        pdf_path = await generator.generar_recibo_pdf(
            MockRecibo(), MockEmpleado(), MockPeriodo(), detalles
        )
        
        assert Path(pdf_path).exists()
        
        # Verificar que tiene múltiples páginas si es necesario
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            # Debe tener al menos 1 página
            assert len(pdf.pages) >= 1