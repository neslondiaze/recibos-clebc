# Configuración Local de Desarrollo

Guía completa para configurar el entorno de desarrollo del Sistema CLEBC.

## Prerrequisitos

### Herramientas Requeridas

| Herramienta | Versión Mínima | Instalación |
|-------------|----------------|-------------|
| **Git** | 2.40+ | `sudo apt install git` / `brew install git` |
| **Docker** | 24.0+ | [Docker Desktop](https://www.docker.com/products/docker-desktop/) |
| **Docker Compose** | 2.24+ | Incluido en Docker Desktop |
| **Node.js** | 20 LTS | `fnm install 20` / `nvm install 20` |
| **Python** | 3.11 | `pyenv install 3.11` / `brew install python@3.11` |
| **Make** | 4.3+ | `sudo apt install make` / `brew install make` |

### Herramientas Recomendadas (Opcionales)

| Herramienta | Propósito |
|-------------|-----------|
| **VS Code** | Editor principal + extensiones |
| **Postman/Insomnia** | Testing API |
| **TablePlus/DBeaver** | GUI Base de datos |
| **Redis Insight** | GUI Redis |
| **pgAdmin** | GUI PostgreSQL |
| **k9s** | CLI Kubernetes |

---

## Configuración Inicial

### 1. Clonar Repositorio

```bash
# HTTPS
git clone https://github.com/CLEBC/recibos-clebc.git
cd recibos-clebc

# SSH (si tienes clave configurada)
git clone git@github.com:CLEBC/recibos-clebc.git
cd recibos-clebc
```

### 2. Configurar Variables de Entorno

```bash
# Copiar plantilla
cp .env.example .env

# Editar con tus valores
# Mínimo requerido para desarrollo:
# POSTGRES_PASSWORD, SECRET_KEY, JWT_SECRET
nano .env
```

### Variables Críticas para Desarrollo

```env
# .env (desarrollo)
# Base de datos
POSTGRES_PASSWORD=dev_password_123
POSTGRES_DB=recibos_clebc_dev
POSTGRES_USER=clebc_user

# Seguridad (generar con: openssl rand -hex 32)
SECRET_KEY=tu_secret_key_32_chars_minimo_aqui
JWT_SECRET=tu_jwt_secret_diferente_tambien_32_chars
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Frontend
VITE_API_URL=http://localhost:8000

# Email (opcional en dev - usa Mailhog)
SMTP_HOST=mailhog
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=noreply@clebc.local

# Storage (MinIO local)
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=clebc-receipts
S3_REGION=us-east-1

# Redis
REDIS_URL=redis://localhost:6379/0
```

### Generar Secrets Seguros

```bash
# Generar secrets de 32+ caracteres
openssl rand -hex 32
# Ejemplo output: a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456

# Para JWT_SECRET (diferente a SECRET_KEY)
openssl rand -hex 32
```

---

## Levantar Entorno con Docker Compose

### Desarrollo Completo (Recomendado)

```bash
# Levantar todos los servicios
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f

# Ver estado
docker-compose ps
```

### Servicios Incluidos

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| **frontend** | 3000 | React + Vite (Hot Reload) |
| **backend** | 8000 | FastAPI + Uvicorn (Hot Reload) |
| **postgres** | 5432 | PostgreSQL 15 |
| **redis** | 6379 | Redis 7 |
| **minio** | 9000/9001 | Object Storage (API/Console) |
| **mailhog** | 8025/1025 | Email Testing (UI/SMTP) |
| **nginx** | 80/443 | Reverse Proxy (opcional) |

### URLs de Acceso

| Servicio | URL |
|----------|-----|
| **Frontend** | http://localhost:3000 |
| **Backend API** | http://localhost:8000 |
| **API Docs (Swagger)** | http://localhost:8000/docs |
| **API Docs (ReDoc)** | http://localhost:8000/redoc |
| **Storybook** | http://localhost:6006 |
| **MinIO Console** | http://localhost:9001 (minioadmin/minioadmin) |
| **Mailhog UI** | http://localhost:8025 |
| **pgAdmin** | http://localhost:5050 (opcional) |

---

## Desarrollo Backend (FastAPI)

### Estructura del Proyecto

```
backend/
├── app/
│   ├── api/v1/endpoints/    # Endpoints REST
│   ├── core/                # Config, Security, DB
│   ├── models/              # SQLAlchemy Models
│   ├── schemas/             # Pydantic Schemas
│   ├── services/            # Business Logic
│   ├── tasks/               # Celery Tasks
│   └── db/                  # Migrations, Session
├── tests/                   # pytest
├── alembic/                 # Migraciones
├── requirements.txt         # Dependencias
├── requirements-dev.txt     # Dev dependencies
├── Dockerfile
└── pyproject.toml           # Config herramientas
```

### Comandos Útiles

```bash
# Entrar al contenedor backend
docker-compose exec backend bash

# Ejecutar tests
docker-compose exec backend pytest -v
docker-compose exec backend pytest --cov=app --cov-report=html

# Linting
docker-compose exec backend ruff check .
docker-compose exec backend black --check .
docker-compose exec backend mypy app/

# Formateo automático
docker-compose exec backend ruff check --fix .
docker-compose exec backend black .

# Migraciones
docker-compose exec backend alembic revision --autogenerate -m "descripcion"
docker-compose exec backend alembic upgrade head
docker-compose exec backend alembic downgrade -1

# Shell Python
docker-compose exec backend python -c "from app.db.session import SessionLocal; db=SessionLocal(); print('OK')"

# Seed data
docker-compose exec backend python -m scripts.seed_data
```

### Instalación Local (Sin Docker - Opcional)

```bash
cd backend

# Crear venv
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt -r requirements-dev.txt

# Configurar PYTHONPATH
export PYTHONPATH=/path/to/recibos-clebc/backend:$PYTHONPATH

# Variables de entorno local
export DATABASE_URL=postgresql://user:pass@localhost:5432/recibos_clebc
export REDIS_URL=redis://localhost:6379/0

# Ejecutar servidor
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Desarrollo Frontend (React + Vite)

### Estructura del Proyecto

```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/              # Componentes base (Button, Input, Card...)
│   │   ├── layout/          # Layout, Sidebar, Header
│   │   └── forms/           # Formularios compuestos
│   ├── pages/
│   │   ├── auth/            # Login, Register, 2FA
│   │   ├── portal/          # Portal Empleado
│   │   └── admin/           # Panel Admin
│   ├── context/             # AuthContext, UIContext
│   ├── services/            # API Client (axios)
│   ├── hooks/               # Custom hooks
│   ├── types/               # TypeScript interfaces
│   ├── styles/              # Tailwind + CSS Variables
│   └── utils/               # Helpers
├── .storybook/              # Storybook config
├── src/stories/             # Storybook stories
├── public/                  # Assets estáticos
├── package.json
├── tsconfig.json
├── tailwind.config.js
├── vite.config.ts
└── Dockerfile
```

### Comandos Útiles

```bash
cd frontend

# Instalar dependencias
npm install

# Servidor desarrollo (Hot Reload)
npm run dev

# Build producción
npm run build

# Preview build
npm run preview

# Linting
npm run lint

# Type checking
npx tsc --noEmit

# Tests
npm test
npm run test:coverage

# Storybook
npm run storybook
npm run build-storybook
```

### Instalación Local (Sin Docker)

```bash
cd frontend

# Instalar dependencias (con --legacy-peer-deps si hay conflictos)
npm install --legacy-peer-deps

# Variables de entorno
cp .env.example .env.local
# Editar VITE_API_URL=http://localhost:8000

# Servidor desarrollo
npm run dev
```

---

## Base de Datos

### Conexión Directa

```bash
# Desde host (Docker expone puerto 5432)
psql -h localhost -U clebc_user -d recibos_clebc_dev

# Desde contenedor backend
docker-compose exec backend psql -U clebc_user -d recibos_clebc_dev

# Desde contenedor postgres
docker-compose exec postgres psql -U clebc_user -d recibos_clebc_dev
```

### Consultas Útiles

```sql
-- Ver tablas
\dt

-- Ver esquema tabla
\d+ hr.employees

-- Ver tamaño tablas
SELECT schemaname, tablename, 
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname IN ('auth', 'hr', 'payroll', 'config', 'audit')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Ver conexiones activas
SELECT pid, usename, application_name, client_addr, state, 
    query_start, now() - query_start as duration, query
FROM pg_stat_activity 
WHERE state = 'active' AND pid <> pg_backend_pid();

-- Ver locks
SELECT * FROM pg_locks WHERE NOT granted;

-- Ver replicación
SELECT client_addr, state, sync_state, 
    pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) as lag_bytes
