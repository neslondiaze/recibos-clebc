# Visión General de la Arquitectura

Arquitectura del Sistema de Recibos de Sueldo CLEBC.

## Diagrama de Alto Nivel

```mermaid
graph TB
    subgraph "Cliente"
        UI[Frontend React\nPortales: Empleado + Admin]
        SB[Storybook\nDocumentación componentes]
    end

    subgraph "Edge"
        NGINX[Nginx Reverse Proxy\nSSL/TLS + Rate Limit + Cache]
        WAF[WAF\nModSecurity OWASP CRS]
    end

    subgraph "Backend"
        API[FastAPI Application\nPython 3.11]
        AUTH[Auth Service\nJWT + 2FA TOTP]
        WORKER[Background Workers\nCelery + Redis]
    end

    subgraph "Data"
        PG[(PostgreSQL 15\nPrimary + Replica)]
        REDIS[(Redis 7\nCache + Sessions + Queue)]
        S3[Object Storage\nMinIO/S3 - PDFs, Docs]
    end

    subgraph "Observabilidad"
        PROM[Prometheus\nMetrics]
        GRAF[Grafana\nDashboards]
        LOKI[Loki\nLogs]
        TEMPO[Tempo\nTraces]
        ALERT[Alertmanager\nAlertas]
    end

    subgraph "CI/CD"
        GHA[GitHub Actions\nBuild + Test + Deploy]
        REG[Container Registry\nGHCR/Docker Hub]
        K8S[Kubernetes\nArgoCD/Flux]
    end

    UI --> NGINX
    SB --> NGINX
    NGINX --> WAF
    WAF --> API
    API --> AUTH
    API --> PG
    API --> REDIS
    API --> S3
    API --> WORKER
    WORKER --> PG
    WORKER --> REDIS
    WORKER --> S3
    
    API --> PROM
    WORKER --> PROM
    NGINX --> PROM
    PG --> PROM
    REDIS --> PROM
    
    API --> LOKI
    NGINX --> LOKI
    WORKER --> LOKI
    
    GHA --> REG
    REG --> K8S
```

## Componentes Principales

### Frontend (React + Vite + Tailwind)

| Aspecto | Detalle |
|---------|---------|
| **Framework** | React 18.2 + TypeScript 5.9 |
| **Build** | Vite 5.2 |
| **Estilos** | Tailwind CSS 3.4 + CSS Variables (Design Tokens) |
| **Routing** | React Router 6.23 |
| **Estado** | React Context + Hooks (Auth, UI) |
| **Forms** | React Hook Form + Zod |
| **HTTP** | Axios + Interceptors (auth, refresh) |
| **UI Kit** | Componentes propios (Button, Input, Card, Table, Modal, etc.) |
| **Iconos** | Lucide React |
| **Fechas** | date-fns |
| **Testing** | Vitest + React Testing Library |
| **Docs** | Storybook 8.6 + MDX |
| **PWA** | Service Worker (Workbox) |

**Estructura**:
```
frontend/src/
├── components/
│   ├── ui/           # Componentes base (Button, Input, Card...)
│   ├── layout/       # Layout, Sidebar, Header
│   └── forms/        # Formularios compuestos
├── pages/
│   ├── auth/         # Login, Register, 2FA
│   ├── portal/       # Portal empleado
│   └── admin/        # Panel admin
├── context/          # AuthContext, UIContext
├── services/         # API client (axios instance)
├── hooks/            # Custom hooks
├── types/            # TypeScript interfaces
├── styles/           # Tailwind + CSS variables
└── utils/            # Helpers
```

### Backend (FastAPI + Python)

| Aspecto | Detalle |
|---------|---------|
| **Framework** | FastAPI 0.109 |
| **Python** | 3.11 |
| **ORM** | SQLAlchemy 2.0 (Async) |
| **Validación** | Pydantic v2 |
| **Auth** | python-jose + pyotp (TOTP) + passlib (bcrypt) |
| **Migraciones** | Alembic |
| **Tasks** | Celery + Redis (broker/result) |
| **PDF** | WeasyPrint / ReportLab |
| **Email** | aiosmtplib + Jinja2 templates |
| **Storage** | boto3 (S3/MinIO compatible) |
| **Testing** | pytest + httpx + factory_boy |
| **Docs** | OpenAPI 3.1 (auto) + Scalar/Redoc |

