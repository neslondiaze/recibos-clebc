# Referencia de Endpoints API

Documentación detallada de cada endpoint con ejemplos de request/response.

## Convenciones

- **Base URL**: `https://api.recibos.clebc.cl/api/v1`
- **Auth**: `Authorization: Bearer <access_token>` (salvo `/auth/*`)
- **Content-Type**: `application/json`
- **Paginación**: `?page=1&size=20&sort=field&order=desc`
- **Filtros**: Ver [Parámetros Comunes](../api/openapi.md#parámetros-de-query-comunes)

---

## 🔐 Autenticación (`/auth`)

### POST `/auth/login`
**Iniciar sesión**

```http
POST /auth/login
Content-Type: application/json

{
  "email": "usuario@clebc.cl",
  "password": "Password123!"
}
```

**Response 200** (sin 2FA)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": false,
  "user": {
    "id": "uuid",
    "email": "usuario@clebc.cl",
    "full_name": "Juan Pérez",
    "role": "employee",
    "two_fa_enabled": false
  }
}
```

**Response 200** (con 2FA)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": true,
  "challenge_id": "uuid",
  "user": { ... "two_fa_enabled": true }
}
```

### POST `/auth/2fa/verify`
**Verificar código 2FA**

```http
POST /auth/2fa/verify
Content-Type: application/json

{
  "code": "123456",
  "challenge_id": "uuid-del-login"
}
```

### GET `/auth/2fa/setup`
**Configurar 2FA (requiere auth)**

```http
GET /auth/2fa/setup
Authorization: Bearer <access_token>
```

**Response 200**
```json
{
  "qr_code_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "secret": "JBSWY3DPEHPK3PXP",
  "backup_codes": ["A1B2-C3D4", "E5F6-G7H8", ...],
  "issuer": "CLEBC Recibos"
}
```

### POST `/auth/2fa/disable`
**Deshabilitar 2FA**

```http
POST /auth/2fa/disable
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "code": "123456",
  "password": "Password123!"
}
```

### GET `/auth/2fa/backup-codes`
**Ver códigos respaldo**

```http
GET /auth/2fa/backup-codes
Authorization: Bearer <access_token>
```

### POST `/auth/2fa/backup-codes/regenerate`
**Regenerar códigos respaldo**

```http
POST /auth/2fa/backup-codes/regenerate
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "password": "Password123!"
}
```

### POST `/auth/refresh`
**Renovar access token**

```http
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

### POST `/auth/logout`
**Cerrar sesión**

```http
POST /auth/logout
Authorization: Bearer <access_token>
```

### POST `/auth/logout-all`
**Cerrar todas sesiones**

```http
POST /auth/logout-all
Authorization: Bearer <access_token>
```

### GET `/auth/me`
**Usuario actual**

```http
GET /auth/me
Authorization: Bearer <access_token>
```

### POST `/auth/password/change`
**Cambiar contraseña**

```http
POST /auth/password/change
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "current_password": "Password123!",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

### POST `/auth/password/reset-request`
**Solicitar reset password**

```http
POST /auth/password/reset-request
Content-Type: application/json

{
  "email": "usuario@clebc.cl"
}
```

### POST `/auth/password/reset-confirm`
**Confirmar reset password**

