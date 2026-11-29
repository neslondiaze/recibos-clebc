# Flujo de Recibos de Sueldo

Proceso completo desde la carga de datos hasta la entrega del recibo al empleado.

## Visión General del Proceso

```mermaid
flowchart TD
    subgraph "Preparación"
        A[Admin crea Período] --> B[Período: BORRADOR]
        B --> C[Admin abre Período]
        C --> D[Período: ABIERTO]
    end
    
    subgraph "Carga de Datos"
        D --> E[Admin sube archivo\nExcel/CSV]
        E --> F[Validación automática\nEstructura + Reglas]
        F --> G{¿Errores?}
        G -- Sí --> H[Reporte errores\nAdmin corrige]
        H --> E
        G -- No --> I[Preview confirmación]
        I --> J[Admin confirma carga]
        J --> K[Datos en Staging\nPeríodo: VALIDANDO]
    end
    
    subgraph "Validación y Cierre"
        K --> L[Validaciones cruzadas\nTotales, topes legales]
        L --> M{¿Alertas?}
        M -- Sí --> N[Admin revisa alertas]
        N --> O[Aprobar / Rechazar]
        O --> L
        M -- No --> P[Admin cierra Período]
        P --> Q[Período: CERRADO]
    end
    
    subgraph "Generación"
        Q --> R[Admin: Generar Recibos]
        R --> S[Job asíncrono\nCelery Worker]
        S --> T[Para cada empleado:\n1. Calcular haberes/descuentos\n2. Render HTML\n3. Convertir PDF\n4. Hash SHA256\n5. QR verificación\n6. Guardar S3\n7. Guardar BD]
        T --> U[Período: PAGADO]
    end
    
    subgraph "Entrega"
        U --> V[Email notificación\nbatch async]
        V --> W[Empleado ve en Portal]
        W --> X[Descarga PDF / Ver HTML]
        X --> Y[Verificación online\nQR + Hash]
    end
    
    subgraph "Post-Entrega"
        Y --> Z[Reportes legales\nPrevired, Libro Remun.]
        Z --> AA[Archivo histórico]
    end
```

---

## 1. Gestión de Períodos

### Estados del Período

```python
class PeriodStatus(str, Enum):
    DRAFT = "borrador"        # Creación, editable
    OPEN = "abierto"          # Carga de datos permitida
    VALIDATING = "validando"  # Validaciones automáticas
    CLOSED = "cerrado"        # Listo para generar
    PAID = "pagado"           # Recibos generados y notificados
    VOIDED = "anulado"        # Cancelado (solo admin)
```

### Transiciones Permitidas

```mermaid
stateDiagram-v2
    [*] --> BORRADOR
    BORRADOR --> ABIERTO: open()
    ABIERTO --> BORRADOR: revert() (sin datos)
    ABIERTO --> VALIDANDO: confirm_upload()
    VALIDANDO --> ABIERTO: reject_validation()
    VALIDANDO --> CERRADO: close()
    CERRADO --> ABIERTO: reopen() (solo admin)
    CERRADO --> PAGADO: generate_receipts()
    PAGADO --> CERRADO: void() (solo admin, antes de notificar)
    CERRADO --> ANULADO: void()
    PAGADO --> ANULADO: void() (solo admin, con reversión)
    ANULADO --> [*]
```

### API Períodos

```bash
# Crear
POST /api/v1/periods
{
  "name": "Enero 2025",
  "year": 2025,
  "month": 1,
  "start_date": "2025-01-01",
  "end_date": "2025-01-31",
  "payment_date": "2025-02-05",
  "cutoff_date": "2025-01-25",
  "responsible_id": "uuid"
}

# Abrir para carga
POST /api/v1/periods/{id}/open

# Cerrar (tras validación)
POST /api/v1/periods/{id}/close

# Reabrir (solo admin)
POST /api/v1/periods/{id}/reopen

# Estado actual
GET /api/v1/periods/current
```

---

## 2. Carga Masiva de Datos

### Formato de Archivo