FROM pg_stat_replication;
```

### Backup/Restore Local

```bash
# Backup
docker-compose exec postgres pg_dump -U clebc_user recibos_clebc_dev | gzip > backup_$(date +%F).sql.gz

# Restore
gunzip -c backup_2025-01-15.sql.gz | docker-compose exec -T postgres psql -U clebc_user -d recibos_clebc_dev
```

---

## Redis

### Conexión

```bash
# CLI
redis-cli -h localhost -p 6379

# Con auth (si configurado)
redis-cli -h localhost -p 6379 -a $REDIS_PASSWORD

# Monitor comandos
redis-cli MONITOR

# Info memoria
redis-cli INFO memory
```

### Comandos Útiles

```bash
# Ver keys
redis-cli KEYS "*"
redis-cli SCAN 0 MATCH "session:*" COUNT 100

# Ver TTL
redis-cli TTL "session:uuid"

# Ver valor
redis-cli GET "session:uuid"

# Flush DB (CUIDADO - solo dev)
redis-cli FLUSHDB

# Ver memoria
redis-cli INFO memory | grep used_memory_human
```

---

## MinIO (Object Storage)

### Consola Web
- URL: http://localhost:9001
- User: minioadmin
- Pass: minioadmin

### CLI (mc)

```bash
# Instalar mc
curl https://dl.min.io/client/mc/release/linux-amd64/mc -o mc
chmod +x mc
sudo mv mc /usr/local/bin/

