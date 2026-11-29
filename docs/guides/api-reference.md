# API Reference

Referencia completa de la API REST del sistema CLEBC.

## Información General

| Item | Valor |
|------|-------|
| **Base URL (prod)** | `https://api.recibos.clebc.cl/api/v1` |
| **Base URL (dev)** | `http://localhost:8000/api/v1` |
| **Protocolo** | HTTPS (producción) / HTTP (desarrollo) |
| **Formato** | JSON (request/response) |
| **Autenticación** | Bearer Token (JWT) |
| **Versión actual** | v1 |
| **Documentación interactiva** | `/docs` (Swagger UI) / `/redoc` (ReDoc) |

## Autenticación

### Headers Requeridos

```http
Authorization: Bearer <access_token>
Content-Type: application/json
Accept: application/json
X-Request-ID: <uuid>           # Opcional, para tracing
X-Client-Version: <version>    # Opcional, versión del cliente
```

### Obtener Tokens

```bash
# Login
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@clebc.cl","password":"Password123!"}'

# Refresh
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'
```

---

## Endpoints

### Autenticación (`/auth`)

| Método | Endpoint | Descripción | Auth |
|--------|----------|-------------|------|
| `POST` | `/auth/login` | Iniciar sesión | No |
| `POST` | `/auth/refresh` | Renovar access token | No* |
| `POST` | `/auth/logout` | Cerrar sesión | Sí |
| `POST` | `/auth/logout-all` | Cerrar todas sesiones | Sí |
| `GET` | `/auth/me` | Usuario actual | Sí |
| `POST` | `/auth/2fa/setup` | Configurar 2FA | Sí |
| `POST` | `/auth/2fa/verify` | Verificar código 2FA | Sí |
| `POST` | `/auth/2fa/disable` | Deshabilitar 2FA | Sí |
| `GET` | `/auth/2fa/backup-codes` | Ver códigos respaldo | Sí |
| `POST` | `/auth/2fa/backup-codes/regenerate` | Regenerar códigos | Sí |
| `POST` | `/auth/password/change` | Cambiar password | Sí |
| `POST` | `/auth/password/reset-request` | Solicitar reset | No |
| `POST` | `/auth/password/reset-confirm` | Confirmar reset | No |

*Requiere refresh token en body o cookie

### Usuarios (`/users`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/users` | Listar usuarios (paginado) | admin, hr |
| `POST` | `/users` | Crear usuario | admin |
| `GET` | `/users/{id}` | Obtener usuario | admin, hr, owner |
| `PATCH` | `/users/{id}` | Actualizar usuario | admin, hr, owner* |
| `DELETE` | `/users/{id}` | Desactivar usuario | admin |
| `POST` | `/users/{id}/activate` | Activar usuario | admin |
| `POST` | `/users/{id}/reset-password` | Reset password admin | admin |
| `GET` | `/users/{id}/receipts` | Recibos del usuario | admin, hr, owner |
| `GET` | `/users/{id}/audit-log` | Log de auditoría | admin |

*Owner = el propio usuario (campos limitados)

### Empleados (`/employees`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/employees` | Listar empleados (paginado, filtros) | admin, hr, supervisor |
| `POST` | `/employees` | Crear empleado | admin, hr |
| `GET` | `/employees/{id}` | Detalle empleado | admin, hr, supervisor, owner |
| `PATCH` | `/employees/{id}` | Actualizar empleado | admin, hr |
| `DELETE` | `/employees/{id}` | Desactivar empleado | admin |
| `GET` | `/employees/{id}/contract` | Contrato actual | admin, hr, owner |
| `POST` | `/employees/{id}/contract` | Crear/actualizar contrato | admin, hr |
| `GET` | `/employees/{id}/salary-history` | Historial salarial | admin, hr |
| `GET` | `/employees/{id}/documents` | Documentos | admin, hr, owner |
| `POST` | `/employees/{id}/documents` | Subir documento | admin, hr |
| `GET` | `/employees/export` | Exportar CSV/Excel | admin, hr |
| `POST` | `/employees/import` | Importar masivo | admin, hr |