**Columnas obligatorias**:
```csv
employee_rut,period,base_salary,bonus_colacion,bonus_movilizacion,overtime_hours,overtime_rate,commission,other_earnings,afp_discount,health_discount,tax_discount,loan_discount,other_discounts
```

**Columnas opcionales** (con defaults):
```csv
bonus_colacion=45000,bonus_movilizacion=35000,overtime_hours=0,overtime_rate=1.5,commission=0,other_earnings=0,loan_discount=0,other_discounts=0
```

### Validaciones Automáticas

| Categoría | Validaciones |
|-----------|--------------|
| **Estructura** | Columnas requeridas, tipos de datos, encoding UTF-8 |
| **Integridad** | RUT existe, empleado activo en período, sin duplicados |
| **Negocio** | Montos ≥ 0, horas extra ≤ 90/mes, descuentos ≤ 50% bruto |
| **Cálculo** | Bruto = Σ haberes, Neto = Bruto - Descuentos, redondeo CLP |
| **Legal** | Sueldo base ≥ mínimo legal, cotizaciones correctas |
| **Consistencia** | Variación > 20% vs mes anterior = warning |

### Flujo de Validación

```mermaid
sequenceDiagram
    participant Admin
    participant API
    participant Validator
    participant DB
    participant S3
    
    Admin->>API: POST /uploads/receipts (file)
    API->>S3: Upload original file
    API->>Validator: parse_file(file)
    Validator->>Validator: validate_structure()
    Validator->>DB: check_ruts_exist(ruts)
    Validator->>Validator: calculate_totals(rows)
    Validator->>Validator: validate_business_rules(rows)
    Validator-->>API: ValidationResult {valid_rows, errors, warnings}
    API-->>Admin: Preview {summary, errors[:50], warnings}
    
    Admin->>API: POST /uploads/{id}/confirm
    API->>DB: BEGIN TRANSACTION
    loop valid_rows
        API->>DB: INSERT earnings, deductions (staging)
    end
    API->>DB: UPDATE upload SET status=confirmed
    API->>DB: COMMIT
    API-->>Admin: Success {processed, skipped}
```

### Estructura de Tablas Staging

```sql
-- Carga temporal (por upload_id)
CREATE TABLE upload_earnings (
    upload_id UUID REFERENCES uploads(id),
    employee_id UUID REFERENCES employees(id),
    concept_code VARCHAR(20),  -- BASE, COLA, MOVI, HEXT, COMM
    amount INTEGER,            -- En CLP (sin decimales)
    quantity DECIMAL(5,2),     -- Horas, días, etc.
    metadata JSONB,            -- Datos extra (rate, etc.)
    PRIMARY KEY (upload_id, employee_id, concept_code)
);

CREATE TABLE upload_deductions (
    upload_id UUID REFERENCES uploads(id),
    employee_id UUID REFERENCES employees(id),
    concept_code VARCHAR(20),  -- AFP, HEALTH, TAX, LOAN
    amount INTEGER,
    metadata JSONB,
    PRIMARY KEY (upload_id, employee_id, concept_code)
);

-- Errores de validación
CREATE TABLE upload_errors (
    upload_id UUID REFERENCES uploads(id),
    row_number INTEGER,
    field VARCHAR(50),
    code VARCHAR(50),          -- INVALID_RUT, NEGATIVE_AMOUNT, etc.
    message TEXT,
    severity VARCHAR(10),      -- error, warning
    raw_data JSONB
);
```

---

## 3. Cálculo de Recibos

### Conceptos Configurables

