# Códigos de Error Estandarizados

Catálogo completo de códigos de error de la API CLEBC con causas, soluciones y ejemplos.

## Formato de Respuesta de Error

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Descripción legible del error",
    "details": [
      {
        "field": "email",
        "message": "Formato de email inválido",
        "code": "INVALID_EMAIL"
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

---

## Códigos por Categoría

### 🔐 Autenticación y Autorización

| Código | HTTP | Descripción | Causa Común | Solución |
|--------|------|-------------|-------------|----------|
| `INVALID_CREDENTIALS` | 401 | Credenciales inválidas | Email/password incorrectos | Verificar credenciales, caps lock |
| `TOKEN_EXPIRED` | 401 | Access token expirado | Token > 15-30 min | Usar refresh token |
| `INVALID_TOKEN` | 401 | Token malformado/firma inválida | Token corrupto, clock skew | Re-login, verificar reloj servidor |
| `REFRESH_TOKEN_EXPIRED` | 401 | Refresh token expirado | > 7 días sin uso | Re-login completo |
| `REFRESH_TOKEN_REVOKED` | 401 | Refresh token revocado | Logout, logout-all, brecha | Re-login completo |
| `INVALID_REFRESH_TOKEN` | 401 | Refresh token inválido | Token corrupto, wrong type | Re-login completo |
| `INVALID_2FA_CODE` | 400 | Código 2FA inválido | TOTP wrong, backup usado | Verificar hora dispositivo, usar backup |
| `CHALLENGE_EXPIRED` | 400 | Challenge 2FA expirado | > 5 min sin verificar | Reintentar login |
| `CHALLENGE_MAX_ATTEMPTS` | 400 | Máx intentos challenge | 3 intentos fallidos | Reintentar login |
| `BACKUP_CODE_USED` | 400 | Código backup ya usado | Código de un solo uso | Usar otro código backup |
| `BACKUP_CODES_EXHAUSTED` | 400 | Sin códigos backup | Todos usados | Regenerar códigos (requiere password) |
| `2FA_REQUIRED` | 403 | 2FA requerido | Usuario tiene 2FA habilitado | Completar verificación 2FA |
| `2FA_ALREADY_ENABLED` | 409 | 2FA ya configurado | Intento duplicado setup | Verificar estado actual |
| `ACCOUNT_LOCKED` | 403 | Cuenta bloqueada | 5 intentos fallidos en 15 min | Esperar 15 min o contactar admin |
| `WEAK_PASSWORD` | 400 | Contraseña débil | No cumple política | Usar password más fuerte |
| `PASSWORD_REUSE` | 400 | Contraseña reutilizada | Igual a últimas 5 | Usar password nueva |
| `INSUFFICIENT_PERMISSIONS` | 403 | Sin permisos | Rol insuficiente para acción | Verificar rol, contactar admin |
| `SESSION_REVOKED` | 401 | Sesión revocada | Logout-all, brecha seguridad | Re-login |

### ✅ Validación y Negocio

| Código | HTTP | Descripción | Causa Común | Solución |
|--------|------|-------------|-------------|----------|
| `VALIDATION_ERROR` | 400 | Datos de entrada inválidos | JSON malformed, tipos wrong | Verificar schema request |
| `INVALID_EMAIL` | 400 | Email inválido | Formato incorrecto | Formato: user@domain.tld |
| `INVALID_RUT` | 400 | RUT chileno inválido | DV incorrecto, formato | Verificar algoritmo DV |
| `INVALID_DATE` | 400 | Fecha inválida | Formato, rango, lógica | ISO 8601: YYYY-MM-DD |
| `INVALID_AMOUNT` | 400 | Monto inválido | Negativo, decimales, overflow | CLP entero ≥ 0 |
| `MISSING_REQUIRED_FIELD` | 400 | Campo requerido faltante | Schema incompleto | Incluir todos required |
| `FIELD_TOO_LONG` | 400 | Campo excede longitud | > max length schema | Acortar valor |
| `FIELD_TOO_SHORT` | 400 | Campo muy corto | < min length schema | Alargar valor |
| `INVALID_ENUM_VALUE` | 400 | Valor no permitido en enum | Valor fuera de opciones | Usar valor de lista permitida |
| `DUPLICATE_ENTRY` | 409 | Entrada duplicada | Unique constraint violation | Verificar unicidad antes |
| `CONFLICT_STATE` | 409 | Estado inválido para operación | Ej: cerrar período ya cerrado | Verificar estado actual |
| `RESOURCE_NOT_FOUND` | 404 | Recurso no existe | ID inexistente | Verificar ID, permisos |
| `RATE_LIMIT_EXCEEDED` | 429 | Límite de requests excedido | > threshold en ventana | Esperar Retry-After, backoff |
| `FILE_TOO_LARGE` | 413 | Archivo excede tamaño máximo | > 10MB (config) | Comprimir, dividir archivo |
| `INVALID_FILE_FORMAT` | 400 | Formato archivo no soportado | Extensión/MIME no permitido | Usar: .xlsx, .csv, .json |
| `VALIDATION_FAILED` | 422 | Validación de negocio falló | Reglas complejas no cumplidas | Ver detalles en response |

### 🏢 Específicos de Nómina

| Código | HTTP | Descripción | Causa Común | Solución |
|--------|------|-------------|-------------|----------|
| `EMPLOYEE_NOT_ACTIVE` | 422 | Empleado no activo en período | Inactivo, licenciado, terminado | Verificar status empleado |
| `EMPLOYEE_NOT_IN_PERIOD` | 422 | Empleado no pertenece a período | No asignado, fecha fuera rango | Asignar a período |
| `PERIOD_NOT_OPEN` | 422 | Período no abierto para carga | Estado: draft, closed, paid | Abrir período primero |
| `PERIOD_ALREADY_CLOSED` | 409 | Período ya cerrado | Intento duplicado close | Verificar estado |
| `PERIOD_ALREADY_PAID` | 409 | Período ya pagado | Generar recibos duplicados | Verificar estado |
| `RECEIPT_ALREADY_GENERATED` | 409 | Recibo ya existe | Re-generar sin cambios | Usar regenerate endpoint |
| `RECEIPT_NOT_FOUND` | 404 | Recibo no existe | ID wrong, permisos | Verificar ID, rol |
| `INVALID_CONCEPT_CODE` | 400 | Código concepto inválido | No existe en catálogo | Verificar config/concepts |
| `EXCEEDS_LEGAL_MAX` | 422 | Excede tope legal | Colación > 65.000, horas extra > 90 | Ajustar montos |
| `DEDUCTION_EXCEEDS_GROSS` | 422 | Descuentos superan bruto | > 50% bruto (legal) | Revisar deducciones |
| `TAX_CALCULATION_ERROR` | 500 | Error cálculo impuesto | Parámetros UTM/UF faltantes | Verificar config/tax-brackets |
| `UPLOAD_VALIDATION_FAILED` | 422 | Validación carga falló | Errores en filas | Ver /uploads/{id}/errors |
| `UPLOAD_ALREADY_CONFIRMED` | 409 | Carga ya confirmada | Doble confirmación | Verificar estado |
| `INSUFFICIENT_UPLOAD_ROWS` | 400 | Filas válidas insuficientes | < 1 fila válida | Corregir archivo |
| `CONTRACT_NOT_FOUND` | 404 | Contrato no existe | Empleado sin contrato activo | Crear/asignar contrato |
| `BANK_ACCOUNT_REQUIRED` | 422 | Cuenta bancaria requerida | Para pago, faltan datos | Completar datos bancarios |

### 📁 Archivos y Cargas

| Código | HTTP | Descripción | Causa Común | Solución |
|--------|------|-------------|-------------|----------|
| `FILE_EMPTY` | 400 | Archivo vacío | 0 bytes | Verificar archivo |
| `FILE_CORRUPTED` | 400 | Archivo corrupto | No se puede parsear | Re-generar archivo |
| `SHEET_NOT_FOUND` | 400 | Hoja no encontrada | Nombre hoja incorrecto | Usar hoja "Datos" o primera |
| `HEADER_MISMATCH` | 400 | Headers no coinciden | Columnas orden/nombre wrong | Usar plantilla oficial |
| `ROW_PARSE_ERROR` | 400 | Error parseando fila | Tipo dato incorrecto | Ver fila específica en errors |
| `MAX_ROWS_EXCEEDED` | 400 | Excede máximo filas | > 10,000 (config) | Dividir en múltiples archivos |
| `ENCODING_ERROR` | 400 | Error encoding | No UTF-8 | Guardar como UTF-8 |

### 🔧 Sistema e Infraestructura

| Código | HTTP | Descripción | Causa Común | Solución |
|--------|------|-------------|-------------|----------|
| `DATABASE_CONNECTION_ERROR` | 503 | Error conexión BD | Pool agotado, BD down | Verificar PgBouncer, RDS |
| `DATABASE_QUERY_TIMEOUT` | 504 | Timeout query BD | Query lenta, locks | Optimizar query, índices |
| `REDIS_CONNECTION_ERROR` | 503 | Error conexión Redis | Cluster down, auth fail | Verificar ElastiCache |
| `S3_CONNECTION_ERROR` | 503 | Error conexión S3/MinIO | Credenciales, red | Verificar credenciales, VPC |
| `EMAIL_SEND_FAILED` | 500 | Fallo envío email | SMTP down, quota | Verificar SES/SendGrid |
| `EXTERNAL_SERVICE_ERROR` | 502 | Error servicio externo | API 3ra parte down | Retry con backoff |
| `CONFIGURATION_ERROR` | 500 | Error configuración | Secret faltante, valor inválido | Verificar Vault/Secrets |
| `MIGRATION_PENDING` | 503 | Migraciones BD pendientes | Deploy incompleto | Ejecutar alembic upgrade |
| `FEATURE_DISABLED` | 501 | Funcionalidad deshabilitada | Feature flag off | Habilitar flag |

---

## Detalles de Errores de Validación

### Estructura `details` Array

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Datos de entrada inválidos",
    "details": [
      {
        "field": "email",
        "message": "Formato de email inválido",
        "code": "INVALID_EMAIL",
        "value": "invalid-email"
      },
      {
        "field": "password",
        "message": "Contraseña debe tener al menos 8 caracteres",
        "code": "WEAK_PASSWORD",
        "value": "123"
      },
      {
        "field": "rut",
        "message": "RUT chileno inválido (dígito verificador incorrecto)",
        "code": "INVALID_RUT",
        "value": "12.345.678-5"
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### Códigos de Detalle Comunes

| Código | Campo Típico | Descripción |
|--------|--------------|-------------|
| `REQUIRED` | Cualquiera | Campo requerido faltante |
| `INVALID_EMAIL` | email | Formato email inválido |
| `INVALID_RUT` | rut | RUT chileno inválido |
| `INVALID_DATE` | date fields | Fecha inválida o fuera de rango |
| `INVALID_UUID` | id fields | UUID malformado |
| `INVALID_ENUM` | enum fields | Valor no en lista permitida |
| `TOO_SHORT` | string | Longitud menor a mínimo |
| `TOO_LONG` | string | Longitud mayor a máximo |
| `INVALID_NUMBER` | numeric | No es número válido |
| `NEGATIVE_NOT_ALLOWED` | numeric | Valor negativo no permitido |
| `DECIMALS_NOT_ALLOWED` | numeric | Decimales no permitidos (CLP) |
| `PASSWORD_WEAK` | password | No cumple política |
| `PASSWORD_REUSE` | password | Igual a contraseña anterior |
| `FILE_TOO_LARGE` | file | Excede tamaño máximo |
| `INVALID_FILE_TYPE` | file | MIME type no permitido |

---

## Ejemplos de Respuestas de Error

### 400 - Validation Error
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Datos de entrada inválidos",
    "details": [
      {
        "field": "rut",
        "message": "RUT chileno inválido (dígito verificador incorrecto)",
        "code": "INVALID_RUT",
        "value": "12.345.678-5"
      },
      {
        "field": "base_salary",
        "message": "Sueldo base debe ser mayor al mínimo legal (460.000)",
        "code": "BELOW_LEGAL_MINIMUM",
        "value": 400000
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 401 - Unauthorized
```json
{
  "error": {
    "code": "TOKEN_EXPIRED",
    "message": "Token de acceso expirado",
    "details": [],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 403 - Forbidden
```json
{
  "error": {
    "code": "INSUFFICIENT_PERMISSIONS",
    "message": "Permisos insuficientes para acceder a este recurso",
    "details": [
      {
        "field": "authorization",
        "message": "Se requiere rol 'admin' o 'hr'",
        "code": "ROLE_REQUIRED",
        "value": "employee"
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 404 - Not Found
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Empleado no encontrado",
    "details": [
      {
        "field": "id",
        "message": "No existe empleado con ID proporcionado",
        "code": "EMPLOYEE_NOT_FOUND",
        "value": "550e8400-e29b-41d4-a716-446655440000"
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 409 - Conflict
```json
{
  "error": {
    "code": "DUPLICATE_ENTRY",
    "message": "Ya existe un empleado con este RUT",
    "details": [
      {
        "field": "rut",
        "message": "RUT 12.345.678-9 ya registrado",
        "code": "RUT_ALREADY_EXISTS",
        "value": "12.345.678-9"
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 422 - Unprocessable Entity
```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Validación de reglas de negocio falló",
    "details": [
      {
        "field": "upload",
        "message": "Carga contiene 3 filas con errores críticos",
        "code": "UPLOAD_VALIDATION_FAILED",
        "value": 3
      }
    ],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 429 - Rate Limited
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Límite de requests excedido. Intente nuevamente en 60 segundos.",
    "details": [],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```
**Headers:**
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1705324800
Retry-After: 60
```

### 500 - Internal Server Error
```json
{
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "message": "Error interno del servidor",
    "details": [],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### 503 - Service Unavailable
```json
{
  "error": {
    "code": "DATABASE_CONNECTION_ERROR",
    "message": "Servicio temporalmente no disponible",
    "details": [],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

---

## Manejo de Errores en Cliente

### TypeScript (Axios)
```typescript
interface ApiError {
  error: {
    code: string;
    message: string;
    details: Array<{
      field: string;
      message: string;
      code: string;
      value?: any;
    }>;
    request_id: string;
  };
}

function isApiError(error: unknown): error is AxiosError<ApiError> {
  return axios.isAxiosError(error) && !!error.response?.data?.error;
}

function handleApiError(error: unknown): never {
  if (isApiError(error)) {
    const apiError = error.response!.data.error;
    
    switch (apiError.code) {
      case 'TOKEN_EXPIRED':
      case 'REFRESH_TOKEN_EXPIRED':
        // Trigger refresh o redirect login
        authStore.refreshOrLogout();
        break;
      case 'RATE_LIMIT_EXCEEDED':
        // Show toast con retry-after
        const retryAfter = error.response!.headers['retry-after'];
        toast.error(`Demasiadas peticiones. Reintente en ${retryAfter}s`);
        break;
      case 'VALIDATION_ERROR':
        // Set field errors en form
        formStore.setFieldErrors(apiError.details);
        break;
      case 'INSUFFICIENT_PERMISSIONS':
        router.push('/unauthorized');
        break;
      default:
        toast.error(apiError.message);
    }
    
    // Log para debugging
    console.error(`[${apiError.request_id}] ${apiError.code}: ${apiError.message}`);
  }
  
  throw error;
}
```

### Python (httpx)
```python
class ApiException(Exception):
    def __init__(self, response: httpx.Response):
        self.response = response
        self.status_code = response.status_code
        try:
            data = response.json()
            self.code = data.get('error', {}).get('code')
            self.message = data.get('error', {}).get('message')
            self.details = data.get('error', {}).get('details', [])
            self.request_id = data.get('error', {}).get('request_id')
        except:
            self.code = 'UNKNOWN'
            self.message = response.text
            self.details = []
            self.request_id = None
        super().__init__(self.message)

async def handle_response(response: httpx.Response) -> httpx.Response:
    if response.is_success:
        return response
    
    raise ApiException(response)

# Uso
try:
    response = await client.get('/employees', params={'page': 1})
    response = await handle_response(response)
except ApiException as e:
    if e.code == 'TOKEN_EXPIRED':
        await auth.refresh()
        # retry
    elif e.code == 'RATE_LIMIT_EXCEEDED':
        await asyncio.sleep(int(e.response.headers.get('Retry-After', 60)))
        # retry
    logger.error(f"API Error [{e.request_id}]: {e.code} - {e.message}")
    raise
```

---

## Testing de Errores

### Test Cases Recomendados

```python
# tests/test_error_codes.py
import pytest

ERROR_TESTS = [
    # (endpoint, payload, expected_code, expected_http)
    ("/auth/login", {"email": "invalid", "password": "123"}, "VALIDATION_ERROR", 400),
    ("/auth/login", {"email": "admin@clebc.cl", "password": "wrong"}, "INVALID_CREDENTIALS", 401),
    ("/employees", {"rut": "invalid"}, "VALIDATION_ERROR", 400),
    ("/employees", {"rut": "12.345.678-9", "email": "exists@clebc.cl"}, "DUPLICATE_ENTRY", 409),
    ("/periods/uuid/close", {}, "PERIOD_ALREADY_CLOSED", 409),
    ("/receipts/uuid/pdf", {}, "RESOURCE_NOT_FOUND", 404),
    ("/config/concepts", {}, "INSUFFICIENT_PERMISSIONS", 403),  # sin admin
]

@pytest.mark.parametrize("endpoint,payload,expected_code,expected_http", ERROR_TESTS)
async def test_error_codes(client, endpoint, payload, expected_code, expected_http):
    response = await client.post(endpoint, json=payload)
    assert response.status_code == expected_http
    assert response.json()['error']['code'] == expected_code
    assert 'request_id' in response.json()['error']
```