### Períodos (`/periods`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/periods` | Listar períodos | admin, hr |
| `POST` | `/periods` | Crear período | admin, hr |
| `GET` | `/periods/{id}` | Detalle período | admin, hr |
| `PATCH` | `/periods/{id}` | Actualizar período | admin, hr |
| `POST` | `/periods/{id}/open` | Abrir para carga | admin, hr |
| `POST` | `/periods/{id}/close` | Cerrar período | admin, hr |
| `POST` | `/periods/{id}/reopen` | Reabrir (solo admin) | admin |
| `GET` | `/periods/{id}/status` | Estado de carga | admin, hr |
| `GET` | `/periods/current` | Período actual/próximo | Todos |

### Cargas (`/uploads`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `POST` | `/uploads/receipts` | Subir archivo recibos | admin, hr |
| `GET` | `/uploads/receipts/{id}/preview` | Vista previa validación | admin, hr |
| `POST` | `/uploads/receipts/{id}/confirm` | Confirmar carga | admin, hr |
| `GET` | `/uploads/receipts/{id}/errors` | Reporte de errores | admin, hr |
| `GET` | `/uploads/receipts/template` | Descargar plantilla | admin, hr |
| `GET` | `/uploads/history` | Historial de cargas | admin, hr |

### Recibos (`/receipts`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/receipts` | Listar recibos (filtros, paginación) | admin, hr, supervisor, employee* |
| `GET` | `/receipts/{id}` | Detalle recibo | admin, hr, owner |
| `GET` | `/receipts/{id}/pdf` | Descargar PDF | admin, hr, owner |
| `GET` | `/receipts/{id}/html` | Ver HTML | admin, hr, owner |
| `POST` | `/receipts/{id}/regenerate` | Regenerar PDF | admin |
| `POST` | `/receipts/generate` | Generar recibos período | admin |
| `GET` | `/receipts/{id}/share` | Link temporal (24h) | admin, hr, owner |
| `GET` | `/receipts/verify/{id}` | Verificar autenticidad | Público |

*Employee ve solo sus propios recibos

### Reportes (`/reports`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/reports/payroll` | Nómina período | admin, hr |
| `GET` | `/reports/cost-center` | Costos por centro | admin, hr |
| `GET` | `/reports/comparative` | Comparativo mensual | admin, hr |
| `GET` | `/reports/tax` | Base imponible/retenciones | admin, hr |
| `GET` | `/reports/afp-health` | Cotizaciones AFP/Salud | admin, hr |
| `GET` | `/reports/remuneration-book` | Libro remuneraciones | admin, hr |
| `POST` | `/reports/custom` | Reporte personalizado | admin, hr |
| `GET` | `/reports/scheduled` | Reportes programados | admin, hr |
| `POST` | `/reports/scheduled` | Programar reporte | admin |

### Configuración (`/config`)

| Método | Endpoint | Descripción | Roles |
|--------|----------|-------------|-------|
| `GET` | `/config/concepts` | Listar conceptos | admin, hr |
| `POST` | `/config/concepts` | Crear concepto | admin |
| `PATCH` | `/config/concepts/{code}` | Actualizar concepto | admin |
| `GET` | `/config/parameters` | Parámetros sistema | admin |
| `PATCH` | `/config/parameters` | Actualizar parámetros | admin |
| `GET` | `/config/afp-list` | AFPs disponibles | admin, hr |
| `GET` | `/config/health-list` | Isapres/Fonasa | admin, hr |
| `GET` | `/config/tax-brackets` | Tramos impuesto | admin |

---

## Modelos de Datos

### User

```json
{
  "id": "uuid",
  "email": "user@clebc.cl",
  "full_name": "Juan Pérez",
  "role": "employee",
  "is_active": true,
  "two_fa_enabled": true,
  "last_login": "2025-01-15T10:30:00Z",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:30:00Z"
}
```

### Employee

```json
{
  "id": "uuid",
  "user_id": "uuid",
  "rut": "12.345.678-9",
  "full_name": "Juan Pérez",
  "email": "juan@clebc.cl",
  "phone": "+56912345678",
  "address": "Av. Siempre Viva 123",
  "emergency_contact": {
    "name": "María Pérez",
    "phone": "+56987654321",
    "relationship": "Cónyuge"
  },
  "bank_account": {
    "bank": "Banco de Chile",
    "account_type": "checking",
    "account_number": "1234567890",
    "email": "juan@clebc.cl"
  },
  "contract": {
    "id": "uuid",
    "type": "indefinite",
    "start_date": "2024-01-15",
    "end_date": null,
    "position": "Desarrollador Senior",
    "department": "Tecnología",
    "work_schedule": "full_time",
    "afp": "Providencia",
    "health": "Fonasa"
  },
  "salary": {
    "base": 800000,
    "bonuses": {
      "colacion": 45000,
      "movilizacion": 35000
    }
  },
  "status": "active",
  "hire_date": "2024-01-15",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:30:00Z"
}
```

