# Referencia OpenAPI

Documentación completa de la API REST del Sistema CLEBC basada en la especificación OpenAPI 3.1.

## Información General

| Campo | Valor |
|-------|-------|
| **Versión API** | v1 |
| **Especificación** | OpenAPI 3.1.0 |
| **Base URL Produccion** | `https://api.recibos.clebc.cl/api/v1` |
| **Base URL Staging** | `https://api-staging.recibos.clebc.cl/api/v1` |
| **Base URL Desarrollo** | `http://localhost:8000/api/v1` |
| **Formato** | JSON |
| **Autenticación** | Bearer Token (JWT) |
| **Documentación Interactiva** | `/docs` (Swagger UI) / `/redoc` (ReDoc) |

## Descarga de Especificación

```bash
# JSON
curl https://api.recibos.clebc.cl/api/v1/openapi.json > openapi.json

# YAML
curl https://api.recibos.clebc.cl/api/v1/openapi.yaml > openapi.yaml
```

## Generación de Cliente (SDK)

### TypeScript/JavaScript
```bash
# Instalar openapi-generator
npm install @openapitools/openapi-generator-cli -g

# Generar cliente TypeScript/Axios
openapi-generator-cli generate \
  -i https://api.recibos.clebc.cl/api/v1/openapi.json \
  -g typescript-axios \
  -o ./src/api-client \
  --additional-properties=supportsES6=true,withInterfaces=true
```

### Python
```bash
# Generar cliente Python
openapi-generator-cli generate \
  -i https://api.recibos.clebc.cl/api/v1/openapi.json \
  -g python \
  -o ./python-client \
  --additional-properties=packageName=clebc_client
```

### Go
```bash
# Generar cliente Go
openapi-generator-cli generate \
  -i https://api.recibos.clebc.cl/api/v1/openapi.json \
  -g go \
  -o ./go-client \
  --additional-properties=packageName=clebc
```

---

## Estructura de la Especificación (Resumen)

