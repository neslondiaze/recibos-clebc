# Autenticación API

Guía completa de autenticación y autorización para la API CLEBC.

## Resumen

| Método | Descripción |
|--------|-------------|
| **JWT Access Token** | Token de corta duración (15-30 min) para autorización |
| **JWT Refresh Token** | Token de larga duración (7 días) para renovar access token |
| **2FA TOTP** | Obligatorio para todos los usuarios (Google Authenticator, Authy, etc.) |
| **Backup Codes** | 10 códigos de un solo uso para recuperación 2FA |

---

## Flujo de Autenticación

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Redis
    
    Client->>API: POST /auth/login {email, password}
    API->>Client: 200 {access_token, refresh_token, requires_2fa}
    
    alt 2FA habilitado
        Client->>API: POST /auth/2fa/verify {code, challenge_id}
        API->>Client: 200 {access_token, refresh_token}
    end
    
    Client->>API: GET /api/v1/... Authorization: Bearer <access_token>
    API->>Client: 200 Data
    
    Note over Client,API: Access token expira (15-30 min)
    
    Client->>API: POST /auth/refresh {refresh_token}
    API->>Redis: Verificar refresh token no revocado
    API->>Client: 200 {access_token}
```

---

## Endpoints de Autenticación

### 1. Login
**POST** `/api/v1/auth/login`

Inicia sesión y obtiene tokens de acceso.

#### Request
```json
{
  "email": "usuario@clebc.cl",
  "password": "Password123!"
}
```

#### Response Exitosa (sin 2FA)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": false,
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "usuario@clebc.cl",
    "full_name": "Juan Pérez",
    "role": "employee",
    "two_fa_enabled": false
  }
}
```

#### Response 2FA Requerido
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": true,
  "challenge_id": "550e8400-e29b-41d4-a716-446655440001",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "usuario@clebc.cl",
    "full_name": "Juan Pérez",
    "role": "employee",
    "two_fa_enabled": true
  }
}
```

#### Errores
| Código | Error | Descripción |
|--------|-------|-------------|
| `400` | `VALIDATION_ERROR` | Email/password faltantes o inválidos |
| `401` | `INVALID_CREDENTIALS` | Email o contraseña incorrectos |
| `403` | `ACCOUNT_LOCKED` | Cuenta bloqueada por intentos fallidos (5 en 15 min) |
| `429` | `RATE_LIMIT_EXCEEDED` | Límite de 5 req/15min por IP |

---

### 2. Verificar 2FA
**POST** `/api/v1/auth/2fa/verify`

Verifica código TOTP o backup code tras login con 2FA habilitado.

#### Request
```json
{
  "code": "123456",
  "challenge_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

- `code`: 6 dígitos TOTP o backup code (formato `XXXX-XXXX`)
- `challenge_id`: Del response de `/auth/login`

#### Response Exitosa
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": { ... }
}
```

#### Errores
| Código | Error | Descripción |
|--------|-------|-------------|
| `400` | `INVALID_2FA_CODE` | Código TOTP/backup inválido |
| `400` | `CHALLENGE_EXPIRED` | Challenge expirado (5 min) |
| `400` | `CHALLENGE_MAX_ATTEMPTS` | Máximo 3 intentos por challenge |
| `400` | `BACKUP_CODE_USED` | Código backup ya utilizado |
| `400` | `BACKUP_CODES_EXHAUSTED` | Sin códigos backup disponibles |

---

### 3. Configurar 2FA
**GET** `/api/v1/auth/2fa/setup`

Genera QR code y secret para configurar app autenticadora.

#### Requiere
`Authorization: Bearer <access_token>`

#### Response
```json
{
  "qr_code_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "secret": "JBSWY3DPEHPK3PXP",
  "backup_codes": [
    "A1B2-C3D4",
    "E5F6-G7H8",
    "I9J0-K1L2",
    "M3N4-O5P6",
    "Q7R8-S9T0",
    "U1V2-W3X4",
    "Y5Z6-A7B8",
    "C9D0-E1F2",
    "G3H4-I5J6",
    "K7L8-M9N0"
  ],
  "issuer": "CLEBC Recibos",
  "algorithm": "SHA1",
  "digits": 6,
  "period": 30
}
```

#### Pasos Frontend
1. Mostrar QR code (base64 → `<img src="data:image/png;base64,${qr_code_base64}">`)
2. Mostrar secret para entrada manual
3. Mostrar backup codes con botón descargar `.txt`
4. Pedir código TOTP para verificar
5. Llamar `POST /auth/2fa/verify` con código

---

### 4. Deshabilitar 2FA
**POST** `/api/v1/auth/2fa/disable`

Deshabilita 2FA tras verificación.

#### Request
```json
{
  "code": "123456",
  "password": "Password123!"
}
```

- `code`: Código TOTP actual (no backup code)
- `password`: Confirmación contraseña actual

#### Response
```json
{
  "message": "2FA deshabilitado correctamente",
  "two_fa_enabled": false
}
```

---

### 5. Códigos de Respaldo

#### Ver Códigos
**GET** `/api/v1/auth/2fa/backup-codes`

```json
{
  "codes": [
    "A1B2-C3D4",
    "E5F6-G7H8",
    "I9J0-K1L2"
  ],
  "total": 10,
  "used": 7,
  "remaining": 3
}
```

#### Regenerar Códigos
**POST** `/api/v1/auth/2fa/backup-codes/regenerate`

Invalida códigos actuales y genera 10 nuevos.

```json
{
  "password": "Password123!"
}
```

Response:
```json
{
  "codes": [
    "NEWO-NE1W",
    "COD2-ESNE",
    ...
  ],
  "message": "Códigos regenerados. Los anteriores han sido invalidados."
}
```

---

### 6. Refresh Token
**POST** `/api/v1/auth/refresh`

Renueva access token usando refresh token.

#### Request (Body)
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Request (Cookie - Alternativo)
El refresh token también se envía como cookie HttpOnly:
```
Cookie: refresh_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

#### Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

#### Errores
| Código | Error | Descripción |
|--------|-------|-------------|
| `401` | `REFRESH_TOKEN_EXPIRED` | Refresh token expirado (7 días) → Re-login |
| `401` | `REFRESH_TOKEN_REVOKED` | Token revocado (logout) → Re-login |
| `401` | `INVALID_REFRESH_TOKEN` | Token malformado o firma inválida |

---

### 7. Logout

#### Logout Simple
**POST** `/api/v1/auth/logout`

Invalida refresh token actual.

```json
{
  "message": "Sesión cerrada correctamente"
}
```

#### Logout Todos Dispositivos
**POST** `/api/v1/auth/logout-all`

Invalida todos los refresh tokens del usuario.

```json
{
  "message": "Todas las sesiones cerradas",
  "revoked_sessions": 3
}
```

---

### 8. Usuario Actual
**GET** `/api/v1/auth/me`

Obtiene info del usuario autenticado.

#### Response
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "usuario@clebc.cl",
  "full_name": "Juan Pérez",
  "role": "employee",
  "is_active": true,
  "two_fa_enabled": true,
  "last_login_at": "2025-01-15T10:30:00Z",
  "created_at": "2024-01-15T10:30:00Z"
}
```

---

### 9. Cambio de Contraseña
**POST** `/api/v1/auth/password/change`

Cambia contraseña estando autenticado.

#### Request
```json
{
  "current_password": "Password123!",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

#### Reglas de Contraseña
- Mínimo 8 caracteres
- Al menos 1 mayúscula
- Al menos 1 minúscula
- Al menos 1 número
- Al menos 1 símbolo (!@#$%^&*)
- No igual a últimas 5 contraseñas
- No contener email, nombre, RUT

---

### 10. Recuperación Contraseña

#### Solicitar Reset
**POST** `/api/v1/auth/password/reset-request`

```json
{
  "email": "usuario@clebc.cl"
}
```

Siempre retorna 200 (anti-enumeración). Email enviado si existe.

#### Confirmar Reset
**POST** `/api/v1/auth/password/reset-confirm`

```json
{
  "token": "reset_token_from_email",
  "new_password": "NuevoPassword123!",
  "confirm_password": "NuevoPassword123!"
}
```

Token expira en 1 hora. Un solo uso.

---

## Uso del Access Token

### Header Authorization
```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Payload JWT (Access Token)
```json
{
  "sub": "550e8400-e29b-41d4-a716-446655440000",
  "email": "usuario@clebc.cl",
  "role": "employee",
  "permissions": ["receipts:read", "profile:read"],
  "session_id": "550e8400-e29b-41d4-a716-446655440001",
  "iat": 1705324800,
  "exp": 1705326600,
  "type": "access"
}
```

### Payload JWT (Refresh Token)
```json
{
  "sub": "550e8400-e29b-41d4-a716-446655440000",
  "session_id": "550e8400-e29b-41d4-a716-446655440001",
  "iat": 1705324800,
  "exp": 1705929600,
  "type": "refresh"
}
```

---

## Manejo de Tokens en Cliente

### JavaScript/TypeScript (Axios Interceptor)
```typescript
// api-client.ts
import axios from 'axios';

const api = axios.create({
  baseURL: 'https://api.recibos.clebc.cl/api/v1',
  withCredentials: true, // Para cookies HttpOnly
});

let isRefreshing = false;
let failedQueue: Array<{resolve: Function, reject: Function}> = [];

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then(() => api(originalRequest));
      }
      
      originalRequest._retry = true;
      isRefreshing = true;
      
      try {
        await api.post('/auth/refresh'); // Usa cookie HttpOnly
        processQueue(null);
        return api(originalRequest);
      } catch (err) {
        processQueue(err);
        // Redirect to login
        window.location.href = '/login';
        return Promise.reject(err);
      } finally {
        isRefreshing = false;
      }
    }
    
    return Promise.reject(error);
  }
);

