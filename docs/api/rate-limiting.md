# Rate Limiting Documentation

Políticas, implementación y manejo de rate limiting en la API CLEBC.

## Resumen de Límites

| Endpoint / Grupo | Límite | Ventana | Algoritmo | Headers |
|------------------|--------|---------|-----------|---------|
| `POST /auth/login` | 5 req | 15 min | Sliding Window | ✅ |
| `POST /auth/2fa/verify` | 10 req | 5 min | Sliding Window | ✅ |
| `POST /auth/refresh` | 30 req | 1 min | Token Bucket | ✅ |
| `POST /auth/password/reset` | 3 req | 1 hora | Fixed Window | ✅ |
| `GET /api/v1/*` | 100 req | 1 min | Sliding Window | ✅ |
| `POST/PATCH/DELETE /api/v1/*` | 50 req | 1 min | Sliding Window | ✅ |
| `GET /reports/*` | 10 req | 1 min | Sliding Window | ✅ |
| `POST /uploads/*` | 5 req | 5 min | Fixed Window | ✅ |
| Webhooks entrantes | 100 req | 1 min | Sliding Window | ✅ |

---

## Headers de Respuesta

Todas las respuestas incluyen headers de rate limiting:

```http
X-RateLimit-Limit: 100          # Límite máximo en la ventana
X-RateLimit-Remaining: 95       # Requests restantes en ventana actual
X-RateLimit-Reset: 1705324800   # Unix timestamp cuando se reinicia la ventana
Retry-After: 60                 # Segundos hasta próximo request permitido (solo si excedido)
```

### Ejemplo Respuesta Exitosa
```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 94
X-RateLimit-Reset: 1705324800
Content-Type: application/json

{"data": "..."}
```

### Ejemplo Rate Limited (429)
```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1705324800
Retry-After: 45
Content-Type: application/json

{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Límite de requests excedido. Intente nuevamente en 45 segundos.",
    "details": [],
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

---

## Algoritmos Utilizados

### 1. Sliding Window Log (La mayoría de endpoints)

Más preciso, evita bursts en bordes de ventana.

```python
# Pseudocode
def check_rate_limit(key: str, limit: int, window_seconds: int) -> bool:
    now = time.time()
    window_start = now - window_seconds
    
    # Obtener timestamps de requests previos
    timestamps = redis.lrange(f"ratelimit:{key}", 0, -1)
    timestamps = [float(ts) for ts in timestamps if float(ts) > window_start]
    
    if len(timestamps) >= limit:
        # Calcular cuándo estará disponible el siguiente slot
        oldest = min(timestamps)
        retry_after = int(oldest + window_seconds - now) + 1
        return False, retry_after
    
    # Agregar timestamp actual
    redis.lpush(f"ratelimit:{key}", now)
    redis.expire(f"ratelimit:{key}", window_seconds + 1)
    return True, 0
```

### 2. Token Bucket (Refresh Token)

Permite bursts controlados, suave para renovación de tokens.

```python
def check_token_bucket(key: str, capacity: int, refill_rate: float) -> bool:
    # capacity = max tokens (ej: 30)
    # refill_rate = tokens por segundo (ej: 0.5 = 1 cada 2 seg)
    
    bucket = redis.hmget(f"tokenbucket:{key}", "tokens", "last_refill")
    tokens = float(bucket[0]) if bucket[0] else capacity
    last_refill = float(bucket[1]) if bucket[1] else time.time()
    
    # Refill
    now = time.time()
    elapsed = now - last_refill
    tokens = min(capacity, tokens + elapsed * refill_rate)
    
    if tokens >= 1:
        tokens -= 1
        redis.hmset(f"tokenbucket:{key}", {"tokens": tokens, "last_refill": now})
        redis.expire(f"tokenbucket:{key}", 3600)
        return True, 0
    
    # Calcular tiempo hasta próximo token
    retry_after = int((1 - tokens) / refill_rate) + 1
    return False, retry_after