```python
# En BD: concepts table
CONCEPTS = {
    # Haberes Imponibles
    "BASE": {"type": "earning", "taxable": True, "formula": "contract.base_salary"},
    "HEXT": {"type": "earning", "taxable": True, "formula": "hours * rate * base_hourly"},
    "COMM": {"type": "earning", "taxable": True, "formula": "commission_amount"},
    "BONUS": {"type": "earning", "taxable": True, "formula": "bonus_amount"},
    
    # Haberes No Imponibles
    "COLA": {"type": "earning", "taxable": False, "formula": "params.colacion", "max": 65000},
    "MOVI": {"type": "earning", "taxable": False, "formula": "params.movilizacion", "max": 45000},
    "VIAT": {"type": "earning", "taxable": False, "formula": "viaticos_amount"},
    
    # Descuentos Legales
    "AFP": {"type": "deduction", "taxable": False, "formula": "taxable * afp_rate", "cap": "uf_84_3"},
    "HEALTH": {"type": "deduction", "taxable": False, "formula": "taxable * health_rate", "cap": "uf_84_3"},
    "TAX": {"type": "deduction", "taxable": False, "formula": "calculate_tax(taxable - afp - health)"},
    "UNEMP": {"type": "deduction", "taxable": False, "formula": "taxable * 0.006", "employer_pays": True},
    
    # Descuentos Voluntarios
    "LOAN": {"type": "deduction", "taxable": False, "formula": "loan_installment"},
    "SAVING": {"type": "deduction", "taxable": False, "formula": "saving_amount"},
    "UNION": {"type": "deduction", "taxable": False, "formula": "union_fee"},
}
```

### Motor de Cálculo

```python
async def calculate_receipt(employee: Employee, period: Period, data: PayrollData) -> ReceiptCalculation:
    # 1. Obtener parámetros del período
    params = await get_period_parameters(period.id)
    
    # 2. Base imponible
    taxable_earnings = sum(
        amount for code, amount in data.earnings.items()
        if CONCEPTS[code]["taxable"]
    )
    
    # 3. Calcular cada concepto
    earnings = {}
    deductions = {}
    
    for code, config in CONCEPTS.items():
        if config["type"] == "earning":
            amount = evaluate_formula(config["formula"], {
                "employee": employee,
                "contract": employee.contract,
                "data": data,
                "params": params,
                "taxable": taxable_earnings
            })
            # Aplicar topes
            if "max" in config:
                amount = min(amount, evaluate_max(config["max"], params))
            earnings[code] = round_clp(amount)
            
        elif config["type"] == "deduction":
            amount = evaluate_formula(config["formula"], {
                "employee": employee,
                "taxable": taxable_earnings,
                "params": params,
                "data": data
            })
            deductions[code] = round_clp(amount)
    
    # 4. Totales
    gross = sum(earnings.values())
    total_deductions = sum(deductions.values())
    net = gross - total_deductions
    
    # 5. Validar legalidad
    validate_legal_constraints(employee, earnings, deductions, net)
    
    return ReceiptCalculation(
        earnings=earnings,
        deductions=deductions,
        totals=Totals(gross=gross, deductions=total_deductions, net=net)
    )
```

### Redondeo CLP (Peso Chileno)

```python
def round_clp(amount: float) -> int:
    """Redondeo comercial a peso chileno (sin decimales)"""
    return int(Decimal(str(amount)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

# Ejemplo:
# 1000.4 → 1000
# 1000.5 → 1001
# 1000.6 → 1001
```

---

## 4. Generación de PDF

### Pipeline de Generación

```mermaid
flowchart LR
    A[Datos Recibo] --> B[Jinja2 Template\nHTML + CSS]
    B --> C[WeasyPrint\nHTML → PDF]
    C --> D[SHA256 Hash]
    D --> E[QR Code\nVerify URL + Hash]
    E --> F[Incrustar QR\nen PDF]
    F --> G[MinIO Upload\nPrivate Bucket]
    G --> H[BD: receipt record\n+ s3_key + hash]
```

### Template HTML (Jinja2)