function processQueue(error: any) {
  failedQueue.forEach(({ resolve, reject }) => {
    error ? reject(error) : resolve();
  });
  failedQueue = [];
}

export default api;
```

### Python (httpx)
```python
# auth_client.py
import httpx
from typing import Optional

class AuthenticatedClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.client = httpx.AsyncClient(base_url=base_url)
    
    async def login(self, email: str, password: str) -> dict:
        response = await self.client.post('/auth/login', json={
            'email': email,
            'password': password
        })
        response.raise_for_status()
        data = response.json()
        self.access_token = data['access_token']
        self.refresh_token = data['refresh_token']
        return data
    
    def _headers(self) -> dict:
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> httpx.Response:
        response = await self.client.request(
            method, endpoint, headers=self._headers(), **kwargs
        )
        
        if response.status_code == 401 and self.refresh_token:
            await self._refresh()
            response = await self.client.request(
                method, endpoint, headers=self._headers(), **kwargs
            )
        
        response.raise_for_status()
        return response
    
    async def _refresh(self):
        response = await self.client.post(
            '/auth/refresh',
            json={'refresh_token': self.refresh_token}
        )
        response.raise_for_status()
        self.access_token = response.json()['access_token']
    
    async def get_employees(self, **params) -> dict:
        return (await self._request('GET', '/employees', params=params)).json()
```

---

## Cookies de Seguridad

### Configuración Cookies (Backend)
```python
# En FastAPI response
response.set_cookie(
    key="refresh_token",
    value=refresh_token,
    httponly=True,           # No accesible via JS
    secure=True,             # Solo HTTPS
    samesite="lax",          # CSRF protection
    max_age=7*24*3600,       # 7 días
    path="/api/v1/auth",     # Solo endpoint auth
    domain=".clebc.cl"       # Subdominios
)

# Access token NO en cookie (en memoria cliente)
```

### Headers de Seguridad Relacionados
```http
Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth; Max-Age=604800
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: default-src 'self'
```

---

## Testing Autenticación

### cURL Examples
```bash
# Login
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@clebc.cl","password":"Admin123!"}'

# Login con 2FA (guardar challenge_id)
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@clebc.cl","password":"Password123!"}'

# Verificar 2FA
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/2fa/verify \
  -H "Content-Type: application/json" \
  -d '{"code":"123456","challenge_id":"uuid-from-login"}'

# Setup 2FA (requiere token)
curl -X GET https://api.recibos.clebc.cl/api/v1/auth/2fa/setup \
  -H "Authorization: Bearer <access_token>"

# Refresh token
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'

# Usuario actual
curl -X GET https://api.recibos.clebc.cl/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"

# Logout
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/logout \
  -H "Authorization: Bearer <access_token>"
```

### Test Automatizado (pytest)
```python
# tests/test_auth.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_login_flow(client: AsyncClient):
    # Login exitoso
    response = await client.post('/auth/login', json={
        'email': 'admin@clebc.cl',
        'password': 'Admin123!'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert 'refresh_token' in data
    assert data['requires_2fa'] == False
    
    # Access token funciona
    headers = {'Authorization': f"Bearer {data['access_token']}"}
    me = await client.get('/auth/me', headers=headers)
    assert me.status_code == 200
    
    # Refresh token
    refresh = await client.post('/auth/refresh', json={
        'refresh_token': data['refresh_token']
    })
    assert refresh.status_code == 200
    assert 'access_token' in refresh.json()

@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    response = await client.post('/auth/login', json={
        'email': 'admin@clebc.cl',
        'password': 'wrong'
    })
    assert response.status_code == 401
    assert response.json()['error']['code'] == 'INVALID_CREDENTIALS'

@pytest.mark.asyncio
async def test_rate_limit_login(client: AsyncClient):
    for _ in range(6):
        await client.post('/auth/login', json={
            'email': 'admin@clebc.cl',
            'password': 'wrong'
        })
    
    response = await client.post('/auth/login', json={
        'email': 'admin@clebc.cl',
        'password': 'wrong'
    })
    assert response.status_code == 429
    assert response.json()['error']['code'] == 'RATE_LIMIT_EXCEEDED'
```