```http
POST /auth/password/reset-confirm
Content-Type: application/json

{
  "token": "token_del_email",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

---

## 👥 Usuarios (`/users`)

### GET `/users`
**Listar usuarios**

```http
GET /users?page=1&size=20&search=juan&role=employee
Authorization: Bearer <token>
```

**Response 200**
```json
{
  "items": [
    {
      "id": "uuid",
      "email": "juan@clebc.cl",
      "full_name": "Juan Pérez",
      "role": "employee",
      "is_active": true,
      "two_fa_enabled": true,
      "last_login_at": "2025-01-15T10:30:00Z",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "size": 20,
  "pages": 8,
  "has_next": true,
  "has_prev": false
}
```

### POST `/users`
**Crear usuario (admin)**

```http
POST /users
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "email": "nuevo@clebc.cl",
  "password": "TempPass123!",
  "full_name": "Nuevo Usuario",
  "role": "employee",
  "send_invitation": true
}
```

### GET `/users/{id}`
**Obtener usuario**

```http
GET /users/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token>
```

### PATCH `/users/{id}`
**Actualizar usuario**

```http
PATCH /users/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token>
Content-Type: application/json

{
  "full_name": "Juan Pérez González",
  "phone": "+56912345678"
}
```

### DELETE `/users/{id}`
**Desactivar usuario (admin)**

```http
DELETE /users/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <admin_token>
```

### POST `/users/{id}/activate`
**Activar usuario (admin)**

```http
POST /users/550e8400-e29b-41d4-a716-446655440000/activate
Authorization: Bearer <admin_token>
```

### POST `/users/{id}/reset-password`
**Reset password por admin**

```http
POST /users/550e8400-e29b-41d4-a716-446655440000/reset-password
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "new_password": "NuevoTemp123!",
  "send_email": true
}
```

---

## 👤 Empleados (`/employees`)

### GET `/employees`
**Listar empleados**

```http
GET /employees?page=1&size=20&department=Tecnologia&status=active&search=juan
Authorization: Bearer <token>
```

**Response 200**
```json
{
  "items": [
    {
      "id": "uuid",
      "user_id": "uuid",
      "rut": "12.345.678-9",
      "full_name": "Juan Pérez",
      "email": "juan@clebc.cl",
      "phone": "+56912345678",
      "address": "Av. Siempre Viva 123",
      "hire_date": "2024-01-15",
      "status": "active",
      "contract": {
        "id": "uuid",
        "contract_type": "indefinite",
        "start_date": "2024-01-15",
        "end_date": null,
        "position": "Desarrollador Senior",
        "department": "Tecnología",
        "work_schedule": "full_time",
        "base_salary": 800000
      },
      "salary": {
        "base": 800000,
        "bonuses": {
          "colacion": 45000,
          "movilizacion": 35000
        }
      },
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2025-01-15T10:30:00Z"
    }
  ],
  "total": 150,
  "page": 1,
  "size": 20,
  "pages": 8
}
```

### POST `/employees`
**Crear empleado (admin/hr)**

```http
POST /employees
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "rut": "12.345.678-9",
  "full_name": "Juan Pérez",
  "email": "juan@clebc.cl",
  "phone": "+56912345678",
  "address": "Av. Siempre Viva 123",
  "hire_date": "2024-01-15",
  "contract": {
    "contract_type": "indefinite",
    "start_date": "2024-01-15",
    "position": "Desarrollador Senior",
    "department": "Tecnología",
    "work_schedule": "full_time",
    "base_salary": 800000,
    "afp_code": "provida",
    "health_code": "fonasa"
  },
  "bank_account": {
    "bank": "Banco de Chile",
    "account_type": "checking",
    "account_number": "1234567890",
    "email": "juan@clebc.cl"
  }
}
```

### GET `/employees/{id}`
**Detalle empleado**

```http
GET /employees/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token>
```

### PATCH `/employees/{id}`
**Actualizar empleado (admin/hr)**

```http
PATCH /employees/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "phone": "+56987654321",
  "address": "Nueva Dirección 456"
}
```

### DELETE `/employees/{id}`
**Desactivar empleado (admin)**

```http
DELETE /employees/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <admin_token>
```

### GET `/employees/{id}/contract`
**Contrato actual**

```http
GET /employees/550e8400-e29b-41d4-a716-446655440000/contract
Authorization: Bearer <token>
```

### POST `/employees/{id}/contract`
**Crear/Actualizar contrato (admin/hr)**

```http
POST /employees/550e8400-e29b-41d4-a716-446655440000/contract
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "contract_type": "indefinite",
  "start_date": "2024-01-15",
  "end_date": null,
  "position": "Desarrollador Senior",
  "department": "Tecnología",
  "work_schedule": "full_time",
  "weekly_hours": 45,
  "base_salary": 850000,
  "afp_code": "provida",
  "health_code": "fonasa",
  "colacion_amount": 45000,
  "movilizacion_amount": 35000
}
```

### GET `/employees/{id}/salary-history`
**Historial salarial**

```http
GET /employees/550e8400-e29b-41d4-a716-446655440000/salary-history
Authorization: Bearer <hr_token>
```

### GET `/employees/{id}/documents`
**Documentos empleado**

```http
GET /employees/550e8400-e29b-41d4-a716-446655440000/documents
Authorization: Bearer <token>
```

### POST `/employees/{id}/documents`
**Subir documento (admin/hr)**

```http
POST /employees/550e8400-e29b-41d4-a716-446655440000/documents
Authorization: Bearer <hr_token>
Content-Type: multipart/form-data