**Estructura**:
```
backend/app/
├── api/
│   ├── v1/
│   │   ├── endpoints/    # Routers por recurso
│   │   └── deps.py       # Dependencies (auth, pagination)
│   └── router.py         # APIRouter principal
├── core/
│   ├── config.py         # Settings (pydantic-settings)
│   ├── security.py       # JWT, passwords, 2FA
│   ├── database.py       # Engine, session
│   └── exceptions.py     # Exception handlers
├── models/               # SQLAlchemy models
├── schemas/              # Pydantic schemas (request/response)
├── services/             # Business logic
│   ├── auth.py
│   ├── payroll.py
│   ├── pdf.py
│   ├── email.py
│   └── storage.py
├── tasks/                # Celery tasks
│   ├── payroll.py
│   ├── email.py
│   └── reports.py
├── db/
│   ├── session.py
│   └── init_db.py
└── utils/                # Helpers
```

### Base de Datos (PostgreSQL 15)

**Extensiones habilitadas**:
- `uuid-ossp` - UUIDs
- `pg_trgm` - Búsqueda texto
- `btree_gin` - Índices compuestos
- `pg_stat_statements` - Query stats

**Esquemas principales**:
```sql
-- Usuarios y auth
users, roles, permissions, user_sessions, login_attempts

-- Empleados
employees, contracts, salary_history, documents, dependents

-- Nómina
periods, period_employees, earnings, deductions, receipts

-- Cargas
uploads, upload_errors, upload_preview

-- Configuración
concepts, parameters, afp_list, health_list, tax_brackets

-- Auditoría
audit_logs, webhook_events
```

**Particionamiento**:
- `receipts` particionado por mes (period_id)
- `audit_logs` particionado por mes
- `login_attempts` particionado por mes

### Cache y Colas (Redis 7)

| Uso | Estructura | TTL |
|-----|------------|-----|
| **Sessions** | `session:{user_id}:{token_hash}` | 7 días |
| **Rate Limit** | `ratelimit:{endpoint}:{ip}` | Ventana |
| **Refresh Tokens** | `refresh:{token_hash}` | 7 días |
| **2FA Challenges** | `2fa:{user_id}:{challenge}` | 5 min |
| **Password Reset** | `pwdreset:{token}` | 1 hora |
| **Celery Broker** | Listas + Streams | - |
| **Cache Queries** | `cache:{query_hash}` | 5-60 min |
| **PDF Generation Queue** | Stream `pdf:generation` | - |

### Object Storage (MinIO/S3)

**Buckets**:
```
clebc-receipts/           # PDFs de recibos (private)
  └── {period_id}/
      └── {employee_id}/
          └── receipt_{id}.pdf

clebc-documents/          # Documentos empleados (private)
  └── {employee_id}/
      └── {doc_type}/
          └── {uuid}_{filename}

clebc-reports/            # Reportes generados (private)
  └── {report_type}/
      └── {period_id}/
          └── {uuid}.{xlsx,csv,pdf}

clebc-templates/          # Plantillas PDF (public read)
  └── receipt_template.html

clebc-exports/            # Exports admin (private, signed URLs)
  └── {user_id}/
      └── {timestamp}_{filename}
```

---

## Flujos de Datos Principales

### 1. Login + 2FA

```mermaid
sequenceDiagram
    participant U as Usuario
    participant F as Frontend
    participant A as API
    participant R as Redis
    participant DB as PostgreSQL
    
    U->>F: Email + Password
    F->>A: POST /auth/login
    A->>DB: Validar credenciales
    DB-->>A: User + hash
    A->>A: Verificar bcrypt
    alt 2FA habilitado
        A->>R: Guardar challenge temporal
        A-->>F: 200 + requires_2fa=true
        F->>U: Pedir código TOTP
        U->>F: Código 6 dígitos
        F->>A: POST /auth/2fa/verify
        A->>R: Verificar challenge
        A->>A: Verificar TOTP (pyotp)
        A->>R: Invalidar challenge
    end
    A->>A: Generar JWT access + refresh
    A->>R: Guardar refresh token (hash)
    A-->>F: Tokens + User
    F->>U: Redirigir a Dashboard
```

