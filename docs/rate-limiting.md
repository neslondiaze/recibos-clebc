# Rate Limiting - Documentación

## Resumen

La API implementa rate limiting para proteger los endpoints de autenticación contra ataques de fuerza bruta, credential stuffing y abuso.

## Límites Configurados

| Endpoint | Método | Límite | Ventana |
|----------|--------|--------|---------|
| `/api/v1/auth/register` | POST | 10 req | 1 minuto |
| `/api/v1/auth/login` | POST | 5 req | 1 minuto |
| `/api/v1/auth/2fa/verify` | POST | 10 req | 1 minuto |
| `/api/v1/auth/2fa/setup` | POST | 3 req | 1 minuto |
| `/api/v1/auth/2fa/confirm` | POST | 5 req | 1 minuto |
| `/api/v1/auth/2fa/disable` | POST | 5 req | 1 minuto |
| `/api/v1/auth/refresh` | POST | 20 req | 1 minuto |
| **Global (otros endpoints)** | * | 100 req | 1 minuto |

## Implementación Técnica

### Librería
- **slowapi** v0.1.9 - Rate limiting para FastAPI basado en límites de Flask-Limiter

### Almacenamiento
- **Desarrollo**: Memoria en proceso (in-memory)
- **Producción**: Redis (configurar `RATELIMIT_STORAGE_URL` en variables de entorno)

### Identificación de Clientes
Por defecto se usa la IP del cliente. En entornos detrás de proxy/load balancer, se respetan los headers:
- `X-Forwarded-For` (primer IP en la lista)
- `X-Real-IP`

### Configuración en Código

```python
# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

def get_rate_limit_key(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip
    return get_remote_address(request)

limiter = Limiter(
    key_func=get_rate_limit_key,
    default_limits=["100/minute"]
)
```

### Aplicación en Endpoints

```python
from app.core.rate_limit import limiter

@router.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, ...):
    ...
```

## Respuesta al Exceder Límite

Cuando se excede el rate limit, la API responde con:

- **Status Code**: `429 Too Many Requests`
- **Headers**:
  - `X-RateLimit-Limit`: Límite configurado
  - `X-RateLimit-Remaining`: Requests restantes (0)
  - `Retry-After`: Segundos hasta que se reinicie la ventana
- **Body**:
```json
{
  "detail": "Rate limit exceeded. Limit: 5/minute"
}
```

## Configuración para Producción

### Variables de Entorno

```bash
# .env.production
RATELIMIT_STORAGE_URL=redis://redis:6379/0
RATELIMIT_STRATEGY=fixed-window
```

### Docker Compose (Producción)

```yaml
services:
  backend:
    environment:
      - RATELIMIT_STORAGE_URL=redis://redis:6379/0
    depends_on:
      - redis
  
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
```

### Ajuste de Límites

Los límites pueden ajustarse mediante variables de entorno o modificando los decoradores:

```python
# En settings o config
AUTH_LOGIN_RATE_LIMIT = "5/minute"
AUTH_REGISTER_RATE_LIMIT = "10/minute"

# En endpoints
@limiter.limit(settings.AUTH_LOGIN_RATE_LIMIT)
async def login(...):
```

## Monitoreo

### Logs de Rate Limiting

Los eventos de rate limiting se loggean automáticamente. Para filtrar:

```bash
# Ver intentos bloqueados
docker compose logs -f backend | grep -i "rate limit"

# Ver headers de respuesta
curl -v http://localhost:8000/api/v1/auth/login 2>&1 | grep -i "x-ratelimit"
```

### Métricas Recomendadas

- Requests bloqueados por minuto (alertar si > 100/min)
- IPs con más bloqueos (posible ataque distribuido)
- Endpoints más limitados

## Testing

### Probar Rate Limit Localmente

```bash
# Probar login (5 req/min)
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/v1/auth/login \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=test&password=test" \
    -w "\nHTTP %{http_code}\n"
done

# Debería fallar el 6to request con 429
```

### Verificar Headers

```bash
curl -I http://localhost:8000/api/v1/auth/login
# Buscar: X-RateLimit-Limit, X-RateLimit-Remaining, Retry-After
```

## Consideraciones de Seguridad

1. **No depender solo de rate limiting**: Implementar también:
   - Bloqueo de cuentas tras N intentos fallidos
   - CAPTCHA en login tras intentos sospechosos
   - Notificaciones de login desde nuevos dispositivos/IPs

2. **IPv6**: El rate limiting por IP puede ser menos efectivo con IPv6 rotativo. Considerar rate limiting por usuario autenticado cuando sea posible.

3. **Proxies/Load Balancers**: Asegurar que `X-Forwarded-For` y `X-Real-IP` sean configurados correctamente por el proxy (nginx, Traefik, AWS ALB, etc.).

4. **Redis en Producción**: El almacenamiento en memoria no funciona con múltiples replicas del backend. Usar Redis compartido.

## Referencias

- [slowapi Documentation](https://github.com/lauralipar/slowapi)
- [OWASP Rate Limiting Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Rate_Limiting_Cheat_Sheet.html)