file: <archivo>
document_type: "contract"
title: "Contrato firmado"
description: "Contrato indefinido firmado 2024"
```

### GET `/employees/export`
**Exportar empleados (CSV/Excel)**

```http
GET /employees/export?format=xlsx&department=Tecnologia&status=active
Authorization: Bearer <hr_token>
```

**Response**: Archivo binario (Content-Disposition: attachment)

### POST `/employees/import`
**Importar empleados masivo**

```http
POST /employees/import
Authorization: Bearer <hr_token>
Content-Type: multipart/form-data

file: <archivo.xlsx>
```

**Response 200**
```json
{
  "upload_id": "uuid",
  "status": "preview",
  "preview_url": "/api/v1/uploads/uuid/preview",
  "total_rows": 50,
  "valid_rows": 48,
  "error_rows": 2
}
```

---

## 📅 Períodos (`/periods`)

### GET `/periods`
**Listar períodos**

```http
GET /periods?page=1&size=20&status=closed
Authorization: Bearer <token>
```

### POST `/periods`
**Crear período (admin/hr)**

```http
POST /periods
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "name": "Enero 2025",
  "year": 2025,
  "month": 1,
  "start_date": "2025-01-01",
  "end_date": "2025-01-31",
  "payment_date": "2025-02-05",
  "cutoff_date": "2025-01-25",
  "responsible_id": "uuid-responsable"
}
```

### GET `/periods/{id}`
**Detalle período**

```http
GET /periods/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token>
```

### PATCH `/periods/{id}`
**Actualizar período (admin/hr)**

```http
PATCH /periods/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "cutoff_date": "2025-01-28",
  "responsible_id": "uuid-nuevo-responsable"
}
```

### POST `/periods/{id}/open`
**Abrir período para carga (admin/hr)**

```http
POST /periods/550e8400-e29b-41d4-a716-446655440000/open
Authorization: Bearer <hr_token>
```

### POST `/periods/{id}/close`
**Cerrar período (admin/hr)**

```http
POST /periods/550e8400-e29b-41d4-a716-446655440000/close
Authorization: Bearer <hr_token>
```

### POST `/periods/{id}/reopen`
**Reabrir período (solo admin)**

```http
POST /periods/550e8400-e29b-41d4-a716-446655440000/reopen
Authorization: Bearer <admin_token>
```

### GET `/periods/{id}/status`
**Estado de carga**

```http
GET /periods/550e8400-e29b-41d4-a716-446655440000/status
Authorization: Bearer <hr_token>
```

**Response 200**
```json
{
  "period_id": "uuid",
  "status": "open",
  "total_employees": 150,
  "loaded_employees": 145,
  "pending_employees": 5,
  "uploads_count": 3,
  "last_upload_at": "2025-01-26T14:30:00Z"
}
```

### GET `/periods/current`
**Período actual/próximo**

```http
GET /periods/current
Authorization: Bearer <token>
```

**Response 200**
```json
{
  "current": {
    "id": "uuid",
    "name": "Enero 2025",
    "status": "open",
    "cutoff_date": "2025-01-25"
  },
  "next": {
    "id": "uuid",
    "name": "Febrero 2025",
    "status": "draft",
    "start_date": "2025-02-01"
  }
}
```

---

## 📤 Cargas (`/uploads`)

### POST `/uploads/receipts`
**Subir archivo recibos (admin/hr)**

```http
POST /uploads/receipts
Authorization: Bearer <hr_token>
Content-Type: multipart/form-data