```

### 3. Fixed Window (Endpoints sensibles)

Más simple, para endpoints donde bursts no son críticos.

```python
def check_fixed_window(key: str, limit: int, window_seconds: int) -> bool:
    window_id = int(time.time() // window_seconds)
    composite_key = f"ratelimit:{key}:{window_id}"
    
    current = redis.incr(composite_key)
    if current == 1:
        redis.expire(composite_key, window_seconds * 2)
    
    if current > limit:
        ttl = redis.ttl(composite_key)
        return False, ttl
    
    return True, 0
```

---

## Claves de Rate Limiting

### Por Usuario Autenticado
```
ratelimit:api_get:{user_id}:{window_id}
ratelimit:api_post:{user_id}:{window_id}
```

### Por IP (Endpoints públicos)
```
ratelimit:auth_login:{ip}:{window_id}
ratelimit:auth_2fa:{ip}:{window_id}
ratelimit:auth_refresh:{ip}:{window_id}
```

### Por API Key (Próximamente)
```
ratelimit:apikey:{key_hash}:{window_id}
```

---

## Configuración por Endpoint

### Autenticación
```yaml
# /auth/login
endpoint: POST /api/v1/auth/login
limit: 5
window: 900          # 15 min
algorithm: sliding_window
key: "auth_login:{ip}"
scope: ip

# /auth/2fa/verify
endpoint: POST /api/v1/auth/2fa/verify
limit: 10
window: 300          # 5 min
algorithm: sliding_window
key: "auth_2fa:{user_id}"
scope: user

# /auth/refresh
endpoint: POST /api/v1/auth/refresh
limit: 30
window: 60           # 1 min
algorithm: token_bucket
capacity: 30
refill_rate: 0.5     # 1 token cada 2 seg
key: "auth_refresh:{user_id}"
scope: user
```

### API General
```yaml
# GET endpoints
endpoint: GET /api/v1/*
limit: 100
window: 60           # 1 min
algorithm: sliding_window
key: "api_get:{user_id}"
scope: user

# POST/PATCH/DELETE
endpoint: POST|PATCH|DELETE /api/v1/*
limit: 50
window: 60           # 1 min
algorithm: sliding_window
key: "api_write:{user_id}"
scope: user
```

### Reportes y Cargas
```yaml
# Reportes
endpoint: GET /api/v1/reports/*
limit: 10
window: 60
algorithm: sliding_window
key: "reports:{user_id}"

# Cargas masivas
endpoint: POST /api/v1/uploads/*
limit: 5
window: 300          # 5 min
algorithm: fixed_window
key: "uploads:{user_id}"
```

---

## Manejo en Cliente

### Backoff Exponencial con Jitter

```typescript
// rate-limit-handler.ts
interface RateLimitInfo {
  limit: number;
  remaining: number;
  reset: number;
  retryAfter?: number;
}

class RateLimitHandler {
  private parseHeaders(headers: Record<string, string>): RateLimitInfo {
    return {
      limit: parseInt(headers['x-ratelimit-limit'] || '0'),
      remaining: parseInt(headers['x-ratelimit-remaining'] || '0'),
      reset: parseInt(headers['x-ratelimit-reset'] || '0'),
      retryAfter: headers['retry-after'] ? parseInt(headers['retry-after']) : undefined
    };
  }
  
  async requestWithRetry<T>(
    requestFn: () => Promise<{data: T, headers: Record<string, string>}>,
    maxRetries = 3,
    baseDelay = 1000
  ): Promise<T> {
    let lastError: Error;
    
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      try {
        const response = await requestFn();
        return response.data;
      } catch (error) {
        lastError = error;
        
        if (!this.isRateLimited(error)) {
          throw error;
        }
        
        const rateLimitInfo = this.extractRateLimitInfo(error);
        const delay = this.calculateDelay(rateLimitInfo, attempt);
        
        console.warn(`Rate limited (attempt ${attempt + 1}/${maxRetries + 1}). Waiting ${delay}ms`);
        await this.sleep(delay);
      }
    }
    
    throw lastError;
  }
  
  private isRateLimited(error: any): boolean {
    return error.response?.status === 429 || 
           error.response?.headers['x-ratelimit-remaining'] === '0';
  }
  
  private extractRateLimitInfo(error: any): RateLimitInfo {
    const headers = error.response?.headers || {};
    return {
      limit: parseInt(headers['x-ratelimit-limit'] || '0'),
      remaining: parseInt(headers['x-ratelimit-remaining'] || '0'),
      reset: parseInt(headers['x-ratelimit-reset'] || '0'),
      retryAfter: headers['retry-after'] ? parseInt(headers['retry-after']) : undefined
    };
  }
  
  private calculateDelay(info: RateLimitInfo, attempt: number): number {
    // Prioridad 1: Retry-After header
    if (info.retryAfter) {
      return (info.retryAfter + 1) * 1000; // +1 seg buffer
    }
    
    // Prioridad 2: Reset timestamp
    if (info.reset) {
      const now = Math.floor(Date.now() / 1000);
      const wait = Math.max(0, info.reset - now + 1);
      return wait * 1000;
    }
    
    // Prioridad 3: Exponential backoff con jitter
    const baseDelay = 1000 * Math.pow(2, attempt);
    const jitter = Math.random() * 1000;
    return baseDelay + jitter;
  }
  
  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

// Uso
const rateLimiter = new RateLimitHandler();

async function apiCall() {
  return rateLimiter.requestWithRetry(async () => {
    const response = await fetch('/api/v1/employees', {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    
    if (!response.ok) {
      const error = new Error(`HTTP ${response.status}`);
      error.response = { status: response.status, headers: Object.fromEntries(response.headers) };
      throw error;
    }
    
    return { data: await response.json(), headers: Object.fromEntries(response.headers) };
  });
}
```

### Python (httpx + tenacity)

```python
# rate_limiter.py
import httpx
import time
import random
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential_jitter,
    retry_if_exception_type
)

class RateLimitException(httpx.HTTPStatusError):
    def __init__(self, response: httpx.Response):
        self.rate_limit_info = self._parse_headers(response.headers)
        super().__init__(
            f"Rate limited: {response.status_code}",
            request=response.request,
            response=response
        )
    
    def _parse_headers(self, headers) -> dict:
        return {
            'limit': int(headers.get('X-RateLimit-Limit', 0)),
            'remaining': int(headers.get('X-RateLimit-Remaining', 0)),
            'reset': int(headers.get('X-RateLimit-Reset', 0)),
            'retry_after': int(headers.get('Retry-After', 0)) if headers.get('Retry-After') else None
        }

def is_rate_limited(exc: Exception) -> bool:
    return isinstance(exc, RateLimitException)

def calculate_wait(exc: RateLimitException, attempt: int) -> float:
    info = exc.rate_limit_info
    
    if info['retry_after']:
        return info['retry_after'] + 1
    
    if info['reset']:
        wait = max(0, info['reset'] - time.time() + 1)
        return wait
    
    # Exponential backoff con jitter
    return min(2 ** attempt + random.uniform(0, 1), 60)

@retry(
    retry=retry_if_exception_type(RateLimitException),
    wait=wait_exponential_jitter(initial=1, max=60),
    stop=stop_after_attempt(3),
    reraise=True
)
async def api_request_with_retry(client: httpx.AsyncClient, method: str, url: str, **kwargs):
    response = await client.request(method, url, **kwargs)
    
    if response.status_code == 429:
        raise RateLimitException(response)
    
    response.raise_for_status()
    return response

# Uso
async def get_employees():
    async with httpx.AsyncClient(base_url="https://api.recibos.clebc.cl/api/v1") as client:
        client.headers['Authorization'] = f'Bearer {access_token}'
        
        response = await api_request_with_retry(client, 'GET', '/employees')
        return response.json()
```

---

## Monitoreo y Alertas

### Métricas Prometheus

```promql
# Rate limit hits por endpoint
rate(http_requests_total{status="429"}[5m])

# Porcentaje de requests rate limited
sum(rate(http_requests_total{status="429"}[5m])) 
/ sum(rate(http_requests_total[5m]))

# Top endpoints rate limited
topk(10, sum by (handler) (rate(http_requests_total{status="429"}[5m])))

# Usuarios más rate limited
topk(20, sum by (user_id) (rate(http_requests_total{status="429"}[5m])))
```

### Alertas

```yaml
# prometheus-rules-ratelimit.yaml
groups:
- name: rate-limiting.alerts
  rules:
  - alert: HighRateLimitPercentage
    expr: |
      sum(rate(http_requests_total{status="429"}[5m])) 
      / sum(rate(http_requests_total[5m])) > 0.05
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Rate limit rate > 5% of total requests"
      
  - alert: UserHeavilyRateLimited
    expr: |
      sum by (user_id) (rate(http_requests_total{status="429"}[5m])) > 10
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "User {{ $labels.user_id }} heavily rate limited"
      
  - alert: AuthEndpointRateLimited
    expr: |
      rate(http_requests_total{handler=~"/auth/.*",status="429"}[5m]) > 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Auth endpoints being rate limited - possible brute force"
```

---

## Testing de Rate Limiting

### Test Automatizado

```python
# tests/test_rate_limiting.py
import pytest
import asyncio
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_login_rate_limit(client: AsyncClient):
    """Test login rate limit: 5 req / 15 min"""
    for i in range(6):
        response = await client.post('/auth/login', json={
            'email': 'admin@clebc.cl',
            'password': 'wrongpassword'
        })
        
        if i < 5:
            assert response.status_code == 401  # Invalid credentials
            assert 'X-RateLimit-Remaining' in response.headers
        else:
            assert response.status_code == 429
            assert response.json()['error']['code'] == 'RATE_LIMIT_EXCEEDED'
            assert 'Retry-After' in response.headers

@pytest.mark.asyncio
async def test_api_rate_limit(client: AsyncClient, auth_headers):
    """Test general API rate limit: 100 req / 1 min"""
    # Hacer 105 requests rápidas
    tasks = [client.get('/employees?size=1', headers=auth_headers) for _ in range(105)]
    responses = await asyncio.gather(*tasks)
    
    # Primeras 100 deberían pasar (200 o 401 si no hay datos)
    success_count = sum(1 for r in responses if r.status_code != 429)
    rate_limited_count = sum(1 for r in responses if r.status_code == 429)
    
    assert success_count >= 100
    assert rate_limited_count >= 5
    
    # Verificar headers en rate limited
    rate_limited = [r for r in responses if r.status_code == 429][0]
    assert rate_limited.headers['X-RateLimit-Limit'] == '100'
    assert rate_limited.headers['X-RateLimit-Remaining'] == '0'
    assert 'Retry-After' in rate_limited.headers

@pytest.mark.asyncio
async def test_2fa_rate_limit(client: AsyncClient, user_with_2fa):
    """Test 2FA verify rate limit: 10 req / 5 min"""
    # Login para obtener challenge_id
    login = await client.post('/auth/login', json={
        'email': user_with_2fa.email,
        'password': user_with_2fa.password
    })
    challenge_id = login.json()['challenge_id']
    
    # 11 intentos con código wrong
    for i in range(11):
        response = await client.post('/auth/2fa/verify', json={
            'code': '000000',
            'challenge_id': challenge_id
        })
        
        if i < 10:
            assert response.status_code == 400
        else:
            assert response.status_code == 429
            assert response.json()['error']['code'] == 'RATE_LIMIT_EXCEEDED'
```

---

## Excepciones y Whitelisting

### IPs de Confianza (Internal Services)
```nginx
# En Nginx / ALB
# Permitir health checks sin rate limit
location /health {
    limit_req off;
    proxy_pass http://backend;
}

# Permitir monitoring
allow 10.0.0.0/8;  # VPC CIDR
allow 172.16.0.0/12;
deny all;
```

### API Keys (Próximamente)
```yaml
# Config para API keys con límites elevados
apikey_limits:
  premium:
    multiplier: 10x
    burst_allowance: 2x
  enterprise:
    multiplier: 50x
    burst_allowance: 5x
  internal:
    multiplier: 100x
    burst_allowance: 10x
```

---

## Mejores Prácticas para Clientes

1. **Cachea responses** cuando sea posible (GET idempotentes)
2. **Implementa retry con backoff** exponencial + jitter
3. **Respeta Retry-After** header siempre
4. **Monitorea tus propios límites** (X-RateLimit-Remaining)
5. **Agrupa requests** cuando sea posible (batch endpoints)
6. **Usa conditional requests** (ETag, If-None-Match) para polling
7. **Implementa circuit breaker** para fallos en cascada