```html
<!-- templates/receipt.html -->
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <style>
    @page { size: A4; margin: 2cm; }
    body { font-family: 'Inter', sans-serif; font-size: 11px; }
    .header { display: flex; justify-content: space-between; border-bottom: 2px solid #FC8C12; padding-bottom: 10px; }
    .logo { width: 120px; }
    .title { text-align: right; color: #FC8C12; }
    .info-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 20px 0; }
    .table { width: 100%; border-collapse: collapse; margin: 15px 0; }
    .table th, .table td { border: 1px solid #DED0C0; padding: 6px 8px; text-align: right; }
    .table th { background: #E6E0DB; text-align: left; }
    .totals { text-align: right; font-weight: bold; }
    .net { color: #FC8C12; font-size: 14px; }
    .footer { margin-top: 30px; display: flex; justify-content: space-between; }
    .qr-section { text-align: center; }
    .verification { font-size: 9px; color: #666; margin-top: 10px; }
  </style>
</head>
<body>
  <div class="header">
    <img src="{{ logo_base64 }}" class="logo" alt="CLEBC">
    <div class="title">
      <h1>LIQUIDACIÓN DE SUELDO</h1>
      <p>{{ period_name }}</p>
    </div>
  </div>
  
  <div class="info-grid">
    <div><strong>Empleado:</strong> {{ employee.full_name }}</div>
    <div><strong>RUT:</strong> {{ employee.rut }}</div>
    <div><strong>Cargo:</strong> {{ employee.contract.position }}</div>
    <div><strong>Depto:</strong> {{ employee.contract.department }}</div>
    <div><strong>Contrato:</strong> {{ employee.contract.type }}</div>
    <div><strong>Ingreso:</strong> {{ employee.hire_date|date('dd/MM/yyyy') }}</div>
    <div><strong>Días trabajados:</strong> {{ days_worked }}</div>
    <div><strong>Fecha emisión:</strong> {{ issue_date|date('dd/MM/yyyy') }}</div>
  </div>
  
  <table class="table">
    <thead>
      <tr><th colspan="2">HABERES</th><th>Imponible</th><th>No Imponible</th></tr>
    </thead>
    <tbody>
      {% for code, amount in earnings.items() %}
      <tr>
        <td>{{ CONCEPT_LABELS[code] }}</td>
        <td>{{ amount|clp_format }}</td>
        <td>{{ amount if CONCEPTS[code].taxable else 0 }}</td>
        <td>{{ amount if not CONCEPTS[code].taxable else 0 }}</td>
      </tr>
      {% endfor %}
      <tr class="totals"><td>TOTAL HABERES</td><td>{{ gross|clp_format }}</td><td>{{ taxable|clp_format }}</td><td>{{ non_taxable|clp_format }}</td></tr>
    </tbody>
  </table>
  
  <table class="table">
    <thead><tr><th>DESCUENTOS</th><th>Monto</th></tr></thead>
    <tbody>
      {% for code, amount in deductions.items() %}
      <tr><td>{{ CONCEPT_LABELS[code] }}</td><td>{{ amount|clp_format }}</td></tr>
      {% endfor %}
      <tr class="totals"><td>TOTAL DESCUENTOS</td><td>{{ total_deductions|clp_format }}</td></tr>
    </tbody>
  </table>
  
  <div class="totals net">
    LÍQUIDO A PAGAR: ${{ net|clp_format }}
  </div>
  
  <div class="footer">
    <div>
      <p><strong>Firma Digital:</strong> {{ verification_hash[:16] }}...</p>
      <p>Verificar en: recibos.clebc.cl/verify/{{ receipt_id }}</p>
    </div>
    <div class="qr-section">
      <img src="{{ qr_base64 }}" width="80" height="80" alt="QR Verificación">
      <div class="verification">
        Código: {{ verification_code }}<br>
        Hash: {{ verification_hash[:32] }}
      </div>
    </div>
  </div>
</body>
</html>
```

### Generación Asíncrona (Celery)

