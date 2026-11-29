# Flujo de Autenticación

Detalle técnico del flujo de autenticación, autorización y gestión de sesiones.

## Diagrama General

```mermaid
flowchart TD
    A[Usuario] --> B{¿Tiene\ncuenta?}
    B -- No --> C[Registro\n/ Invitation]
    B -- Sí --> D[Login\nEmail + Password]
    
    C --> E[Crear usuario\n+ Email verificación]
    E --> D
    
    D --> F{Credenciales\nválidas?}
    F -- No --> G[Error 401\nINVALID_CREDENTIALS]
    F -- Sí --> H{2FA\nhabilitado?}
    
    H -- No --> I[Generar tokens\nAccess + Refresh]
    H -- Sí --> J[Challenge 2FA\nGuardar en Redis]
    
    J --> K[Frontend pide\ncódigo TOTP]
    K --> L{Usuario ingresa\ncódigo}
    L -- Backup code --> M[Verificar backup\ncode + invalidar]
    L -- TOTP --> N[Verificar TOTP\npyotp]
    
    M --> O{¿Válido?}
    N --> O
    O -- No --> P[Error 400\nINVALID_2FA_CODE]
    O -- Sí --> Q[Invalidar challenge\nRedis]
    
    Q --> I
    I --> R[Guardar refresh\nen Redis (hash)]
    R --> S[Set cookies\nHttpOnly + Secure]
    S --> T[Respuesta 200\nTokens + User]
    
    T --> U[Frontend guarda\nAccess en memoria\nRefresh en cookie]
    U --> V[Redirigir a\nDashboard]
```

## Especificación Técnica

### 1. Login (POST `/auth/login`)

**Request**:
```json
{
  "email": "string (email)",
  "password": "string (min 8, max 128)"
}
```

**Validaciones**:
- Rate limit: 5 req/15min por IP
- Email normalizado (lowercase, trim)
- Password: bcrypt verify (cost 12)
- Account lockout: 5 intentos fallidos → 15 min bloqueo

**Respuesta exitosa (sin 2FA)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": false,
  "user": { "id": "uuid", "email": "...", "full_name": "...", "role": "employee", "two_fa_enabled": false }
}
```

**Respuesta 2FA requerido**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "requires_2fa": true,
  "user": { ... "two_fa_enabled": true }
}
```

**Access Token (JWT Payload)**:
```json
{
  "sub": "user_uuid",
  "email": "user@clebc.cl",
  "role": "employee",
  "permissions": ["receipts:read", "profile:read"],
  "session_id": "uuid",
  "iat": 1705324800,
  "exp": 1705326600,
  "type": "access"
}
```

**Refresh Token (JWT Payload)**:
```json
{
  "sub": "user_uuid",
  "session_id": "uuid",
  "iat": 1705324800,
  "exp": 1705929600,
  "type": "refresh"
}
```

### 2. Challenge 2FA (Interno)

Al detectar `two_fa_enabled=true`:

```python
# Generar challenge único
challenge_id = uuid4()
challenge_data = {
    "user_id": user.id,
    "created_at": datetime.utcnow(),
    "attempts": 0,
    "max_attempts": 3
}

# Guardar en Redis con TTL 5 min
await redis.setex(
    f"2fa:challenge:{challenge_id}",
    300,  # 5 minutos
    json.dumps(challenge_data)
)

# Responder con challenge_id (no secreto)
return {"requires_2fa": True, "challenge_id": challenge_id}
```

### 3. Verificar 2FA (POST `/auth/2fa/verify`)

**Request**:
```json
{
  "code": "123456",           # 6 dígitos TOTP o backup code
  "challenge_id": "uuid"     # Del login response
}
```

**Validaciones**:
- Challenge existe y no expirado
- Máximo 3 intentos por challenge
- Código TOTP: ventana ±1 periodo (30s c/u)
- Backup code: buscar en BD, marcar usado, invalidar

**Verificación TOTP**:
```python
import pyotp

totp = pyotp.TOTP(user.two_fa_secret, digits=6, interval=30)
valid = totp.verify(code, valid_window=1)  # ±30s
```

**Verificación Backup Code**:
```python
# Buscar código sin usar
backup = await db.query(BackupCode).filter(
    BackupCode.user_id == user.id,
    BackupCode.code == code.upper().replace("-", ""),
    BackupCode.used_at.is_(None)
).first()

if backup:
    backup.used_at = datetime.utcnow()
    backup.used_ip = request.client.host
    await db.commit()
    valid = True
```

### 4. Generación de Tokens