### 2. Generación de Recibos

```mermaid
sequenceDiagram
    participant A as Admin
    participant API as API
    participant W as Worker
    participant DB as PostgreSQL
    participant S3 as MinIO
    participant E as Email
    
    A->>API: POST /receipts/generate {period_id}
    API->>DB: Validar período (cerrado, datos completos)
    API->>W: Enqueue job generation (Celery)
    API-->>A: 202 Accepted + job_id
    
    W->>DB: Leer empleados + datos período
    loop Para cada empleado
        W->>W: Calcular haberes/descuentos
        W->>W: Generar HTML (Jinja2)
        W->>W: Convertir a PDF (WeasyPrint)
        W->>W: Calcular hash SHA256
        W->>W: Insertar QR verificación
        W->>S3: Subir PDF (private)
        W->>DB: Guardar receipt + hash + s3_key
    end
    W->>DB: Actualizar período status = paid
    W->>E: Enqueue emails (batch)
    W-->>API: Job completado
    
    E->>E: Enviar emails (paralelo, rate limited)
    E-->>U: Notificación "Recibo disponible"
```

### 3. Carga Masiva de Recibos

```mermaid
sequenceDiagram
    participant A as Admin
    participant API as API
    participant V as Validator
    participant DB as PostgreSQL
    participant S3 as MinIO
    
    A->>API: POST /uploads/receipts (multipart)
    API->>S3: Subir archivo original
    API->>V: Parsear (pandas/openpyxl)
    V->>V: Validar estructura + columnas
    V->>DB: Verificar RUTs existen + activos
    V->>V: Calcular totales por fila
    V->>V: Validar reglas negocio
    V-->>API: Preview + errores/warnings
    API-->>A: Vista previa para confirmar
    
    A->>API: POST /uploads/{id}/confirm
    API->>DB: Transacción: insertar earnings/deductions
    API->>DB: Marcar upload confirmed
    API-->>A: Confirmación + resumen
```

---

## Seguridad

### Defense in Depth

| Capa | Medidas |
|------|---------|
| **Red** | VPC privada, Security Groups, NACLs, WAF |
| **Transporte** | TLS 1.3 obligatorio, HSTS, Certificate Pinning |
| **Aplicación** | JWT RS256, 2FA TOTP, Rate limiting, CSP, Sanitización |
| **Datos** | Encriptación en reposo (AES-256), en tránsito (TLS), PII hasheada |
| **Acceso** | RBAC + ABAC, Principle of least privilege, Audit logging |
| **Infra** | Immutable containers, Signed images, Vulnerability scanning |

### Headers de Seguridad (Nginx + FastAPI)

```nginx
# Nginx
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self'; frame-ancestors 'none';" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
```

### Secrets Management

```yaml
# Kubernetes SealedSecrets / Vault / AWS Secrets Manager
secrets:
  - POSTGRES_PASSWORD
  - JWT_SECRET (rotar cada 90 días)
  - SECRET_KEY (rotar cada 90 días)
  - S3_ACCESS_KEY / S3_SECRET_KEY
  - SMTP_PASSWORD
  - ENCRYPTION_KEY (para campos sensibles en BD)
```

---

## Escalabilidad

### Horizontal Scaling

| Componente | Estrategia |
|------------|------------|
| **Frontend** | Static files en CDN (CloudFlare/CloudFront), múltiples replicas |
| **API** | Stateless, multiple replicas behind LB, session affinity no requerido |
| **Workers** | Celery autoscaling (KEDA) basado en cola length |
| **PostgreSQL** | Read replicas para queries, PgBouncer connection pooling |
| **Redis** | Cluster mode (3 masters + replicas), Sentinel para HA |
| **MinIO** | Distributed mode (4+ nodes), erasure coding |