### Info
```yaml
info:
  title: CLEBC Recibos API
  version: 1.0.0
  description: |
    API REST para el Sistema de Recibos de Sueldo CLEBC.
    
    ## Autenticación
    Todas las rutas (excepto `/auth/*`) requieren header:
    `Authorization: Bearer <access_token>`
    
    ## Rate Limiting
    Headers de respuesta incluyen:
    - `X-RateLimit-Limit`
    - `X-RateLimit-Remaining`
    - `X-RateLimit-Reset`
    - `Retry-After` (si excedido)
    
    ## Versioning
    Versión en URL path: `/api/v1/`
  contact:
    name: Equipo CLEBC
    email: api@clebc.cl
  license:
    name: Propietario
```

### Servers
```yaml
servers:
  - url: https://api.recibos.clebc.cl/api/v1
    description: Producción
  - url: https://api-staging.recibos.clebc.cl/api/v1
    description: Staging
  - url: http://localhost:8000/api/v1
    description: Desarrollo local
```

### Security Schemes
```yaml
components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
      description: |
        JWT Access Token obtenido via `/auth/login` o `/auth/refresh`
    ApiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key
      description: API Key para integraciones server-to-server (próximamente)
```

### Global Security
```yaml
security:
  - BearerAuth: []
```

---

## Esquemas Principales (Components)

### Error Response
```yaml
components:
  schemas:
    ErrorResponse:
      type: object
      required: [error]
      properties:
        error:
          type: object
          required: [code, message]
          properties:
            code:
              type: string
              example: "VALIDATION_ERROR"
            message:
              type: string
              example: "Datos de entrada inválidos"
            details:
              type: array
              items:
                $ref: '#/components/schemas/ErrorDetail'
            request_id:
              type: string
              format: uuid
              example: "550e8400-e29b-41d4-a716-446655440000"
    
    ErrorDetail:
      type: object
      properties:
        field:
          type: string
          example: "email"
        message:
          type: string
          example: "Formato de email inválido"
        code:
          type: string
          example: "INVALID_EMAIL"
```

### Pagination
```yaml
    PaginatedResponse:
      type: object
      required: [items, total, page, size, pages]
      properties:
        items:
          type: array
          items: {}
        total:
          type: integer
          example: 150
        page:
          type: integer
          example: 2
        size:
          type: integer
          example: 25
        pages:
          type: integer
          example: 6
        has_next:
          type: boolean
          example: true
        has_prev:
          type: boolean
          example: true
```

### User
```yaml
    User:
      type: object
      properties:
        id:
          type: string
          format: uuid
        email:
          type: string
          format: email
        full_name:
          type: string
        role:
          type: string
          enum: [admin, hr, supervisor, employee]
        is_active:
          type: boolean
        two_fa_enabled:
          type: boolean
        last_login_at:
          type: string
          format: date-time
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time
```

### Employee
```yaml
    Employee:
      type: object
      properties:
        id:
          type: string
          format: uuid
        user_id:
          type: string
          format: uuid
        rut:
          type: string
          pattern: '^\d{1,2}\.\d{3}\.\d{3}-[\dkK]$'
          example: "12.345.678-9"
        full_name:
          type: string
        email:
          type: string
          format: email
        phone:
          type: string
        address:
          type: string
        hire_date:
          type: string
          format: date
        status:
          type: string
          enum: [active, inactive, on_leave, terminated]
        contract:
          $ref: '#/components/schemas/Contract'
        salary:
          $ref: '#/components/schemas/Salary'
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time
```

### Contract
```yaml
    Contract:
      type: object
      properties:
        id:
          type: string
          format: uuid
        contract_type:
          type: string
          enum: [indefinite, fixed_term, honorarios, practice]
        start_date:
          type: string
          format: date
        end_date:
          type: string
          format: date
          nullable: true
        position:
          type: string
        department:
          type: string
        work_schedule:
          type: string
          enum: [full_time, part_time, shifts]
        weekly_hours:
          type: integer
          default: 45
        afp_code:
          type: string
        health_code:
          type: string
        base_salary:
          type: integer
          description: "CLP sin decimales"
        salary_currency:
          type: string
          default: "CLP"
```

### Period
```yaml
    Period:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
          example: "Enero 2025"
        year:
          type: integer
          example: 2025
        month:
          type: integer
          minimum: 1
          maximum: 12
        start_date:
          type: string
          format: date
        end_date:
          type: string
          format: date
        payment_date:
          type: string
          format: date
        cutoff_date:
          type: string
          format: date
        status:
          type: string
          enum: [draft, open, validating, closed, paid, voided]
        responsible_id:
          type: string
          format: uuid
        total_employees:
          type: integer
        total_gross:
          type: integer
        total_net:
          type: integer
        opened_at:
          type: string
          format: date-time
        closed_at:
          type: string
          format: date-time
        paid_at:
          type: string
          format: date-time
```

### Receipt
```yaml
    Receipt:
      type: object
      properties:
        id:
          type: string
          format: uuid
        period_id:
          type: string
          format: uuid
        employee_id:
          type: string
          format: uuid
        issue_date:
          type: string
          format: date
        payment_date:
          type: string
          format: date
        days_worked:
          type: integer
        earnings:
          type: object
          additionalProperties:
            type: integer
          example:
            base_salary: 800000
            colacion: 45000
            movilizacion: 35000
            overtime: 55000
        deductions:
          type: object
          additionalProperties:
            type: integer
          example:
            afp: 80000
            health: 56000
            tax: 45000
            loan: 25000
        totals:
          type: object
          required: [gross, deductions, net]
          properties:
            gross:
              type: integer
            taxable:
              type: integer
            non_taxable:
              type: integer
            deductions:
              type: integer
            net:
              type: integer
        status:
          type: string
          enum: [draft, paid, pending, rejected, voided]
        verification_hash:
          type: string
          pattern: '^sha256:[a-f0-9]{64}$'
        pdf_url:
          type: string
          format: uri
        html_url:
          type: string
          format: uri
```

### Upload
```yaml
    Upload:
      type: object
      properties:
        id:
          type: string
          format: uuid
        period_id:
          type: string
          format: uuid
        filename:
          type: string
        status:
          type: string
          enum: [pending, validating, preview, confirmed, failed]
        total_rows:
          type: integer
        valid_rows:
          type: integer
        error_rows:
          type: integer
        warning_rows:
          type: integer
        preview_url:
          type: string
          format: uri
        errors_url:
          type: string
          format: uri
        uploaded_by:
          type: string
          format: uuid
        confirmed_by:
          type: string
          format: uuid
        created_at:
          type: string
          format: date-time
        confirmed_at:
          type: string
          format: date-time
```

---

## Endpoints por Categoría

### Autenticación (`/auth`)

| Método | Path | Resumen | Auth |
|--------|------|---------|------|
| POST | `/auth/login` | Iniciar sesión | No |
| POST | `/auth/refresh` | Renovar access token | No* |
| POST | `/auth/logout` | Cerrar sesión | Sí |
| POST | `/auth/logout-all` | Cerrar todas sesiones | Sí |
| GET | `/auth/me` | Usuario actual | Sí |
| POST | `/auth/2fa/setup` | Configurar 2FA | Sí |
| POST | `/auth/2fa/verify` | Verificar código 2FA | Sí |
| POST | `/auth/2fa/disable` | Deshabilitar 2FA | Sí |
| GET | `/auth/2fa/backup-codes` | Ver códigos respaldo | Sí |
| POST | `/auth/2fa/backup-codes/regenerate` | Regenerar códigos | Sí |
| POST | `/auth/password/change` | Cambiar contraseña | Sí |
| POST | `/auth/password/reset-request` | Solicitar reset | No |
| POST | `/auth/password/reset-confirm` | Confirmar reset | No |

*Requiere refresh token en body o cookie

### Usuarios (`/users`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| GET | `/users` | Listar usuarios (paginado) | admin, hr |
| POST | `/users` | Crear usuario | admin |
| GET | `/users/{id}` | Obtener usuario | admin, hr, owner |
| PATCH | `/users/{id}` | Actualizar usuario | admin, hr, owner* |
| DELETE | `/users/{id}` | Desactivar usuario | admin |
| POST | `/users/{id}/activate` | Activar usuario | admin |
| POST | `/users/{id}/reset-password` | Reset password admin | admin |

### Empleados (`/employees`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| GET | `/employees` | Listar empleados (filtros, paginación) | admin, hr, supervisor |
| POST | `/employees` | Crear empleado | admin, hr |
| GET | `/employees/{id}` | Detalle empleado | admin, hr, supervisor, owner |
| PATCH | `/employees/{id}` | Actualizar empleado | admin, hr |
| DELETE | `/employees/{id}` | Desactivar empleado | admin |
| GET | `/employees/{id}/contract` | Contrato actual | admin, hr, owner |
| POST | `/employees/{id}/contract` | Crear/actualizar contrato | admin, hr |
| GET | `/employees/{id}/salary-history` | Historial salarial | admin, hr |
| GET | `/employees/{id}/documents` | Documentos | admin, hr, owner |
| POST | `/employees/{id}/documents` | Subir documento | admin, hr |
| GET | `/employees/export` | Exportar CSV/Excel | admin, hr |
| POST | `/employees/import` | Importar masivo | admin, hr |

### Períodos (`/periods`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| GET | `/periods` | Listar períodos | admin, hr |
| POST | `/periods` | Crear período | admin, hr |
| GET | `/periods/{id}` | Detalle período | admin, hr |
| PATCH | `/periods/{id}` | Actualizar período | admin, hr |
| POST | `/periods/{id}/open` | Abrir para carga | admin, hr |
| POST | `/periods/{id}/close` | Cerrar período | admin, hr |
| POST | `/periods/{id}/reopen` | Reabrir (solo admin) | admin |
| GET | `/periods/{id}/status` | Estado de carga | admin, hr |
| GET | `/periods/current` | Período actual/próximo | Todos |

### Cargas (`/uploads`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| POST | `/uploads/receipts` | Subir archivo recibos | admin, hr |
| GET | `/uploads/receipts/{id}/preview` | Vista previa validación | admin, hr |
| POST | `/uploads/receipts/{id}/confirm` | Confirmar carga | admin, hr |
| GET | `/uploads/receipts/{id}/errors` | Reporte de errores | admin, hr |
| GET | `/uploads/receipts/template` | Descargar plantilla | admin, hr |
| GET | `/uploads/history` | Historial de cargas | admin, hr |

### Recibos (`/receipts`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| GET | `/receipts` | Listar recibos (filtros, paginación) | admin, hr, supervisor, employee* |
| GET | `/receipts/{id}` | Detalle recibo | admin, hr, owner |
| GET | `/receipts/{id}/pdf` | Descargar PDF | admin, hr, owner |
| GET | `/receipts/{id}/html` | Ver HTML | admin, hr, owner |
| POST | `/receipts/{id}/regenerate` | Regenerar PDF | admin |
| POST | `/receipts/generate` | Generar recibos período | admin |
| GET | `/receipts/{id}/share` | Link temporal (24h) | admin, hr, owner |
| GET | `/receipts/verify/{id}` | Verificar autenticidad | Público |

*Employee ve solo sus propios recibos

### Reportes (`/reports`)

| Método | Path | Resumen | Roles |
|--------|------|---------|-------|
| GET | `/reports/payroll` | Nómina período | admin, hr |
| GET | `/reports/cost-center` | Costos por centro | admin, hr |
| GET | `/reports/comparative` | Comparativo mensual | admin, hr |
| GET | `/reports/tax` | Base imponible/retenciones | admin, hr |
| GET | `/reports/afp-health` | Cotizaciones AFP/Salud | admin, hr |
| GET | `/reports/remuneration-book` | Libro remuneraciones | admin, hr |
| POST | `/reports/custom` | Reporte personalizado | admin, hr |
| GET | `/reports/scheduled` | Reportes programados | admin, hr |
| POST | `/reports/scheduled` | Programar reporte | admin |

---

## Parámetros de Query Comunes

### Paginación
```yaml
parameters:
  - name: page
    in: query
    schema:
      type: integer
      minimum: 1
      default: 1
    description: Número de página (1-indexed)
  - name: size
    in: query
    schema:
      type: integer
      minimum: 1
      maximum: 100
      default: 20
    description: Items por página
  - name: sort
    in: query
    schema:
      type: string
    description: Campo para ordenar
  - name: order
    in: query
    schema:
      type: string
      enum: [asc, desc]
      default: desc
    description: Orden ascendente o descendente
```

### Filtros Empleados
```yaml
  - name: department
    in: query
    schema:
      type: string
    description: Filtrar por departamento exacto
  - name: status
    in: query
    schema:
      type: string
      enum: [active, inactive, on_leave]
    description: Estado del empleado
  - name: contract_type
    in: query
    schema:
      type: string
      enum: [indefinite, fixed_term, honorarios, practice]
  - name: search
    in: query
    schema:
      type: string
    description: Búsqueda en nombre, RUT, email
  - name: hire_date_from
    in: query
    schema:
      type: string
      format: date
  - name: hire_date_to
    in: query
    schema:
      type: string
      format: date
```

### Filtros Recibos
```yaml
  - name: period_id
    in: query
    schema:
      type: string
      format: uuid
  - name: employee_id
    in: query
    schema:
      type: string
      format: uuid
  - name: status
    in: query
    schema:
      type: string
      enum: [draft, paid, pending, rejected]
  - name: min_net
    in: query
    schema:
      type: integer
  - name: max_net
    in: query
    schema:
      type: integer
  - name: issue_date_from
    in: query
    schema:
      type: string
      format: date
  - name: issue_date_to
    in: query
    schema:
      type: string
      format: date
```

---

## Códigos de Respuesta HTTP

| Código | Descripción | Uso |
|--------|-------------|-----|
| `200` | OK | GET, PATCH, POST exitosos |
| `201` | Created | POST creaciones exitosas |
| `204` | No Content | DELETE exitosos |
| `400` | Bad Request | Validación fallida, JSON inválido |
| `401` | Unauthorized | Token faltante, expirado, inválido |
| `403` | Forbidden | Sin permisos, 2FA requerido |
| `404` | Not Found | Recurso no existe |
| `409` | Conflict | Duplicado, estado inválido para operación |
| `422` | Unprocessable Entity | Regla de negocio violada |
| `429` | Too Many Requests | Rate limit excedido |
| `500` | Internal Server Error | Error inesperado servidor |
| `503` | Service Unavailable | Mantenimiento, dependencias caídas |

---

## Versionado y Deprecación

### Headers de Versión
```http
# Request
X-Client-Version: 1.2.3
Accept: application/vnd.clebc.v1+json

# Response
X-API-Version: 1.0.0
X-API-Deprecation: false
Sunset: Sat, 01 Jan 2026 00:00:00 GMT  # Si deprecado
```

### Política de Versiones
- **v1**: Actual, soporte completo
- **v2** (futuro): Cambios breaking en nueva URL `/api/v2/`
- **Deprecación**: 12 meses aviso, header `Sunset`
- **Eliminación**: Después de fecha Sunset

---

## Webhooks (Próximamente)

### Eventos
```yaml
components:
  schemas:
    WebhookEvent:
      type: object
      properties:
        id:
          type: string
          format: uuid
        event_type:
          type: string
          enum: [receipt.generated, receipt.paid, period.closed, employee.created, employee.updated, upload.completed]
        timestamp:
          type: string
          format: date-time
        payload:
          type: object
```

### Verificación
```http
X-Webhook-Signature: sha256=abc123...
X-Webhook-Timestamp: 1705324800
X-Webhook-Id: evt_abc123
```

---

## Changelog API

### v1.0.0 (2025-01-15) - Initial Release
- Autenticación JWT + 2FA TOTP
- CRUD Empleados, Períodos, Recibos
- Cargas masivas Excel/CSV
- Generación PDF recibos
- Reportes: Nómina, Costos, Previred, Libro Remuneraciones
- Webhooks (beta)