```python
def create_tokens(user: User, session_id: str) -> TokenPair:
    now = datetime.utcnow()
    access_exp = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_exp = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    # Access Token
    access_payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "permissions": get_permissions(user.role),
        "session_id": session_id,
        "iat": int(now.timestamp()),
        "exp": int(access_exp.timestamp()),
        "type": "access"
    }
    
    # Refresh Token
    refresh_payload = {
        "sub": str(user.id),
        "session_id": session_id,
        "iat": int(now.timestamp()),
        "exp": int(refresh_exp.timestamp()),
        "type": "refresh"
    }
    
    access_token = jwt.encode(access_payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    refresh_token = jwt.encode(refresh_payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    
    # Guardar refresh token hash en Redis
    refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    await redis.setex(
        f"refresh:{refresh_hash}",
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        json.dumps({"user_id": str(user.id), "session_id": session_id})
    )
    
    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
```

### 5. Refresh Token (POST `/auth/refresh`)

**Flow**:
```mermaid
sequenceDiagram
    Client->>API: POST /auth/refresh {refresh_token}
    API->>API: Decodificar JWT (sin verificar exp)
    API->>API: Verificar type=refresh
    API->>Redis: Buscar hash(refresh_token)
    Redis-->>API: Datos sesión
    API->>API: Verificar user activo + session válida
    API->>API: Generar nuevo access_token (misma session_id)
    API->>Redis: Actualizar TTL refresh
    API-->>Client: Nuevo access_token
```

**Validaciones**:
- Refresh token no expirado (JWT exp)
- Refresh token existe en Redis (no revocado)
- Usuario sigue activo
- Sesión no revocada (logout-all)

### 6. Logout

**Simple (POST `/auth/logout`)**:
- Invalidar refresh token en Redis (DELETE)
- Opcional: Blacklist access token (Redis con TTL = tiempo restante)

**Todos los dispositivos (POST `/auth/logout-all`)**:
- Buscar todos los refresh tokens del usuario en Redis (`SCAN refresh:*:{user_id}`)
- Eliminar todos
- Invalidar todas las sesiones activas

### 7. Cookies Security

```python
# Set-Cookie headers
response.set_cookie(
    key="refresh_token",
    value=refresh_token,
    httponly=True,
    secure=True,           # Solo HTTPS
    samesite="lax",        # CSRF protection
    max_age=7*86400,       # 7 días
    path="/api/v1/auth",   # Solo endpoint auth
    domain=".clebc.cl"     # Subdominios
)

# Access token NO en cookie (en memoria frontend)
# Header: Authorization: Bearer <access_token>
```

### 8. Middleware de Autenticación

```python
async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False))
) -> User:
    if not credentials:
        raise HTTPException(401, "NOT_AUTHENTICATED")
    
    token = credentials.credentials
    
    try:
        payload = jwt.decode(
            token, 
            settings.JWT_SECRET, 
            algorithms=[settings.JWT_ALGORITHM],
            audience="clebc-api"
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "INVALID_TOKEN")
    
    # Verificar tipo
    if payload.get("type") != "access":
        raise HTTPException(401, "INVALID_TOKEN_TYPE")
    
    # Obtener usuario
    user_id = payload.get("sub")
    user = await get_user_by_id(user_id)
    
    if not user or not user.is_active:
        raise HTTPException(401, "USER_INACTIVE")
    
    # Verificar sesión no revocada
    session_id = payload.get("session_id")
    if await is_session_revoked(session_id):
        raise HTTPException(401, "SESSION_REVOKED")
    
    request.state.user = user
    request.state.token_payload = payload
    return user
```

### 9. Permisos (RBAC + ABAC)

```python
# roles_permissions.py
ROLE_PERMISSIONS = {
    "admin": ["*"],
    "hr": [
        "employees:read", "employees:write", "employees:import",
        "periods:read", "periods:write",
        "uploads:read", "uploads:write",
        "receipts:read", "receipts:generate",
        "reports:read", "reports:write",
        "config:read", "config:write"
    ],
    "supervisor": [
        "employees:read:team",
        "receipts:read:team",
        "reports:read:team"
    ],
    "employee": [
        "profile:read", "profile:write",
        "receipts:read:own",
        "2fa:read", "2fa:write"
    ]
}

def get_permissions(role: str) -> List[str]:
    return ROLE_PERMISSIONS.get(role, [])

def has_permission(user: User, permission: str) -> bool:
    perms = get_permissions(user.role)
    if "*" in perms:
        return True
    # Verificar permisos con scope (own, team, all)
    return permission in perms or f"{permission}:all" in perms
```

### 10. Rate Limiting por Usuario

```python
# Redis key: ratelimit:{endpoint}:{user_id}:{window}
async def check_rate_limit(user_id: str, endpoint: str, limit: int, window: int) -> bool:
    key = f"ratelimit:{endpoint}:{user_id}:{int(time.time() // window)}"
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, window)
    return current <= limit

# Aplicar en endpoints sensibles
@router.post("/auth/2fa/verify")
async def verify_2fa(
    request: Request,
    user: User = Depends(get_current_user)
):
    if not await check_rate_limit(str(user.id), "2fa_verify", 10, 300):
        raise HTTPException(429, "RATE_LIMIT_EXCEEDED", headers={"Retry-After": "300"})
    ...
```