### Period

```json
{
  "id": "uuid",
  "name": "Enero 2025",
  "year": 2025,
  "month": 1,
  "start_date": "2025-01-01",
  "end_date": "2025-01-31",
  "payment_date": "2025-02-05",
  "cutoff_date": "2025-01-25",
  "status": "closed",
  "responsible_id": "uuid",
  "employee_count": 150,
  "total_gross": 125000000,
  "total_net": 98000000,
  "created_at": "2024-12-15T10:30:00Z",
  "closed_at": "2025-01-26T14:00:00Z",
  "paid_at": "2025-02-05T09:00:00Z"
}
```

### Receipt

```json
{
  "id": "uuid",
  "employee_id": "uuid",
  "period_id": "uuid",
  "period_name": "Enero 2025",
  "issue_date": "2025-02-05",
  "payment_date": "2025-02-05",
  "days_worked": 22,
  "earnings": {
    "base_salary": 800000,
    "colacion": 45000,
    "movilizacion": 35000,
    "overtime": 55000,
    "commission": 50000,
    "other": 0
  },
  "deductions": {
    "afp": 80000,
    "health": 56000,
    "tax": 45000,
    "loan": 25000,
    "other": 0
  },
  "totals": {
    "gross": 985000,
    "deductions": 206000,
    "net": 779000
  },
  "status": "paid",
  "pdf_url": "/api/v1/receipts/uuid/pdf",
  "html_url": "/api/v1/receipts/uuid/html",
  "verification_hash": "sha256:abc123...",
  "created_at": "2025-02-05T09:00:00Z"
}
```

### Upload (Carga masiva)

```json
{
  "id": "uuid",
  "filename": "carga_enero_2025.xlsx",
  "period_id": "uuid",
  "status": "completed",
  "total_rows": 150,
  "valid_rows": 148,
  "error_rows": 2,
  "preview_url": "/api/v1/uploads/uuid/preview",
  "errors_url": "/api/v1/uploads/uuid/errors",
  "uploaded_by": "uuid",
  "uploaded_at": "2025-01-26T10:30:00Z",
  "confirmed_at": "2025-01-26T11:00:00Z"
}
```

---

## Paginación

### Request

```http
GET /api/v1/employees?page=2&size=25&sort=full_name&order=asc
```

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `page` | integer | 1 | Número de página (1-indexed) |
| `size` | integer | 20 | Items por página (max 100) |
| `sort` | string | `created_at` | Campo para ordenar |
| `order` | string | `desc` | `asc` o `desc` |

### Response

```json
{
  "items": [...],
  "total": 150,
  "page": 2,
  "size": 25,
  "pages": 6,
  "has_next": true,
  "has_prev": true
}
```

---

## Filtros Comunes

### Empleados

```http
GET /api/v1/employees?department=Tecnología&status=active&search=juan&contract_type=indefinite
```

| Filtro | Tipo | Descripción |
|--------|------|-------------|
| `department` | string | Nombre exacto del departamento |
| `status` | string | `active`, `inactive`, `on_leave` |
| `contract_type` | string | `indefinite`, `fixed_term`, `honorarios`, `practice` |
| `search` | string | Busca en nombre, RUT, email |
| `hire_date_from` | date | Fecha ingreso desde |
| `hire_date_to` | date | Fecha ingreso hasta |

### Recibos

```http
GET /api/v1/receipts?period_id=uuid&status=paid&employee_id=uuid&min_net=500000&max_net=1000000
```

| Filtro | Tipo | Descripción |
|--------|------|-------------|
| `period_id` | uuid | Filtrar por período |
| `employee_id` | uuid | Filtrar por empleado |
| `status` | string | `draft`, `paid`, `pending`, `rejected` |
| `min_net` | integer | Mínimo líquido |
| `max_net` | integer | Máximo líquido |
| `issue_date_from` | date | Fecha emisión desde |
| `issue_date_to` | date | Fecha emisión hasta |

