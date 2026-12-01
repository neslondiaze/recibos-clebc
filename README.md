# Sistema de Gestión de Recibos de Pago - CLEBC

Aplicación web para la gestión de nóminas y recibos de pago del Consejo Legislativo del Estado Bolivariano de Cojedes (CLEBC).

## 🚀 Características Principales

- **Autenticación segura**: JWT + 2FA (TOTP) compatible con Google Authenticator, Authy, Microsoft Authenticator
- **Gestión de empleados**: CRUD completo con datos contractuales y de nómina
- **Carga masiva**: Importación CSV, XLSX y PDF con validación fila a fila y reporte de errores
- **Generación de recibos**: Motor PDF que replica exactamente el formato oficial (RECIBOS.xlsx)
- **Portal del empleado**: Consulta, descarga e impresión de recibos propios
- **Panel de administración**: Gestión de usuarios, auditoría, estadísticas y backup
- **Auditoría completa**: Trazabilidad de todas las acciones (login, carga, descarga, generación, etc.)
- **Despliegue Docker**: Contenedores listos para producción con Nginx reverse proxy

## 🛠 Stack Tecnológico

| Capa | Tecnología |
|------|------------|
| **Backend** | Python 3.11 + FastAPI + SQLAlchemy 2.0 + Alembic |
| **Frontend** | React 18 + TypeScript + Vite + TailwindCSS |
| **Base de Datos** | SQLite (persistido en volume Docker) |
| **Auth** | JWT + bcrypt + pyotp (TOTP) |
| **Procesamiento** | pandas, openpyxl, pdfplumber |
| **PDF** | reportlab / weasyprint |
| **Contenedores** | Docker + Docker Compose |
| **CI/CD** | GitHub Actions |
| **Testing** | pytest + Playwright |

## 📋 Requisitos Previos

- Docker 24+ y Docker Compose 2+
- Git
- (Opcional) Python 3.11+ para desarrollo local

## 🚀 Inicio Rápido

### 1. Clonar repositorio
```bash
git clone https://github.com/neslondiaze/recibos-clebc.git
cd recibos-clebc
```

### 2. Configurar variables de entorno
```bash
cp .env.example .env
# Editar .env con valores seguros (especialmente SECRET_KEY)
```

### 3. Levantar con Docker Compose
```bash
# Desarrollo
docker-compose up -d --build

# Producción (con Nginx + SSL)
docker-compose --profile production up -d --build
```

### 4. Acceder a la aplicación
- **Frontend**: http://localhost:5173 (dev) / https://localhost (prod)
- **Backend API**: http://localhost:8000
- **Documentación API**: http://localhost:8000/docs

### 5. Credenciales por defecto
```
Email: admin@clebc.gob.ve
Password: AdminCLEBC2026!
```
> ⚠️ **Cambiar contraseña inmediatamente en primer acceso**

## 📁 Estructura del Proyecto

```
recibos-clebc/
├── backend/                 # API FastAPI
│   ├── app/
│   │   ├── api/v1/         # Endpoints REST
│   │   ├── core/           # Config, seguridad, BD
│   │   ├── models/         # Modelos SQLAlchemy
│   │   ├── schemas/        # Esquemas Pydantic
│   │   ├── services/       # Servicios de negocio
│   │   └── db/             # Seeds, migraciones
│   ├── migrations/         # Alembic migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # React + Vite
│   ├── src/
│   │   ├── components/     # Componentes UI reutilizables
│   │   ├── pages/          # Páginas/Rutas
│   │   ├── context/        # React Context (Auth)
│   │   ├── services/       # Cliente API (axios)
│   │   ├── hooks/          # Custom hooks
│   │   ├── types/          # Types TypeScript
│   │   └── styles/         # Tailwind + CSS global
│   ├── package.json
│   └── Dockerfile
├── docker/
│   ├── backend/
│   ├── frontend/
│   └── nginx/
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🔐 Roles y Permisos

| Rol | Permisos |
|-----|----------|
| **Admin** | Acceso total: usuarios, auditoría, backup, configuración |
| **RRHH** | Empleados, períodos, cargas masivas, generación de recibos |
| **Empleado** | Portal personal: ver/descargar sus recibos |

## 📊 Modelo de Datos Principal

- **Usuarios**: Auth, roles, 2FA
- **Empleados**: Datos contractuales, tipo nómina, conceptos por defecto
- **Conceptos**: Catálogo maestro (4 asignaciones + 6 deducciones)
- **Períodos**: Quincenas (1-15 y 16-fin de mes)
- **Recibos**: Cabecera + líneas de detalle por empleado/período
- **Cargas Masivas**: Auditoría de imports
- **Auditoría**: Log inmutable de todas las acciones

## 🎨 Paleta de Colores (CLEBC)

| Color | Uso | HEX |
|-------|-----|-----|
| Naranja primario | Botones, enlaces, acentos | `#FC8C12` |
| Beige cálido | Fondos secundarios | `#EFDCC3` |
| Crema suave | Tarjetas, contenedores | `#DED0C0` |
| Gris claro | Fondo general | `#E6E0DB` |
| Blanco | Tarjetas, modales | `#FFFFFF` |

## 🔧 Desarrollo Local

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Configurar .env
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## 🧪 Testing

```bash
# Backend
cd backend
pytest -v --cov=app

# Frontend
cd frontend
npm run test        # Unit tests
npm run test:e2e    # Playwright E2E
```