---

## Diagramas de Secuencia Completos

### Login Exitoso (con 2FA)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend
    participant API
    participant Redis
    participant DB
    
    User->>Frontend: Ingresa email + password
    Frontend->>API: POST /auth/login
    API->>DB: SELECT * FROM users WHERE email=?
    DB-->>API: User record
    API->>API: bcrypt.verify(password, hash)
    API->>Redis: SETEX 2fa:challenge:{uuid} 300 {...}
    API-->>Frontend: 200 {requires_2fa: true, challenge_id}
    Frontend->>User: Muestra input código 2FA
    User->>Frontend: Ingresa código (TOTP/backup)
    Frontend->>API: POST /auth/2fa/verify {code, challenge_id}
    API->>Redis: GET 2fa:challenge:{challenge_id}
    Redis-->>API: Challenge data
    alt Código TOTP
        API->>API: pyotp.TOTP.verify(code, window=1)
    else Código Backup
        API->>DB: SELECT * FROM backup_codes WHERE user_id=? AND code=? AND used_at IS NULL
        API->>DB: UPDATE backup_codes SET used_at=NOW() WHERE id=?
    end
    API->>Redis: DEL 2fa:challenge:{challenge_id}
    API->>API: create_tokens(user, session_id)
    API->>Redis: SETEX refresh:{hash} 604800 {user_id, session_id}
    API-->>Frontend: 200 {access_token, refresh_token, user}
    Frontend->>Frontend: Guardar access en memoria, refresh en cookie
    Frontend->>User: Redirect /dashboard
```

### Refresh Token Flow

```mermaid
sequenceDiagram
    autonumber
    participant Frontend
    participant API
    participant Redis
    
    Frontend->>API: Request con Access Token expirado
    API-->>Frontend: 401 TOKEN_EXPIRED
    Frontend->>API: POST /auth/refresh {refresh_token} (desde cookie)
    API->>API: jwt.decode(refresh_token, verify_exp=False)
    API->>API: Verificar type=refresh
    API->>Redis: GET refresh:{sha256(refresh_token)}
    Redis-->>API: Session data
    API->>API: Verificar user activo + session válida
    API->>API: create_tokens(user, same_session_id)
    API->>Redis: EXPIRE refresh:{hash} 604800 (renew TTL)
    API-->>Frontend: 200 {access_token, expires_in}
    Frontend->>Frontend: Actualizar access token en memoria
    Frontend->>API: Reintentar request original
```

---

## Consideraciones de Seguridad

| Amenaza | Mitigación |
|---------|------------|
| **Credential Stuffing** | Rate limit login, account lockout, CAPTCHA tras 3 fallos |
| **Token Theft (XSS)** | Access token en memoria (no localStorage), HttpOnly cookies para refresh |
| **Token Theft (MITM)** | TLS 1.3 obligatorio, Secure cookies, HSTS |
| **Replay Attacks** | JWT con `iat` + `exp`, nonces en requests críticos |
| **Session Hijacking** | Rotación refresh tokens, binding a IP/UA (opcional), logout-all |
| **2FA Bypass** | Challenge temporal, max 3 intentos, backup codes de un solo uso |
| **Password Spray** | Rate limit por IP + por usuario, detección de patrones |
| **Privilege Escalation** | RBAC estricto, validación de permisos en cada endpoint |

---

## Testing Checklist

- [ ] Login con credenciales válidas → tokens + user
- [ ] Login con credenciales inválidas → 401
- [ ] Login cuenta bloqueada → 403 + mensaje
- [ ] Login con 2FA habilitado → requires_2fa=true
- [ ] Verificar TOTP válido → tokens
- [ ] Verificar TOTP inválido → 400 (incrementa intentos)
- [ ] Verificar backup code válido → tokens + code marcado usado
- [ ] Verificar backup code ya usado → 400
- [ ] Refresh token válido → nuevo access token
- [ ] Refresh token expirado → 401 REFRESH_TOKEN_EXPIRED
- [ ] Refresh token revocado (logout) → 401 REFRESH_TOKEN_REVOKED
- [ ] Logout simple → refresh token invalidado
- [ ] Logout all → todos refresh tokens invalidados
- [ ] Access token expirado + refresh → request reintentado automáticamente
- [ ] Permisos: admin accede todo, employee solo own, supervisor team
- [ ] Rate limit login → 429 tras 5 intentos
- [ ] Rate limit 2FA → 429 tras 10 intentos