```python
# tasks/payroll.py
@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def generate_receipts_task(self, period_id: str, user_id: str, employee_ids: List[str] = None):
    """Genera recibos para un período"""
    
    period = get_period(period_id)
    employees = get_employees_for_payroll(period_id, employee_ids)
    
    results = {"success": 0, "failed": 0, "errors": []}
    
    for emp in employees:
        try:
            # 1. Calcular
            calc = calculate_receipt(emp, period, get_payroll_data(emp.id, period_id))
            
            # 2. Render HTML
            html = render_template("receipt.html", {
                "employee": emp,
                "period": period,
                "earnings": calc.earnings,
                "deductions": calc.deductions,
                "gross": calc.totals.gross,
                "net": calc.totals.net,
                "taxable": calc.taxable,
                "non_taxable": calc.non_taxable,
                "days_worked": calc.days_worked,
                "issue_date": period.payment_date,
                "logo_base64": LOGO_BASE64,
                "CONCEPT_LABELS": CONCEPT_LABELS,
                "CONCEPTS": CONCEPTS
            })
            
            # 3. Generar PDF
            pdf_bytes = weasyprint.HTML(string=html).write_pdf()
            
            # 4. Hash + QR
            verification_hash = hashlib.sha256(pdf_bytes).hexdigest()
            qr_data = f"https://recibos.clebc.cl/verify/{receipt_id}?h={verification_hash}"
            qr_img = generate_qr_code(qr_data)
            
            # 5. Insertar QR en PDF (página final)
            pdf_final = insert_qr_in_pdf(pdf_bytes, qr_img, verification_hash)
            
            # 6. Subir a S3
            s3_key = f"{period_id}/{emp.id}/receipt_{receipt_id}.pdf"
            s3_client.put_object(
                Bucket="clebc-receipts",
                Key=s3_key,
                Body=pdf_final,
                ContentType="application/pdf",
                Metadata={"hash": verification_hash, "employee_id": str(emp.id)}
            )
            
            # 6. Guardar en BD
            receipt = Receipt(
                id=receipt_id,
                employee_id=emp.id,
                period_id=period_id,
                s3_key=s3_key,
                verification_hash=verification_hash,
                **calc.to_dict()
            )
            db.add(receipt)
            
            results["success"] += 1
            
        except Exception as e:
            results["failed"] += 1
            results["errors"].append({"employee_id": str(emp.id), "error": str(e)})
            logger.error(f"Failed receipt for {emp.id}: {e}")
    
    # Actualizar estado período
    if results["failed"] == 0:
        period.status = PeriodStatus.PAID
        period.paid_at = datetime.utcnow()
    
    db.commit()
    
    # Notificar (async)
    if results["success"] > 0:
        notify_receipts_available.delay(period_id, [r.id for r in generated_receipts])
    
    return results
```

---

## 5. Verificación de Autenticidad

### Endpoint Público

```bash
GET /api/v1/receipts/verify/{receipt_id}?h={hash}
```

**Respuesta**:
```json
{
  "valid": true,
  "receipt": {
    "id": "uuid",
    "employee_name": "Juan Pérez",
    "employee_rut": "12.345.678-9",
    "period": "Enero 2025",
    "issue_date": "2025-02-05",
    "net_amount": 779000,
    "verification_hash": "sha256:abc123..."
  },
  "verified_at": "2025-01-20T10:30:00Z"
}
```

### QR Code Data

```
https://recibos.clebc.cl/verify/{receipt_id}?h={sha256_hash}
```

### Verificación Offline (PDF)

El PDF incluye:
- Hash SHA256 visible en footer
- QR code escaneable
- Código de verificación alfanumérico (primeros 16 chars del hash)

---

## 6. Notificaciones

### Email Template

```html
<!-- templates/emails/receipt_available.html -->
Subject: 📄 Tu recibo de sueldo {{ period_name }} ya está disponible

Hola {{ employee.full_name }},

Tu recibo de sueldo correspondiente a <strong>{{ period_name }}</strong> 
ya está disponible en el portal.

<strong>Detalles:</strong>
- Período: {{ period_name }}
- Fecha de pago: {{ payment_date|date('dd/MM/yyyy') }}
- Líquido a pagar: ${{ net_amount|clp_format }}

<a href="{{ portal_url }}/receipts/{{ receipt_id }}" class="btn">
  Ver y descargar recibo
</a>

O accede directamente al portal: {{ portal_url }}

---
Sistema de Recibos CLEBC
Este es un mensaje automático, no responder.
```

### Envío Batch (Rate Limited)