## 📦 Despliegue Producción

### Stack Completo de Producción (Recomendado)
Incluye: Aplicación + SSL/TLS (Let's Encrypt) + Monitoring (Prometheus + Grafana) + Backup automatizado

```bash
# 1. Configurar variables de producción
cp .env.production.example .env.production
# Editar .env.production con valores REALES (SECRET_KEY, DOMAIN, emails, etc.)

# 2. Configurar DNS: A/AAAA record apuntando a IP del servidor

# 3. Levantar stack completo (app + monitoring)
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d

# 4. Obtener certificados SSL iniciales (Let's Encrypt)
./scripts/setup-ssl.sh

# 5. Verificar despliegue
curl -f https://recibospagosclebc.lat/health
# Debe responder: healthy
```

### Accesos de Monitoreo
| Servicio | URL | Credenciales |
|----------|-----|--------------|
| **Grafana** | `https://recibospagosclebc.lat:3000` | admin / `$GRAFANA_ADMIN_PASSWORD` |
| **Prometheus** | `https://recibospagosclebc.lat:9090` | (interno) |
| **Alertmanager** | `https://recibospagosclebc.lat:9093` | (interno) |

### Dashboards Incluidos
- **Overview**: Estado general, request rate, latency, error rate, rate limit hits
- **Application**: Métricas por endpoint, códigos HTTP, usuarios activos
- **Infrastructure**: CPU, memoria, disco, red, contenedores

### Alertas Configuradas
- High error rate (>5%)
- High latency (P95 > 2s)
- Rate limit exceeded
- Disk space low (<15%) / critical (<5%)
- Container restarts
- Backup failures

---

### Despliegue Manual (Solo App + Nginx)
```bash
# 1. Configurar .env.production
cp .env.production.example .env.production

# 2. Colocar certificados SSL en docker/nginx/ssl/
#    cert.pem, key.pem (o usar Let's Encrypt con setup-ssl.sh)

# 3. Levantar
docker compose -f docker-compose.prod.yml up -d

# 4. Verificar
curl -f https://recibospagosclebc.lat/health
```

## 🔒 Seguridad

- Headers de seguridad (CSP, HSTS, X-Frame-Options, etc.)
- Rate limiting en endpoints de auth
- Validación y sanitización de uploads
- Logs de auditoría inmutables
- Tokens JWT con expiración corta + refresh tokens
- 2FA obligatorio para roles sensibles
- Contenedores non-root con capabilities reducidas
- Read-only filesystems en contenedores
- Escaneo de vulnerabilidades (Trivy) en CI/CD
- Dependency scanning (Dependabot) automatizado

## 🔄 CI/CD Pipeline

Pipeline completo en GitHub Actions (`.github/workflows/ci-cd.yml`):

```mermaid
graph LR
    A[Push/PR] --> B[Lint]
    B --> C[Tests]
    C --> D[Security Scan]
    D --> E[Build Images]
    E --> F[Deploy Staging]
    F --> G[Manual Approval]
    G --> H[Deploy Production]
```

**Stages:**
1. **Lint**: Black, isort, flake8, mypy (Python) + ESLint, TypeScript, Prettier (Frontend)
2. **Tests**: pytest (coverage ≥80%) + npm test + E2E
3. **Security**: Trivy (container/fs), pip-audit, npm audit, TruffleHog (secrets)
4. **Build**: Multi-stage Docker builds, SBOM, provenance, cosign signing
5. **Deploy Staging**: Auto en branch `develop`
6. **Deploy Production**: Manual approval requerido en branch `main`

**Dependabot**: Actualizaciones automáticas semanales + security updates diarias + auto-merge para patch/minor

---

## 💾 Backup & Disaster Recovery

### Backup Automatizado
- **Frecuencia**: Diario 02:00 (configurable en `BACKUP_SCHEDULE`)
- **Retención local**: 30 días
- **Formato**: SQL dump + gzip + verificación de integridad
- **Script**: `scripts/backup.sh` (ejecutado en contenedor `backup`)

### Replicación Cross-Region
- **Destino**: S3 compatible (AWS S3, MinIO, etc.)
- **Clase**: GLACIER_IR (acceso infrecuente, bajo costo)
- **Retención remota**: 365 días
- **Script**: `scripts/replicate-backup.sh` (ejecutar via cron/scheduler)

### Restauración Point-in-Time
```bash
# Restaurar backup más reciente
./scripts/restore.sh

# Restaurar backup específico
./scripts/restore.sh backups/backup_20240115_020000.sql.gz

# Dry-run (simular)
DRY_RUN=true ./scripts/restore.sh
```

### Plan de Recuperación Completo
Ver: [`docs/disaster-recovery.md`](docs/disaster-recovery.md)

Incluye:
- 4 escenarios de recuperación (RTO 30min - 4h)
- Checklists pre/post recuperación
- Contactos de emergencia
- Tests de restauración obligatorios (mensuales)
- Failover drills trimestrales

## 📄 Licencia

Proyecto privado - CLEBC - Todos los derechos reservados.

## 👥 Equipo

- **Project Director**: Cristian
- **Backend**: Nelson
- **Frontend**: Noris
- **UI/UX**: Nordanis
- **DevOps**: Alfredo
- **QA**: Emilio
- **Docs**: Carlos
- **Seguridad**: Blue Team / Red Team

---

**Desarrollado con ❤️ para el CLEBC**