file: <archivo.xlsx>
period_id: "uuid-período"
```

**Response 201**
```json
{
  "id": "uuid-upload",
  "filename": "carga_enero_2025.xlsx",
  "status": "validating",
  "created_at": "2025-01-26T10:30:00Z"
}
```

### GET `/uploads/receipts/{id}/preview`
**Vista previa validación**

```http
GET /uploads/receipts/uuid-upload/preview
Authorization: Bearer <hr_token>
```

**Response 200**
```json
{
  "upload_id": "uuid-upload",
  "status": "preview",
  "total_rows": 150,
  "valid_rows": 148,
  "error_rows": 2,
  "warning_rows": 5,
  "preview_data": [
    {
      "row": 1,
      "employee_rut": "12.345.678-9",
      "base_salary": 800000,
      "bonus_colacion": 45000,
      "status": "valid"
    }
  ],
  "errors": [
    {
      "row": 151,
      "field": "employee_rut",
      "code": "EMPLOYEE_NOT_ACTIVE",
      "message": "Empleado no activo en este período",
      "severity": "error"
    }
  ]
}
```

### POST `/uploads/receipts/{id}/confirm`
**Confirmar carga (admin/hr)**

```http
POST /uploads/receipts/uuid-upload/confirm
Authorization: Bearer <hr_token>
```

**Response 200**
```json
{
  "upload_id": "uuid-upload",
  "status": "confirmed",
  "processed_rows": 148,
  "skipped_rows": 2,
  "confirmed_at": "2025-01-26T11:00:00Z"
}
```

### GET `/uploads/receipts/{id}/errors`
**Reporte de errores**

```http
GET /uploads/receipts/uuid-upload/errors
Authorization: Bearer <hr_token>
```

**Response**: Archivo Excel/CSV con errores detallados

### GET `/uploads/receipts/template`
**Descargar plantilla**

```http
GET /uploads/receipts/template?format=xlsx
Authorization: Bearer <hr_token>
```

**Response**: Archivo Excel plantilla

### GET `/uploads/history`
**Historial de cargas**

```http
GET /uploads/history?page=1&size=20&period_id=uuid
Authorization: Bearer <hr_token>
```

---

## 📄 Recibos (`/receipts`)

### GET `/receipts`
**Listar recibos**

```http
GET /receipts?page=1&size=20&period_id=uuid&status=paid&employee_id=uuid
Authorization: Bearer <token>
```

**Response 200**
```json
{
  "items": [
    {
      "id": "uuid",
      "period_id": "uuid",
      "employee_id": "uuid",
      "issue_date": "2025-02-05",
      "payment_date": "2025-02-05",
      "days_worked": 22,
      "earnings": {
        "base_salary": 800000,
        "colacion": 45000,
        "movilizacion": 35000,
        "overtime": 55000
      },
      "deductions": {
        "afp": 80000,
        "health": 56000,
        "tax": 45000
      },
      "totals": {
        "gross": 985000,
        "taxable": 855000,
        "non_taxable": 80000,
        "deductions": 181000,
        "net": 804000
      },
      "status": "paid",
      "pdf_url": "/api/v1/receipts/uuid/pdf",
      "html_url": "/api/v1/receipts/uuid/html"
    }
  ],
  "total": 150,
  "page": 1,
  "size": 20,
  "pages": 8
}
```

### GET `/receipts/{id}`
**Detalle recibo**

```http
GET /receipts/550e8400-e29b-41d4-a716-446655440000
Authorization: Bearer <token>
```

### GET `/receipts/{id}/pdf`
**Descargar PDF**

```http
GET /receipts/550e8400-e29b-41d4-a716-446655440000/pdf
Authorization: Bearer <token>
```

**Response**: `application/pdf` (Content-Disposition: attachment)

### GET `/receipts/{id}/html`
**Ver HTML**

```http
GET /receipts/550e8400-e29b-41d4-a716-446655440000/html
Authorization: Bearer <token>
```

**Response**: `text/html`

### POST `/receipts/{id}/regenerate`
**Regenerar PDF (admin)**

```http
POST /receipts/550e8400-e29b-41d4-a716-446655440000/regenerate
Authorization: Bearer <admin_token>
```

### POST `/receipts/generate`
**Generar recibos período (admin)**

```http
POST /receipts/generate
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "period_id": "uuid-período",
  "employee_ids": ["uuid1", "uuid2"]  // Opcional, si vacío genera todos
}
```

**Response 202**
```json
{
  "job_id": "uuid-job",
  "status": "queued",
  "message": "Generación encolada. Se notificará al completar."
}
```

### GET `/receipts/{id}/share`
**Link temporal (24h)**

```http
GET /receipts/550e8400-e29b-41d4-a716-446655440000/share
Authorization: Bearer <token>
```

**Response 200**
```json
{
  "share_url": "https://recibos.clebc.cl/shared/uuid-token",
  "expires_at": "2025-01-16T10:30:00Z",
  "token": "uuid-token"
}
```

### GET `/receipts/verify/{id}`
**Verificar autenticidad (Público)**

```http
GET /receipts/verify/550e8400-e29b-41d4-a716-446655440000?h=sha256_hash
```

**Response 200**
```json
{
  "valid": true,
  "receipt": {
    "id": "uuid",
    "employee_name": "Juan Pérez",
    "employee_rut": "12.345.678-9",
    "period": "Enero 2025",
    "issue_date": "2025-02-05",
    "net_amount": 804000,
    "verification_hash": "sha256:abc123..."
  },
  "verified_at": "2025-01-20T10:30:00Z"
}
```

---

## 📊 Reportes (`/reports`)

### GET `/reports/payroll`
**Nómina período**

```http
GET /reports/payroll?period_id=uuid&format=xlsx
Authorization: Bearer <hr_token>
```

### GET `/reports/cost-center`
**Costos por centro de costo**

```http
GET /reports/cost-center?period_id=uuid&format=xlsx
Authorization: Bearer <hr_token>
```

### GET `/reports/comparative`
**Comparativo mensual**

```http
GET /reports/comparative?period_id=uuid&previous_periods=3&format=xlsx
Authorization: Bearer <hr_token>
```

### GET `/reports/tax`
**Base imponible / retenciones**

```http
GET /reports/tax?period_id=uuid&format=xlsx
Authorization: Bearer <hr_token>
```

### GET `/reports/afp-health`
**Cotizaciones AFP/Salud (Previred)**

```http
GET /reports/afp-health?period_id=uuid&format=txt
Authorization: Bearer <hr_token>
```

### GET `/reports/remuneration-book`
**Libro Remuneraciones (DT)**

```http
GET /reports/remuneration-book?period_id=uuid&format=txt
Authorization: Bearer <hr_token>
```

### POST `/reports/custom`
**Reporte personalizado**

```http
POST /reports/custom
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "name": "Reporte Custom",
  "query": {
    "select": ["employee.rut", "employee.full_name", "receipt.totals.net"],
    "from": "receipts",
    "joins": [
      {"table": "employees", "on": "receipts.employee_id = employees.id"}
    ],
    "where": {"period_id": "uuid"},
    "group_by": ["employee.id"]
  },
  "format": "xlsx"
}
```

### GET `/reports/scheduled`
**Reportes programados**

```http
GET /reports/scheduled
Authorization: Bearer <hr_token>
```

### POST `/reports/scheduled`
**Programar reporte**

```http
POST /reports/scheduled
Authorization: Bearer <hr_token>
Content-Type: application/json