```python
@celery_app.task
def notify_receipts_available(period_id: str, receipt_ids: List[str]):
    """Envía emails en batches de 50 con delay"""
    
    batch_size = 50
    delay_seconds = 2  # 30 emails/min = dentro de límites SMTP
    
    for i in range(0, len(receipt_ids), batch_size):
        batch = receipt_ids[i:i+batch_size]
        receipts = get_receipts_batch(batch)
        
        for receipt in receipts:
            if receipt.employee.email and receipt.employee.is_active:
                send_email_task.delay(
                    to=receipt.employee.email,
                    template="receipt_available",
                    context={
                        "employee": receipt.employee,
                        "period_name": receipt.period.name,
                        "payment_date": receipt.period.payment_date,
                        "net_amount": receipt.totals.net,
                        "receipt_id": receipt.id,
                        "portal_url": settings.FRONTEND_URL
                    }
                )
        
        # Delay entre batches
        if i + batch_size < len(receipt_ids):
            time.sleep(delay_seconds)
```

---

## 7. Reportes Legales

### Previred (AFP)

```python
def generate_previred(period_id: str) -> bytes:
    """Formato Previred oficial"""
    
    receipts = get_receipts_for_previred(period_id)
    
    # Estructura oficial
    rows = []
    for r in receipts:
        rows.append({
            "rut_empleador": settings.COMPANY_RUT,
            "rut_trabajador": r.employee.rut_clean,
            "dv_trabajador": r.employee.rut_dv,
            "apellido_paterno": r.employee.last_name_paternal,
            "apellido_materno": r.employee.last_name_maternal,
            "nombres": r.employee.first_names,
            "fecha_ingreso": r.employee.hire_date,
            "codigo_afp": r.employee.contract.afp_code,
            "tipo_cotizante": "01",  # Dependiente
            "remuneracion_imponible": r.taxable,
            "remuneracion_no_imponible": r.non_taxable,
            "cotizacion_afp": r.deductions.get("AFP", 0),
            "cotizacion_salud": r.deductions.get("HEALTH", 0),
            "seguro_cesantia": r.deductions.get("UNEMP", 0),
            "dias_trabajados": r.days_worked,
            "horas_extra": r.earnings.get("HEXT_HOURS", 0),
        })
    
    return generate_previred_txt(rows)
```

### Libro de Remuneraciones (DT)

```python
def generate_remuneration_book(period_id: str) -> bytes:
    """Formato TXT según DT (Dirección del Trabajo)"""
    
    # Implementar según normativa vigente
    # Estructura: Header + Detalle + Trailer
    pass
```

---

## Métricas y Monitoreo

### KPIs del Proceso

| Métrica | Target | Alerta |
|---------|--------|--------|
| **Tiempo carga → confirmación** | < 5 min | > 15 min |
| **Tiempo generación (1000 emp)** | < 5 min | > 15 min |
| **Tasa éxito generación** | 100% | < 99.9% |
| **Tiempo notificación email** | < 10 min | > 30 min |
| **Verificaciones online/día** | - | Spike inusual |

### Dashboards

```promql
# Tiempo generación por período
histogram_quantile(0.95, rate(payroll_generation_duration_seconds_bucket[5m]))

# Tasa de éxito
sum(rate(payroll_receipts_generated_total{status="success"}[5m]))
/ sum(rate(payroll_receipts_generated_total[5m]))

# Cola de generación
celery_queue_length{queue="payroll"}

# Errores por tipo
sum by (error_type) (rate(payroll_errors_total[5m]))
```

---

## Checklist de Testing

- [ ] Crear período → estado BORRADOR
- [ ] Abrir período → estado ABIERTO
- [ ] Subir archivo válido → preview sin errores
- [ ] Subir archivo con errores → reporte detallado
- [ ] Confirmar carga → datos en staging
- [ ] Validar reglas negocio → alertas correctas
- [ ] Cerrar período → estado CERRADO
- [ ] Generar recibos → job async + estado PAGADO
- [ ] PDF generado correcto (layout, datos, hash, QR)
- [ ] Hash coincide (PDF ↔ BD ↔ Verificación)
- [ ] Email enviado a empleados
- [ ] Portal muestra recibos correctos
- [ ] Descarga PDF funciona
- [ ] Verificación online funciona
- [ ] Reporte Previred generado correcto
- [ ] Re-generar recibo (sobrescribe)
- [ ] Anular período (antes/notificación)
- [ ] Cálculos: horas extra, topes imponibles, impuesto única
- [ ] Edge cases: empleado ingresa medio mes, licencia, finiquito