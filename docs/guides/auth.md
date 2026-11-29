# Guía de Autenticación

Documentación completa del sistema de autenticación y autorización.

## Resumen

El sistema CLEBC implementa autenticación **JWT con refresh tokens** y **2FA obligatorio (TOTP)**.

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Login     │────▶│   Access    │────▶│   Refresh   │
│  (email/    │     │   Token     │     │   Token     │
│  password)  │     │  (15-30 min)│     │  (7 días)   │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  2FA Check  │     │  API Access │     │  Renew Access│
│  (TOTP/     │     │  (Bearer    │     │  Token      │
│  Backup)    │     │  Token)     │     │             │
└─────────────┘     └─────────────┘     └─────────────┘
```

## Flujo de Login

### 1. Solicitud de credenciales

```bash
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "usuario@clebc.cl",
  "password": "Password123!"
}
```

### 2. Respuesta exitosa (sin 2FA configurado)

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

### 3. Respuesta si 2FA requerido

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": true,
  "user": { ... }
}
```

## Autenticación de Dos Factores (2FA)

### Configuración inicial (TOTP)

```bash
# 1. Obtener QR code y secret
GET /api/v1/auth/2fa/setup
Authorization: Bearer <access_token>

# Respuesta
{
  "qr_code_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "secret": "JBSWY3DPEHPK3PXP",
  "backup_codes": [
    "A1B2-C3D4",
    "E5F6-G7H8",
    ...
  ]
}
```

### Verificar código TOTP

```bash
POST /api/v1/auth/2fa/verify
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "code": "123456"
}
```

### Deshabilitar 2FA

```bash
POST /api/v1/auth/2fa/disable
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "code": "123456",           # Código TOTP actual
  "password": "Password123!"  # Confirmación de contraseña
}
```

## Códigos de Respaldo (Backup Codes)

- **10 códigos** generados al activar 2FA
- **Un solo uso** cada uno
- **Descargables** como archivo `.txt`
- **Regenerables** desde configuración

```bash
# Obtener códigos actuales
GET /api/v1/auth/2fa/backup-codes
Authorization: Bearer <access_token>

# Regenerar códigos (invalida los anteriores)
POST /api/v1/auth/2fa/backup-codes/regenerate
Authorization: Bearer <access_token>
Content-Type: application/json
{
  "password": "Password123!"
}
```

## Refresh Token

### Renovar access token

```bash
POST /api/v1/auth/refresh
Content-Type: application/json
Cookie: refresh_token=<refresh_token>  # O en body

# Body alternativo
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

### Respuesta

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

## Logout

```bash
# Logout simple (invalida refresh token)
POST /api/v1/auth/logout
Authorization: Bearer <access_token>

# Logout de todos los dispositivos
POST /api/v1/auth/logout-all
Authorization: Bearer <access_token>
```

## Recuperación de Contraseña

### Solicitar reset

```bash
POST /api/v1/auth/password/reset-request
Content-Type: application/json

{
  "email": "usuario@clebc.cl"
}
```

### Confirmar reset

```bash
POST /api/v1/auth/password/reset-confirm
Content-Type: application/json

{
  "token": "reset_token_from_email",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

## Cambio de Contraseña (autenticado)

```bash
POST /api/v1/auth/password/change
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "current_password": "Password123!",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

## Roles y Permisos

| Rol | Descripción | Permisos |
|-----|-------------|----------|
| `admin` | Administrador total | Todo + gestión usuarios |
| `supervisor` | Supervisor de área | Ver/gestionar su equipo |
| `employee` | Empleado estándar | Ver sus recibos, perfil |
| `hr` | Recursos Humanos | Gestión empleados, contratos |

### Verificar permisos en frontend

```typescript
// Hook personalizado
const { hasRole, hasPermission } = useAuth();

// En componente
{hasRole('admin') && <AdminPanel />}
{hasPermission('receipts:read') && <ReceiptsList />}

// Higher-order component
const ProtectedComponent = withAuth(Component, {
  roles: ['admin', 'supervisor'],
  permissions: ['receipts:write']
});
```

## Headers de Seguridad

Todas las respuestas incluyen:

```http
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), microphone=()
```

## Rate Limiting

| Endpoint | Límite | Ventana |
|----------|--------|---------|
| `/login` | 5 req | 15 min |
| `/2fa/verify` | 10 req | 5 min |
| `/refresh` | 30 req | 1 min |
| `/password/reset` | 3 req | 1 hora |
| API general | 100 req | 1 min |

Headers de respuesta:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1699999999
Retry-After: 60  (si excedido)
```

## Manejo de Errores Comunes

| Código | Error | Solución |
|--------|-------|----------|
| `401` | `INVALID_CREDENTIALS` | Verificar email/password |
| `401` | `TOKEN_EXPIRED` | Usar refresh token |
| `401` | `INVALID_TOKEN` | Re-login |
| `403` | `2FA_REQUIRED` | Completar verificación 2FA |
| `403` | `INVALID_2FA_CODE` | Verificar código TOTP/backup |
| `429` | `RATE_LIMIT_EXCEEDED` | Esperar `Retry-After` segundos |
| `400` | `WEAK_PASSWORD` | Usar password más fuerte |

## Configuración de Tokens (`.env`)

```env
# Access token: 15-30 min recomendado
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Refresh token: 7-30 días
REFRESH_TOKEN_EXPIRE_DAYS=7

# Algoritmo JWT
JWT_ALGORITHM=HS256

# Secrets (mínimo 32 chars, generar con openssl rand -hex 32)
SECRET_KEY=tu_secret_key_muy_larga_y_segura
JWT_SECRET=tu_jwt_secret_diferente_tambien_larga

# 2FA
TOTP_ISSUER=CLEBC Recibos
TOTP_DIGITS=6
TOTP_PERIOD=30
BACKUP_CODES_COUNT=10
BACKUP_CODE_LENGTH=8
```

## Testing de Autenticación

```bash
# Test login completo
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@clebc.cl","password":"Admin123!"}'

# Test con token
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer <access_token>"

# Test refresh
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'

# Test 2FA setup
curl -X GET http://localhost:8000/api/v1/auth/2fa/setup \
  -H "Authorization: Bearer <access_token>"
```

## Mejores Prácticas

1. **Guarda los backup codes** en gestor de contraseñas
2. **No compartas tokens** en logs ni frontend
3. **Usa HTTPS** en producción (requerido para cookies secure)
4. **Rota secrets** periódicamente (cada 90 días)
5. **Monitorea intentos fallidos** de login
6. **Implementa lockout** tras 5 intentos fallidos
7. **Audita accesos** administrativos