# Configurar alias
mc alias set local http://localhost:9000 minioadmin minioadmin

# Listar buckets
mc ls local/

# Ver objetos
mc ls local/clebc-receipts/

# Copiar archivo
mc cp local/clebc-receipts/period/emp/file.pdf ./file.pdf

# Política bucket
mc anonymous set public local/clebc-templates
```

---

## Mailhog (Email Testing)

### UI Web
- URL: http://localhost:8025

### SMTP
- Host: localhost
- Puerto: 1025
- Sin autenticación

### Ver emails en tests

```python
# En tests backend
import aiosmtplib

async def test_email_sent():
    # Mailhog API
    import httpx
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:8025/api/v2/messages")
        messages = response.json()["items"]
        assert len(messages) > 0
        assert "Bienvenido" in messages[0]["Content"]["Body"]
```

---

## Storybook

### Levantar Storybook

```bash
cd frontend
npm run storybook
# Abre en http://localhost:6006
```

### Build Estático

```bash
npm run build-storybook
# Output en storybook-static/
# Servir: npx serve storybook-static
```

### Agregar Nueva Story

```tsx
// src/stories/MiComponente.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { MiComponente } from '../components/ui/MiComponente';

const meta: Meta<typeof MiComponente> = {
  title: 'UI/MiComponente',
  component: MiComponente,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['primary', 'secondary'],
    },
  },
};

export default meta;
type Story = StoryObj<typeof MiComponente>;

export const Primary: Story = {
  args: { variant: 'primary', children: 'Botón' },
};
```

---

## Testing

### Backend (pytest)

```bash
# Todos los tests
docker-compose exec backend pytest

# Con coverage
docker-compose exec backend pytest --cov=app --cov-report=term-missing

# Tests específicos
docker-compose exec backend pytest tests/test_auth.py -v
docker-compose exec backend pytest tests/ -k "test_login" -v

