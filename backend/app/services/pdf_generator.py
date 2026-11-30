"""
Generador de PDF - Motor exacto según plantilla RECIBOS.xlsx.
Compatible con reportlab y weasyprint.
"""
from datetime import date
from typing import List, Dict, Any, Optional
from decimal import Decimal
from pathlib import Path
import os
import sqlite3
import hashlib
import hmac
import json
import qrcode
from io import BytesIO
import base64

# ReportLab (motor principal)
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import mm, cm, inch
from reportlab.lib.colors import HexColor, black, white, grey
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, KeepTogether, HRFlowable, Image
)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfgen import canvas
from reportlab.lib import colors

from app.core.config import settings


class PDFGenerator:
    """
    Generador de PDF para recibos de pago.
    Plantilla visual exacta basada en RECIBOS.xlsx del CLEBC.
    """

    def __init__(self, output_dir: str = "/tmp/recibos_pdf", logo_path: Optional[str] = None):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logo_path = logo_path

        # Colores institucionales CLEBC
        self.color_azul_oscuro = HexColor("#003366")
        self.color_azul_medio = HexColor("#0056a0")
        self.color_azul_claro = HexColor("#e8f0fe")
        self.color_gris_claro = HexColor("#f5f5f5")
        self.color_gris_medio = HexColor("#cccccc")
        self.color_rojo = HexColor("#cc0000")
        self.color_verde = HexColor("#006600")

        # Fuentes
        self.font_regular = "Helvetica"
        self.font_bold = "Helvetica-Bold"
        self.font_italic = "Helvetica-Oblique"

        # Estilos de párrafo
        self.estilos = getSampleStyleSheet()
        self._configurar_estilos()

    def _configurar_estilos(self):
        """Configurar estilos de párrafo personalizados."""
        self.estilos.add(ParagraphStyle(
            name='TituloInstitucion',
            fontName=self.font_bold,
            fontSize=11,
            leading=13,
            alignment=TA_CENTER,
            textColor=self.color_azul_oscuro,
            spaceAfter=2,
        ))

        self.estilos.add(ParagraphStyle(
            name='SubtituloInstitucion',
            fontName=self.font_regular,
            fontSize=8,
            leading=10,
            alignment=TA_CENTER,
            textColor=self.color_azul_medio,
            spaceAfter=6,
        ))

        self.estilos.add(ParagraphStyle(
            name='TituloRecibo',
            fontName=self.font_bold,
            fontSize=13,
            leading=16,
            alignment=TA_CENTER,
            textColor=self.color_azul_oscuro,
            spaceBefore=4,
            spaceAfter=8,
        ))

        self.estilos.add(ParagraphStyle(
            name='CampoLabel',
            fontName=self.font_bold,
            fontSize=8,
            leading=10,
            alignment=TA_LEFT,
            textColor=black,
        ))

        self.estilos.add(ParagraphStyle(
            name='CampoValor',
            fontName=self.font_regular,
            fontSize=8,
            leading=10,
            alignment=TA_LEFT,
            textColor=black,
        ))

        self.estilos.add(ParagraphStyle(
            name='TablaHeader',
            fontName=self.font_bold,
            fontSize=7,
            leading=9,
            alignment=TA_CENTER,
            textColor=white,
        ))

        self.estilos.add(ParagraphStyle(
            name='TablaCelda',
            fontName=self.font_regular,
            fontSize=7,
            leading=9,
            alignment=TA_LEFT,
            textColor=black,
        ))

        self.estilos.add(ParagraphStyle(
            name='TablaCeldaNum',
            fontName=self.font_regular,
            fontSize=7,
            leading=9,
            alignment=TA_RIGHT,
            textColor=black,
        ))

        self.estilos.add(ParagraphStyle(
            name='TablaCeldaCentro',
            fontName=self.font_regular,
            fontSize=7,
            leading=9,
            alignment=TA_CENTER,
            textColor=black,
        ))

        self.estilos.add(ParagraphStyle(
            name='TotalLabel',
            fontName=self.font_bold,
            fontSize=9,
            leading=11,
            alignment=TA_RIGHT,
            textColor=self.color_azul_oscuro,
        ))

        self.estilos.add(ParagraphStyle(
            name='TotalValor',
            fontName=self.font_bold,
            fontSize=10,
            leading=12,
            alignment=TA_RIGHT,
            textColor=self.color_azul_oscuro,
        ))

        self.estilos.add(ParagraphStyle(
            name='PiePagina',
            fontName=self.font_italic,
            fontSize=6,
            leading=8,
            alignment=TA_CENTER,
            textColor=grey,
        ))

    def _formato_moneda(self, valor: Decimal) -> str:
        """Formatear valor monetario con separador de miles y 2 decimales."""
        return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _formato_fecha(self, fecha: date) -> str:
        """Formatear fecha DD/MM/YYYY."""
        return fecha.strftime("%d/%m/%Y")

    def _generar_verification_code(self, recibo, empleado, periodo) -> str:
        """Generar código de verificación HMAC-SHA256 con SECRET_KEY (igual que HTML)."""
        secret_key = settings.SECRET_KEY.get_secret_value() if hasattr(settings.SECRET_KEY, 'get_secret_value') else str(settings.SECRET_KEY)
        verification_data = f"{recibo.id}-{recibo.empleado_id}-{recibo.periodo_id}-{recibo.neto_a_cobrar}-{recibo.creado_en}"
        return hmac.new(
            secret_key.encode(),
            verification_data.encode(),
            hashlib.sha256
        ).hexdigest()[:16].upper()

    def _generar_qr_base64(self, recibo, empleado, periodo, verification_code) -> str:
        """Generar QR code en base64 con los datos requeridos."""
        qr_data = {
            "empleado": f"{empleado.nombres} {empleado.apellidos}",
            "recibo_numero": recibo.id,
            "quincena": periodo.nombre,
            "fecha_emision": recibo.fecha_emision.strftime('%d/%m/%Y') if recibo.fecha_emision else 'N/A',
            "verification_code": verification_code,
            "hash": recibo.hash_contenido if recibo.hash_contenido else 'N/A'
        }
        qr_json = json.dumps(qr_data, separators=(',', ':'), ensure_ascii=False)
        qr = qrcode.QRCode(version=None, box_size=6, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(qr_json)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        qr_buffer = BytesIO()
        qr_img.save(qr_buffer, format='PNG')
        return base64.b64encode(qr_buffer.getvalue()).decode()

    def _meses_espanol(self, mes: int) -> str:
        meses = [
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]
        return meses[mes - 1]

    def _nombre_quincena(self, quincena: int) -> str:
        return "Primera Quincena" if quincena == 1 else "Segunda Quincena"

    # ===== LOGO INSTITUCIONAL =====

    def _rutas_logo_candidatas(self, logo_path: Optional[str]) -> List[Path]:
        """Construir rutas de archivo posibles para un logo configurado."""
        if not logo_path:
            return []

        valor = logo_path.strip()
        if not valor or valor.startswith(("http://", "https://")):
            return []

        ruta = valor.lstrip("/")
        base_cwd = Path.cwd()
        base_app = Path(__file__).resolve().parents[2]

        candidatas: List[Path] = []
        if ruta.startswith("storage/"):
            candidatas.extend([base_cwd / ruta, base_app / ruta])
        elif ruta.startswith("logos/"):
            candidatas.extend([
                base_cwd / "storage" / ruta,
                base_app / "storage" / ruta,
            ])
        else:
            candidatas.extend([
                base_cwd / ruta,
                base_app / ruta,
                base_cwd / "storage" / ruta,
                base_app / "storage" / ruta,
            ])
        return candidatas

    def _logo_configurado_en_bd(self) -> Optional[str]:
        """Leer logo_path desde la BD SQLite (fuente de configuración)."""
        url = getattr(settings, "DATABASE_URL", "") or ""
        if not url.startswith("sqlite"):
            return None

        ruta_db = url.split("///", 1)[-1] if "///" in url else url
        ruta_db = ruta_db.split("?", 1)[0]
        if not ruta_db or not Path(ruta_db).is_file():
            return None

        try:
            with sqlite3.connect(ruta_db) as conexion:
                fila = conexion.execute(
                    "SELECT valor FROM configuracion WHERE clave = 'logo_path'"
                ).fetchone()
            return fila[0] if fila and fila[0] else None
        except Exception:
            # Si la BD no está disponible o la tabla aún no existe,
            # se usa el logo estático de respaldo.
            return None

    def _resolver_logo(self) -> Optional[Path]:
        """Resolver el logo configurado con fallback a assets/logo.png."""
        logo_configurado = self.logo_path or self._logo_configurado_en_bd()
        candidatas = self._rutas_logo_candidatas(logo_configurado)

        # Fallback: logo estático del proyecto (solo formatos raster).
        candidatas.extend([
            Path.cwd() / "assets" / "logo.png",
            Path(__file__).resolve().parents[2] / "assets" / "logo.png",
            Path(__file__).resolve().parents[3] / "assets" / "logo.png",
        ])

        for ruta in candidatas:
            try:
                if ruta.is_file() and ruta.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                    return ruta
            except OSError:
                continue
        return None

    def _agregar_encabezado(self, story: List[Any]) -> None:
        """Agregar encabezado institucional con logo (si está disponible)."""
        textos = [
            Paragraph(
                "CONSEJO LEGISLATIVO DEL ESTADO BOLIVARIANO DE COJEDES",
                self.estilos['TituloInstitucion']
            ),
            Paragraph(
                "DIRECCIÓN DE TALENTO HUMANO",
                self.estilos['SubtituloInstitucion']
            ),
        ]

        logo = self._resolver_logo()
        if logo:
            try:
                imagen = Image(str(logo), width=22 * mm, height=22 * mm, kind='proportional')
                tabla_encabezado = Table(
                    [[imagen, textos]],
                    colWidths=[28 * mm, 152 * mm],
                )
                tabla_encabezado.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ALIGN', (0, 0), (0, 0), 'CENTER'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 0),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                    ('TOPPADDING', (0, 0), (-1, -1), 0),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
                ]))
                story.append(tabla_encabezado)
                return
            except Exception:
                # Si el archivo no es una imagen válida, continuar sin logo.
                pass

        story.extend(textos)

    async def generar_recibo_pdf(
        self,
        recibo,
        empleado,
        periodo,
        detalles: List[Dict[str, Any]],
    ) -> str:
        """
        Generar PDF individual del recibo.
        Retorna la ruta del archivo generado.
        """
        # Nombre de archivo
        filename = f"recibo_{empleado.cedula}_{periodo.anio}{periodo.mes:02d}Q{periodo.quincena}_{recibo.id}.pdf"
        filepath = self.output_dir / filename

        # Crear documento
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=10 * mm,
            bottomMargin=15 * mm,
        )

        story = []

        # ===== ENCABEZADO INSTITUCIONAL =====
        self._agregar_encabezado(story)
        story.append(Spacer(1, 4))

        # Línea separadora
        story.append(HRFlowable(width="100%", thickness=2, color=self.color_azul_oscuro))
        story.append(Spacer(1, 4))

        # ===== TÍTULO RECIBO =====
        story.append(Paragraph(
            "RECIBO DE PAGO DE NÓMINA",
            self.estilos['TituloRecibo']
        ))
        story.append(Paragraph(
            f"{self._nombre_quincena(periodo.quincena)} - {self._meses_espanol(periodo.mes)} de {periodo.anio}",
            self.estilos['SubtituloInstitucion']
        ))
        story.append(Spacer(1, 6))

        # ===== DATOS DEL EMPLEADO =====
        datos_empleado = [
            [
                Paragraph("<b>Cédula:</b>", self.estilos['CampoLabel']),
                Paragraph(empleado.cedula, self.estilos['CampoValor']),
                Paragraph("<b>Nombres:</b>", self.estilos['CampoLabel']),
                Paragraph(f"{empleado.nombres} {empleado.apellidos}", self.estilos['CampoValor']),
            ],
            [
                Paragraph("<b>Cargo:</b>", self.estilos['CampoLabel']),
                Paragraph(empleado.cargo or "—", self.estilos['CampoValor']),
                Paragraph("<b>Departamento:</b>", self.estilos['CampoLabel']),
                Paragraph(empleado.departamento, self.estilos['CampoValor']),
            ],
            [
                Paragraph("<b>Tipo Nómina:</b>", self.estilos['CampoLabel']),
                Paragraph(empleado.tipo_nomina, self.estilos['CampoValor']),
                Paragraph("<b>Fecha Ingreso:</b>", self.estilos['CampoLabel']),
                Paragraph(self._formato_fecha(empleado.fecha_ingreso), self.estilos['CampoValor']),
            ],
            [
                Paragraph("<b>Período:</b>", self.estilos['CampoLabel']),
                Paragraph(periodo.nombre, self.estilos['CampoValor']),
                Paragraph("<b>Fecha Emisión:</b>", self.estilos['CampoLabel']),
                Paragraph(self._formato_fecha(recibo.fecha_emision), self.estilos['CampoValor']),
            ],
        ]

        tabla_datos = Table(datos_empleado, colWidths=[25*mm, 55*mm, 25*mm, 65*mm])
        tabla_datos.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 3),
            ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ('GRID', (0, 0), (-1, -1), 0.5, self.color_gris_medio),
            ('BACKGROUND', (0, 0), (0, -1), self.color_gris_claro),
            ('BACKGROUND', (2, 0), (2, -1), self.color_gris_claro),
        ]))

        story.append(tabla_datos)
        story.append(Spacer(1, 8))

        # ===== CÓDIGO DE VERIFICACIÓN Y QR =====
        verification_code = self._generar_verification_code(recibo, empleado, periodo)
        qr_base64 = self._generar_qr_base64(recibo, empleado, periodo, verification_code)
        qr_img = Image(BytesIO(base64.b64decode(qr_base64)), width=30*mm, height=30*mm)

        qr_verif_data = [
            [
                Paragraph("<b>CÓDIGO DE VERIFICACIÓN</b>", self.estilos['CampoLabel']),
                Paragraph(f"<font face='Courier' size=9><b>{verification_code}</b></font>", self.estilos['CampoValor']),
                qr_img,
            ],
        ]
        qr_table = Table(qr_verif_data, colWidths=[50*mm, 50*mm, 40*mm])
        qr_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, 0), 'LEFT'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('ALIGN', (2, 0), (2, 0), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LINEBELOW', (0, 0), (-1, -1), 1, self.color_azul_oscuro),
        ]))
        story.append(qr_table)
        story.append(Spacer(1, 8))

        # ===== TABLA DE DETALLES (ASIGNACIONES Y DEDUCCIONES) =====
        # Separar asignaciones y deducciones
        asignaciones = [d for d in detalles if d["concepto_tipo"] == "ASIGNACION"]
        deducciones = [d for d in detalles if d["concepto_tipo"] == "DEDUCCION"]

        # Calcular máximas filas para balancear
        max_filas = max(len(asignaciones), len(deducciones))

        # Preparar datos de tabla combinada
        header = [
            Paragraph("<b>CONCEPTO</b>", self.estilos['TablaHeader']),
            Paragraph("<b>ASIGNACIONES</b>", self.estilos['TablaHeader']),
            Paragraph("<b>CONCEPTO</b>", self.estilos['TablaHeader']),
            Paragraph("<b>DEDUCCIONES</b>", self.estilos['TablaHeader']),
        ]

        filas = []
        for i in range(max_filas):
            fila = []

            # Asignación
            if i < len(asignaciones):
                a = asignaciones[i]
                fila.append(Paragraph(a["concepto_nombre"], self.estilos['TablaCelda']))
                fila.append(Paragraph(self._formato_moneda(a["valor"]), self.estilos['TablaCeldaNum']))
            else:
                fila.append(Paragraph("", self.estilos['TablaCelda']))
                fila.append(Paragraph("", self.estilos['TablaCeldaNum']))

            # Deducción
            if i < len(deducciones):
                d = deducciones[i]
                fila.append(Paragraph(d["concepto_nombre"], self.estilos['TablaCelda']))
                fila.append(Paragraph(self._formato_moneda(d["valor"]), self.estilos['TablaCeldaNum']))
            else:
                fila.append(Paragraph("", self.estilos['TablaCelda']))
                fila.append(Paragraph("", self.estilos['TablaCeldaNum']))

            filas.append(fila)

        # Filas de totales
        filas.append([
            Paragraph("<b>TOTAL ASIGNACIONES</b>", self.estilos['TotalLabel']),
            Paragraph(f"<b>{self._formato_moneda(recibo.total_asignaciones)}</b>", self.estilos['TotalValor']),
            Paragraph("<b>TOTAL DEDUCCIONES</b>", self.estilos['TotalLabel']),
            Paragraph(f"<b>{self._formato_moneda(recibo.total_deducciones)}</b>", self.estilos['TotalValor']),
        ])

        # Ajuste centavos si existe
        if recibo.ajuste_centavos != 0:
            filas.append([
                Paragraph("Ajuste Centavos", self.estilos['TablaCelda']),
                Paragraph("", self.estilos['TablaCelda']),
                Paragraph("Ajuste Centavos", self.estilos['TablaCelda']),
                Paragraph(self._formato_moneda(recibo.ajuste_centavos), self.estilos['TablaCeldaNum']),
            ])

        # Neto a cobrar (destacado)
        filas.append([
            Paragraph("<b>NETO A COBRAR</b>", self.estilos['TotalLabel']),
            Paragraph(f"<b>{self._formato_moneda(recibo.neto_a_cobrar)}</b>", self.estilos['TotalValor']),
            Paragraph("", self.estilos['TablaCelda']),
            Paragraph("", self.estilos['TablaCelda']),
        ])

        # Crear tabla
        tabla_detalles = Table(
            [header] + filas,
            colWidths=[60*mm, 30*mm, 60*mm, 30*mm],
            repeatRows=1,
        )

        # Estilos de tabla
        style_cmds = [
            # Header
            ('BACKGROUND', (0, 0), (-1, 0), self.color_azul_oscuro),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('FONTNAME', (0, 0), (-1, 0), self.font_bold),
            ('FONTSIZE', (0, 0), (-1, 0), 7),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, self.color_gris_medio),
            # Columnas numéricas alineadas a derecha
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('ALIGN', (3, 1), (3, -1), 'RIGHT'),
            # Filas alternadas
            ('ROWBACKGROUNDS', (0, 1), (-1, -5), [white, self.color_gris_claro]),
            # Filas de totales
            ('BACKGROUND', (0, -4), (-1, -4), self.color_azul_claro),
            ('LINEABOVE', (0, -4), (-1, -4), 1.5, self.color_azul_oscuro),
            # Neto a cobrar
            ('BACKGROUND', (0, -1), (1, -1), self.color_verde),
            ('TEXTCOLOR', (0, -1), (1, -1), white),
            ('FONTNAME', (0, -1), (1, -1), self.font_bold),
            ('FONTSIZE', (0, -1), (1, -1), 9),
            ('SPAN', (2, -1), (3, -1)),  # Unir celdas vacías
        ]

        # Si hay ajuste, ajustar índices
        if recibo.ajuste_centavos != 0:
            # El ajuste está en fila -3, totales en -4, neto en -1
            style_cmds.extend([
                ('BACKGROUND', (0, -3), (-1, -3), self.color_gris_claro),
                ('LINEABOVE', (0, -2), (-1, -2), 1, self.color_azul_oscuro),
            ])

        tabla_detalles.setStyle(TableStyle(style_cmds))

        story.append(tabla_detalles)
        story.append(Spacer(1, 12))

        # ===== PIE DE PÁGINA - INFORMACIÓN LEGAL =====
        story.append(HRFlowable(width="100%", thickness=0.5, color=self.color_gris_medio))
        story.append(Spacer(1, 4))

        pie_texto = (
            f"Este recibo fue generado automáticamente el {self._formato_fecha(date.today())} "
            f"por el Sistema de Nómina del CLEBC. "
            f"Hash de integridad: {recibo.hash_contenido[:16] if recibo.hash_contenido else 'N/A'}... "
            f"Documento válido sin firma física según normativa vigente."
        )
        story.append(Paragraph(pie_texto, self.estilos['PiePagina']))

        story.append(Spacer(1, 8))

        # Línea de firma
        story.append(Paragraph(
            "_________________________________                    _________________________________",
            self.estilos['PiePagina']
        ))
        story.append(Paragraph(
            "Recibí Conforme                                                    Autorizado por Talento Humano",
            self.estilos['PiePagina']
        ))
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            f"Cédula: {empleado.cedula}                                                            Fecha: {self._formato_fecha(date.today())}",
            self.estilos['PiePagina']
        ))

        # ===== CONSTRUIR PDF =====
        doc.build(story)

        return str(filepath)

    async def generar_pdf_masivo_zip(
        self,
        recibos_data: List[Dict[str, Any]],
        output_filename: str = "recibos_masivos.zip",
    ) -> str:
        """
        Generar múltiples PDFs y empaquetar en ZIP.
        Para uso en background jobs.
        """
        import zipfile
        import tempfile

        zip_path = self.output_dir / output_filename

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for data in recibos_data:
                # Generar PDF temporal
                with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
                    pdf_path = await self.generar_recibo_pdf(
                        data['recibo'],
                        data['empleado'],
                        data['periodo'],
                        data['detalles'],
                    )
                    # Agregar al ZIP con nombre limpio
                    arcname = f"recibo_{data['empleado'].cedula}_{data['periodo'].anio}{data['periodo'].mes:02d}Q{data['periodo'].quincena}.pdf"
                    zipf.write(pdf_path, arcname=arcname)
                    os.unlink(pdf_path)

        return str(zip_path)

    # ===== MÉTODO DE PRUEBA =====
    async def test_generar_ejemplo(self) -> str:
        """Generar un PDF de prueba con datos ficticios."""
        from types import SimpleNamespace

        # Mock objects
        class MockRecibo:
            id = 999
            fecha_emision = date.today()
            total_asignaciones = Decimal("1500.00")
            total_deducciones = Decimal("300.00")
            neto_a_cobrar = Decimal("1200.00")
            ajuste_centavos = Decimal("0.00")
            hash_contenido = "abc123def456"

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
                return f"1ª Quincena Enero 2025"

        detalles_ejemplo = [
            {"concepto_nombre": "Sueldo Base", "concepto_tipo": "ASIGNACION", "valor": Decimal("1000.00")},
            {"concepto_nombre": "Prima Profesionalización", "concepto_tipo": "ASIGNACION", "valor": Decimal("200.00")},
            {"concepto_nombre": "Prima Antigüedad", "concepto_tipo": "ASIGNACION", "valor": Decimal("300.00")},
            {"concepto_nombre": "Seguro Social (IVSS)", "concepto_tipo": "DEDUCCION", "valor": Decimal("120.00")},
            {"concepto_nombre": "Faov", "concepto_tipo": "DEDUCCION", "valor": Decimal("80.00")},
            {"concepto_nombre": "Fondo Jubilaciones", "concepto_tipo": "DEDUCCION", "valor": Decimal("100.00")},
        ]

        return await self.generar_recibo_pdf(
            MockRecibo(),
            MockEmpleado(),
            MockPeriodo(),
            detalles_ejemplo,
        )


# ===== EJECUCIÓN DIRECTA PARA PRUEBAS =====
if __name__ == "__main__":
    import asyncio

    async def main():
        generator = PDFGenerator()
        path = await generator.test_generar_ejemplo()
        print(f"PDF de prueba generado en: {path}")

    asyncio.run(main())