---

## Códigos de Error

### Formato Estándar

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Datos de entrada inválidos",
    "details": [
      {
        "field": "email",
        "message": "Formato de email inválido",
        "code": "INVALID_EMAIL"
      }
    ],
    "request_id": "uuid"
  }
}
```

### Códigos HTTP

| Código | Significado |
|--------|-------------|
| `200` | OK |
| `201` | Created |
| `204` | No Content |
| `400` | Bad Request (validación) |
| `401` | Unauthorized (token inválido/expirado) |
| `403` | Forbidden (sin permisos) |
| `404` | Not Found |
| `409` | Conflict (duplicado, estado inválido) |
| `422` | Unprocessable Entity (regla de negocio) |
| `429` | Too Many Requests (rate limit) |
| `500` | Internal Server Error |
| `503` | Service Unavailable |

### Códigos de Error de Negocio

| Código | HTTP | Descripción |
|--------|------|-------------|
| `INVALID_CREDENTIALS` | 401 | Email/password incorrectos |
| `TOKEN_EXPIRED` | 401 | Access token expirado |
| `INVALID_TOKEN` | 401 | Token malformado o firma inválida |
| `REFRESH_TOKEN_EXPIRED` | 401 | Refresh token expirado (re-login) |
| `REFRESH_TOKEN_REVOKED` | 401 | Refresh token revocado (logout) |
| `2FA_REQUIRED` | 403 | Se requiere verificación 2FA |
| `INVALID_2FA_CODE` | 400 | Código TOTP/backup inválido |
| `2FA_ALREADY_ENABLED` | 409 | 2FA ya configurado |
| `BACKUP_CODE_USED` | 400 | Código de respaldo ya usado |
| `BACKUP_CODES_EXHAUSTED` | 400 | Sin códigos de respaldo |
| `WEAK_PASSWORD` | 400 | Contraseña no cumple política |
| `PASSWORD_REUSE` | 400 | Contraseña usada recientemente |
| `EMAIL_ALREADY_EXISTS` | 409 | Email ya registrado |
| `RUT_ALREADY_EXISTS` | 409 | RUT ya registrado |
| `INVALID_RUT` | 400 | RUT chileno inválido |
| `EMPLOYEE_NOT_ACTIVE` | 422 | Empleado no activo en período |
| `PERIOD_NOT_OPEN` | 422 | Período no abierto para carga |
| `PERIOD_ALREADY_CLOSED` | 409 | Período ya cerrado |
| `RECEIPT_ALREADY_GENERATED` | 409 | Recibo ya existe |
| `INSUFFICIENT_PERMISSIONS` | 403 | Sin permisos para la acción |
| `RATE_LIMIT_EXCEEDED` | 429 | Límite de requests excedido |
| `FILE_TOO_LARGE` | 413 | Archivo excede tamaño máximo |
| `INVALID_FILE_FORMAT` | 400 | Formato de archivo no soportado |
| `VALIDATION_FAILED` | 422 | Validación de datos falló |

---

## Rate Limiting

### Límites por Endpoint

| Endpoint/Grupo | Límite | Ventana | Headers |
|----------------|--------|---------|---------|
| `POST /auth/login` | 5 | 15 min | `X-RateLimit-Limit: 5` |
| `POST /auth/2fa/verify` | 10 | 5 min | `Retry-After: 300` |
| `POST /auth/refresh` | 30 | 1 min | |
| `POST /auth/password/reset` | 3 | 1 hora | |
| `GET /api/v1/*` | 100 | 1 min | |
| `POST/PATCH/DELETE /api/v1/*` | 50 | 1 min | |
| `GET /reports/*` | 10 | 1 min | |
| `POST /uploads/*` | 5 | 5 min | |

### Headers de Respuesta

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1705324800
Retry-After: 60          # Solo si excedido (segundos)
```

### Manejo en Cliente

```typescript
async function apiRequest(url, options) {
  const response = await fetch(url, options);
  
  if (response.status === 429) {
    const retryAfter = parseInt(response.headers.get('Retry-After') || '60');
    await sleep(retryAfter * 1000);
    return apiRequest(url, options); // Reintento
  }
  
  return response;
}
```

---

## Webhooks (Próximamente)

### Eventos Disponibles

| Evento | Descripción | Payload |
|--------|-------------|---------|
| `receipt.generated` | Recibo generado | Receipt |
| `receipt.paid` | Recibo marcado pagado | Receipt |
| `period.closed` | Período cerrado | Period |
| `employee.created` | Empleado creado | Employee |
| `employee.updated` | Empleado actualizado | Employee |
| `upload.completed` | Carga masiva completada | Upload |

### Configuración

```bash
# En .env
WEBHOOK_URL=https://tu-sistema.com/webhooks/clebc
WEBHOOK_SECRET=tu_webhook_secret
WEBHOOK_EVENTS=receipt.generated,receipt.paid,period.closed
```

### Verificación de Firma

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    expected = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```

---

## SDKs y Ejemplos

### JavaScript/TypeScript

```typescript
// cliente-api.ts
class ClebcApiClient {
  private baseUrl: string;
  private accessToken: string | null = null;
  private refreshToken: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  async login(email: string, password: string) {
    const res = await fetch(`${this.baseUrl}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    
    const data = await res.json();
    this.accessToken = data.access_token;
    this.refreshToken = data.refresh_token;
    return data;
  }

  async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${this.accessToken}`,
      ...options.headers
    };

    let res = await fetch(`${this.baseUrl}${endpoint}`, { ...options, headers });

    if (res.status === 401 && this.refreshToken) {
      await this.refresh();
      headers['Authorization'] = `Bearer ${this.accessToken}`;
      res = await fetch(`${this.baseUrl}${endpoint}`, { ...options, headers });
    }

    return res.json();
  }

  private async refresh() {
    const res = await fetch(`${this.baseUrl}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: this.refreshToken })
    });
    const data = await res.json();
    this.accessToken = data.access_token;
  }

  // Métodos de conveniencia
  getEmployees(params?: any) {
    const qs = new URLSearchParams(params).toString();
    return this.request<PaginatedResponse<Employee>>(`/employees?${qs}`);
  }

  getReceipts(params?: any) {
    const qs = new URLSearchParams(params).toString();
    return this.request<PaginatedResponse<Receipt>>(`/receipts?${qs}`);
  }

  downloadReceiptPdf(receiptId: string) {
    return fetch(`${this.baseUrl}/receipts/${receiptId}/pdf`, {
      headers: { 'Authorization': `Bearer ${this.accessToken}` }
    }).then(r => r.blob());
  }
}
```

### Python

```python
# clebc_client.py
import httpx
from typing import Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class ClebcClient:
    base_url: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    
    def _headers(self) -> Dict[str, str]:
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.access_token}' if self.access_token else ''
        }
    
    def login(self, email: str, password: str) -> Dict[str, Any]:
        with httpx.Client() as client:
            response = client.post(
                f'{self.base_url}/auth/login',
                json={'email': email, 'password': password}
            )
            response.raise_for_status()
            data = response.json()
            self.access_token = data['access_token']
            self.refresh_token = data['refresh_token']
            return data
    
    def _request(self, method: str, endpoint: str, **kwargs) -> httpx.Response:
        with httpx.Client() as client:
            response = client.request(
                method,
                f'{self.base_url}{endpoint}',
                headers=self._headers(),
                **kwargs
            )
            
            if response.status_code == 401 and self.refresh_token:
                self._refresh()
                response = client.request(
                    method,
                    f'{self.base_url}{endpoint}',
                    headers=self._headers(),
                    **kwargs
                )
            
            response.raise_for_status()
            return response
    
    def _refresh(self):
        with httpx.Client() as client:
            response = client.post(
                f'{self.base_url}/auth/refresh',
                json={'refresh_token': self.refresh_token}
            )
            response.raise_for_status()
            self.access_token = response.json()['access_token']
    
    def get_employees(self, **params) -> Dict[str, Any]:
        return self._request('GET', '/employees', params=params).json()
    
    def get_receipts(self, **params) -> Dict[str, Any]:
        return self._request('GET', '/receipts', params=params).json()
    
    def download_receipt_pdf(self, receipt_id: str) -> bytes:
        response = self._request('GET', f'/receipts/{receipt_id}/pdf')
        return response.content

# Uso
client = ClebcClient('https://api.recibos.clebc.cl/api/v1')
client.login('admin@clebc.cl', 'Admin123!')
employees = client.get_employees(page=1, size=50, department='Tecnología')
```