### Performance Targets

| Métrica | Target | Medición |
|---------|--------|----------|
| **API P95** | < 200ms | Prometheus histogram |
| **PDF Generation** | < 5s/recibo | Worker metrics |
| **Bulk Upload (1000 rows)** | < 30s | Job duration |
| **Report Generation** | < 60s | Job duration |
| **Frontend FCP** | < 1.5s | Web Vitals |
| **Frontend TTI** | < 3s | Web Vitals |
| **Availability** | 99.9% | Uptime monitor |

---

## Disaster Recovery

### RPO / RTO

| Componente | RPO | RTO | Estrategia |
|------------|-----|-----|------------|
| **PostgreSQL** | 1 min | 15 min | Streaming replication + WAL-G backups |
| **Redis** | 1 min | 5 min | AOF + RDB snapshots |
| **MinIO** | 0 | 10 min | Cross-region replication |
| **Application** | 0 | 5 min | Blue/Green deploy, rollback < 2 min |

### Backup Schedule

```yaml
# WAL-G / pgBackRest
postgresql:
  full_backup: "daily 02:00 UTC"
  incremental: "every 6 hours"
  wal_archive: "continuous"
  retention: "30 days full, 90 days incremental"
  verification: "weekly restore test"

redis:
  rdb_snapshot: "every 1 hour"
  aof: "everysec"
  replication: "async to standby"

minio:
  replication: "continuous to DR region"
  versioning: "enabled"
  lifecycle: "transition to cold storage after 30 days"
```

---

## Monitoreo y Alertas

### Golden Signals (Por servicio)

| Señal | Métrica | Alerta |
|-------|---------|--------|
| **Latency** | `http_request_duration_seconds{quantile="0.95"}` | > 500ms por 5min |
| **Traffic** | `http_requests_total` | Drop > 50% |
| **Errors** | `http_requests_total{status=~"5.."}` | > 1% por 5min |
| **Saturation** | `container_memory_usage_bytes / limit` | > 80% |

### Dashboards Principales

- **System Overview**: Health general, throughput, error rate
- **API Performance**: Latency percentiles, endpoints top
- **Database**: Connections, slow queries, replication lag
- **Queue Workers**: Queue depth, job duration, success rate
- **Business**: Recibos generados, usuarios activos, pagos procesados

### Alertas Críticas

```yaml
groups:
- name: critical
  rules:
  - alert: APIHighErrorRate
    expr: |
      sum(rate(http_requests_total{status=~"5.."}[5m])) 
      / sum(rate(http_requests_total[5m])) > 0.05
    for: 2m
    labels: {severity: critical}
    annotations:
      summary: "API error rate > 5%"

  - alert: DatabaseReplicationLag
    expr: pg_replication_lag_seconds > 30
    for: 5m
    labels: {severity: critical}

  - alert: QueueBacklog
    expr: celery_queue_length > 1000
    for: 10m
    labels: {severity: warning}

  - alert: DiskSpaceLow
    expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) < 0.1
    for: 5m
    labels: {severity: critical}
```

---

## Decisiones Arquitectónicas (ADR)

| ADR | Título | Estado |
|-----|--------|--------|
| [001](adr/001-use-fastapi.md) | Usar FastAPI sobre Flask/Django | Accepted |
| [002](adr/002-jwt-auth.md) | JWT con refresh tokens + 2FA TOTP | Accepted |
| [003](adr/003-postgresql.md) | PostgreSQL como base de datos principal | Accepted |
| [004](adr/004-celery-workers.md) | Celery + Redis para background jobs | Accepted |
| [005](adr/005-pdf-generation.md) | WeasyPrint para generación PDF | Accepted |
| [006](adr/006-design-tokens.md) | Design Tokens centralizados (JSON/CSS/TS/Figma) | Accepted |
| [007](adr/007-storybook.md) | Storybook para documentación componentes | Accepted |
| [008](adr/008-mkdocs.md) | MkDocs Material para documentación técnica | Accepted |