{
  "report_type": "payroll",
  "period_id": "uuid",
  "schedule": "0 6 5 * *",  // Cron: día 5 a las 06:00
  "recipients": ["hr@clebc.cl", "finance@clebc.cl"],
  "format": "xlsx"
}
```

---

## ⚙️ Configuración (`/config`)

### GET `/config/concepts`
**Listar conceptos remuneracionales**

```http
GET /config/concepts
Authorization: Bearer <admin_token>
```

### POST `/config/concepts`
**Crear concepto (admin)**

```http
POST /config/concepts
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "code": "BONUS_PROD",
  "name": "Bono Productividad",
  "description": "Bono por metas trimestrales",
  "concept_type": "earning",
  "taxable": true,
  "formula": "base_salary * 0.1",
  "display_order": 10
}
```

### PATCH `/config/concepts/{code}`
**Actualizar concepto (admin)**

```http
PATCH /config/concepts/BONUS_PROD
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "formula": "base_salary * 0.15"
}
```

### GET `/config/parameters`
**Parámetros sistema**

```http
GET /config/parameters
Authorization: Bearer <admin_token>
```

### PATCH `/config/parameters`
**Actualizar parámetros (admin)**

```http
PATCH /config/parameters
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "min_salary": 500000,
  "max_overtime_monthly": 90
}
```

### GET `/config/afp-list`
**AFPs disponibles**

```http
GET /config/afp-list
Authorization: Bearer <token>
```

### GET `/config/health-list`
**Isapres/Fonasa**

```http
GET /config/health-list
Authorization: Bearer <token>
```

### GET `/config/tax-brackets`
**Tramos impuesto única**

```http
GET /config/tax-brackets?year=2025
Authorization: Bearer <admin_token>
```