# Markers
docker-compose exec backend pytest -m "unit" -v
docker-compose exec backend pytest -m "integration" -v
docker-compose exec backend pytest -m "slow" -v
```

### Frontend (Vitest)

```bash
cd frontend

# Tests
npm test

# Watch mode
npm run test:watch

# Coverage
npm run test:coverage

# UI
npm run test:ui
```

### E2E (Playwright - Opcional)

```bash
# Instalar
npm install -D @playwright/test
npx playwright install

# Tests
npx playwright test

# UI mode
npx playwright test --ui
```

---

## Debugging

### VS Code Launch Config

```json
// .vscode/launch.json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Backend: FastAPI",
      "type": "python",
      "request": "attach",
      "connect": {
        "host": "localhost",
        "port": 5678
      },
      "pathMappings": [
        {
          "localRoot": "${workspaceFolder}/backend",
          "remoteRoot": "/app"
        }
      ]
    },
    {
      "name": "Frontend: Chrome",
      "type": "chrome",
      "request": "launch",
      "url": "http://localhost:3000",
      "webRoot": "${workspaceFolder}/frontend/src"
    },
    {
      "name": "Full Stack",
      "type": "compound",
      "configurations": ["Backend: FastAPI", "Frontend: Chrome"]
    }
  ]
}
```

### Backend Debug (ptvsd)

```dockerfile
# En Dockerfile.backend (desarrollo)
RUN pip install debugpy
EXPOSE 5678
CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5678", "--wait-for-client", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### Logs Estructurados

```python
# En backend/app/core/logging.py
import structlog

logger = structlog.get_logger()

# Uso
logger.info("user_login", user_id=user.id, email=user.email)
logger.error("payment_failed", error=str(e), user_id=user.id, amount=amount)
```

---

## Git Hooks (Pre-commit)

### Configuración

```bash
# Instalar pre-commit
pip install pre-commit
# o
npm install -D pre-commit

# Instalar hooks
pre-commit install
```

### Configuración `.pre-commit-config.yaml`

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict

  - repo: https://github.com/psf/black
    rev: 23.12.0
    hooks:
      - id: black
        language_version: python3.11

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.15
    hooks:
      - id: ruff
        args: [--fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-requests, types-redis]

  - repo: https://github.com/pre-commit/mirrors-prettier
    rev: v3.0.0
    hooks:
      - id: prettier
        types: [javascript, typescript, json, yaml, markdown]

  - repo: local
    hooks:
      - id: pytest-check
        name: pytest-check
        entry: pytest --tb=short -q
        language: system
        pass_filenames: false
        stages: [pre-push]
```

---

## Troubleshooting Común

### Puerto en uso
```bash
# Ver qué usa el puerto
lsof -i :3000
lsof -i :8000

# Matar proceso
kill -9 <PID>

# Cambiar puertos en docker-compose.yml
ports:
  - "3001:3000"
  - "8001:8000"
```

### Permisos Docker (Linux)
```bash
# Agregar usuario a grupo docker
sudo usermod -aG docker $USER
newgrp docker
```

### Base de datos no inicia
```bash
# Ver logs
docker-compose logs postgres

# Recrear volumen
docker-compose down -v
docker-compose up -d postgres
# Esperar healthy
docker-compose up -d
```

### Frontend no compila
```bash
# Limpiar cache
docker-compose exec frontend rm -rf node_modules package-lock.json
docker-compose exec frontend npm install
docker-compose restart frontend
```

### Migraciones fallan
```bash
# Ver estado
docker-compose exec backend alembic current

# Ver historial
docker-compose exec backend alembic history --verbose

# Reset (CUIDADO - borra datos)
docker-compose exec backend alembic downgrade base
docker-compose exec backend alembic upgrade head
```

---

## Recursos Adicionales

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [React Docs](https://react.dev/)
- [Tailwind CSS](https://tailwindcss.com/)
- [Vite](https://vitejs.dev/)
- [Storybook](https://storybook.js.org/)
- [Pytest](https://docs.pytest.org/)
- [Vitest](https://vitest.dev/)
- [Docker Compose](https://docs.docker.com/compose/)