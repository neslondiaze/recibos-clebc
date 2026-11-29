# Guía de Operaciones (Ops) - Sistema de Recibos CLEBC

## Índice
1. [Introducción](#introducción)
2. [Arquitectura del Sistema](#arquitectura-del-sistema)
3. [Despliegue (Deploy)](#despliegue-deploy)
4. [Monitoreo y Alertas](#monitoreo-y-alertas)
5. [Backup y Restauración](#backup-y-restauración)
6. [Escalado (Scaling)](#escalado-scaling)
7. [Respuesta a Incidentes](#respuesta-a-incidentes)
8. [Mantenimiento Rutinario](#mantenimiento-rutinario)
9. [Accesos y Credenciales](#accesos-y-credenciales)
10. [Runbooks de Referencia Rápida](#runbooks-de-referencia-rápida)

---

## Introducción

Esta guía cubre las operaciones diarias, de emergencia y de mantenimiento del Sistema de Recibos CLEBC en **producción**.

### Entornos

| Entorno | URL Frontend | URL API | Propósito |
|---------|--------------|---------|-----------|
| **Producción** | https://recibos.clebc.cl | https://api.recibos.clebc.cl | Tráfico real usuarios |
| **Staging** | https://staging.recibos.clebc.cl | https://api-staging.recibos.clebc.cl | QA, testing pre-prod |
| **Desarrollo** | localhost:3000 | localhost:8000 | Desarrollo local |

### Stack Tecnológico

```
┌─────────────────────────────────────────────────────────────┐
│                        USUARIOS                             │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTPS (443)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  NGINX (Reverse Proxy + SSL Termination)                    │
│  - Rate limiting, WAF básico, Compresión, Cache estáticos   │
└─────────────────────────┬───────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
┌─────────────────┐ ┌─────────────┐ ┌─────────────┐
│   FRONTEND      │ │  BACKEND    │ │  CERTBOT    │
│   (React+Nginx) │ │  (FastAPI)  │ │  (Let's     │
│   Puerto 5173   │ │  Puerto 8000│ │   Encrypt)  │
└────────┬────────┘ └──────┬──────┘ └──────┬──────┘
         │                 │               │
         │        ┌────────┴────────┐      │
         │        ▼               ▼      │
         │  ┌─────────┐       ┌─────────┐ │
         └─►│  REDIS  │       │  SQLITE │ │
            │ (Cache, │       │  (DB)   │ │
            │  Rate   │       │ /data/  │ │
            │  Limit) │       │ recibos │ │
            └─────────┘       └─────────┘ │
                                          │
                    ┌─────────────────────┘
                    ▼
            ┌───────────────┐
            │  MONITORING   │
            │  (Prometheus, │
            │   Grafana,    │
            │   Alertmanager)│
            └───────────────┘
```

### Servicios Docker Compose (Producción)

| Servicio | Imagen | Puertos | Volúmenes | Health Check |
|----------|--------|---------|-----------|--------------|
| `nginx` | Custom (Dockerfile) | 80, 443 | SSL certs, certbot | `/health` |
| `frontend` | Custom (Dockerfile) | 5173 (interno) | - | `/health` |
| `backend` | Custom (Dockerfile) | 8000 (interno) | `/data`, `/app/storage` | `/health` |
| `redis` | redis:7-alpine | 6379 (interno) | `redis_data` | `redis-cli ping` |
| `backup` | alpine:3.20 | - | `db_data`, `/backups` | - |
| `certbot` | certbot/certbot:v2.10 | - | `certbot_etc`, `certbot_www` | - |
| `prometheus` | prom/prometheus:v2.54 | 9090 | `prometheus_data` | `/-/healthy` |
| `alertmanager` | prom/alertmanager:v0.27 | 9093 | `alertmanager_data` | `/-/healthy` |
| `grafana` | grafana/grafana:10.2 | 3000 | `grafana_data` | `/api/health` |
| `node-exporter` | prom/node-exporter:v1.7 | 9100 | `/host` | `/metrics` |
| `cadvisor` | gcr.io/cadvisor:v0.49 | 8080 | Docker sockets | `/healthz` |

---

## Despliegue (Deploy)

### Pre-requisitos

- [ ] Servidor con Docker 24+ y Docker Compose 2.24+
- [ ] 8 GB RAM mínimo (16 GB recomendado)
- [ ] 50 GB disco libre (BD + backups + logs + imágenes)
- [ ] Puertos abiertos: **22 (SSH), 80 (HTTP), 443 (HTTPS), 3000 (Grafana), 9090 (Prometheus), 9093 (Alertmanager)**
- [ ] DNS: `A record` apuntando a IP pública del servidor
- [ ] `.env.production` configurado con valores reales
- [ ] Volúmenes persistentes: `/data/backups`, `/data/redis` (o Docker volumes)

### Archivo `.env.production` (Valores Requeridos)

```bash
# === SEGURIDAD (OBLIGATORIO) ===
SECRET_KEY=tu-clave-secreta-super-larga-minimo-32-caracteres-aqui
ENCRYPTION_KEY=otra-clave-32-chars-para-encriptacion-datos-sensibles
JWT_SECRET_KEY=jwt-secret-diferente-tambien-32-chars-minimo

# === DOMINIO Y SSL ===
DOMAIN=recibos.clebc.gob.ve
CERTBOT_EMAIL=admin@recibos.clebc.gob.ve
CERTBOT_STAGING=false

# === BASE DE DATOS ===
DATABASE_URL=sqlite:////data/recibos.db

# === REDIS ===
REDIS_URL=redis://redis:6379/0

# === SMTP (NOTIFICACIONES) ===
SMTP_HOST=smtp.clebc.cl
SMTP_PORT=587
SMTP_USER=notificaciones@clebc.cl
SMTP_PASSWORD=password-smtp-seguro
SMTP_TLS=true
NOTIFICATION_FROM_EMAIL=noreply@recibos.clebc.cl

# === SLACK (ALERTAS) ===
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXX/XXX/XXX
SLACK_ALERT_CHANNEL=#clebc-alerts

# === GRAFANA ===
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=password-super-seguro-cambiar

# === OPCIONALES ===
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
BACKUP_RETENTION_DAYS=30
```

> ⚠️ **Permisos**: `chmod 600 .env.production` y **NUNCA commitear a Git**

### Checklist Pre-Deploy Automatizado

Ejecutar: `./scripts/deploy-checklist.sh`

```bash
#!/bin/bash
# Verifica: .env.production existe, DNS resuelve, puertos abiertos, 
# espacio disco, Docker daemon, versión compose, secrets length
```

### Pasos de Deploy

```bash
# 1. Clonar / Actualizar código
git pull origin main  # O tag de release: git checkout v1.2.3

# 2. Validar checklist
./scripts/deploy-checklist.sh
# Debe salir: "✅ All checks passed"

# 3. Build imágenes (sin cache para asegurar latest)
docker compose -f docker-compose.prod.yml build --no-cache

# 4. Deploy stack completo (app + monitoring)
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d

# 5. Verificar que todos los contenedores están "healthy"
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml ps
# Esperar ~60-120 segundos para health checks

# 6. Configurar SSL (primera vez o renovación)
./scripts/setup-ssl.sh
# Verifica: Certificado válido, HTTPS funciona, Grade A+ en SSL Labs

# 7. Health checks finales
curl -f https://recibos.clebc.cl/health
curl -f https://api.recibos.clebc.cl/health
curl -f https://api.recibos.clebc.cl/api/v1/health
curl -f https://recibos.clebc.cl/metrics  # Prometheus metrics endpoint
```

### Verificación Post-Deploy (Primeros 30 min)

| Check | Comando | Esperado |
|-------|---------|----------|
| **Frontend** | `curl -sf https://recibos.clebc.cl/health` | `{"status":"healthy"}` |
| **Backend API** | `curl -sf https://api.recibos.clebc.cl/health` | `{"status":"healthy"}` |
| **API Docs** | `curl -sf https://api.recibos.clebc.cl/docs` | HTML Swagger UI |
| **SSL Grade** | https://www.ssllabs.com/ssltest/analyze.html?d=recibos.clebc.cl | **A+** |
| **Grafana** | https://recibos.clebc.cl:3000 | Login admin OK, dashboards cargan |
| **Prometheus** | https://recibos.clebc.cl:9090 | Targets UP (backend, frontend, nginx, redis, node-exporter) |
| **Alertmanager** | https://recibos.clebc.cl:9093 | Sin alertas firing |
| **Backup test** | `./scripts/backup-cron.sh` | Backup creado en `/backups`, comprimido, verificado |

### Rollback de Emergencia

```bash
# Si deploy falla y health checks no pasan en 10 min:

# 1. Parar stack nuevo
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml down

# 2. Restaurar imágenes anteriores (tags previos)
# docker images | grep recibos  # Identificar tag anterior
docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d

# 3. Verificar health checks
curl -f https://recibos.clebc.cl/health

# 4. Notificar en #clebc-alerts: "ROLLBACK completado, investigando causa"
```

---

## Monitoreo y Alertas

### Dashboards Grafana (Acceso: https://recibos.clebc.cl:3000)

| Dashboard | Qué Monitorea | Paneles Clave |
|-----------|---------------|---------------|
| **CLEBC - System Overview** | Salud general | Request rate, Error rate, Latency P95/P99, Up/Down |
| **CLEBC - Application** | Backend/Frontend | RPS por endpoint, 5xx rate, Queue depth, Active users |
| **CLEBC - Infrastructure** | Nodos, Contenedores | CPU/Mem/Disco/Red por contenedor, Docker stats |
| **CLEBC - Database** | SQLite/Redis | Conexiones, Query latency, Cache hit ratio, Backup status |
| **CLEBC - Business** | Métricas negocio | Recibos generados/día, Logins, Cargas, Errores validación |

### Alertas Críticas (Alertmanager → Slack #clebc-alerts / PagerDuty)

| Alerta | Severidad | Condición | Acción Inmediata |
|--------|-----------|-----------|------------------|
| `ServiceDown` | **CRITICAL** | Health check falla 3x | Verificar contenedor, logs, reiniciar |
| `HighErrorRate` | **CRITICAL** | 5xx > 5% por 5 min | Ver logs backend, rollback si deploy reciente |
| `HighLatency` | **WARNING** | P95 > 2s por 10 min | Ver DB, Redis, escalar backend |
| `SSLExpiringSoon` | **WARNING** | Certificado < 30 días | Ejecutar `./scripts/setup-ssl.sh` |
| `BackupFailed` | **CRITICAL** | Backup cron falla | Ver logs backup, espacio disco, ejecutar manual |
| `DiskSpaceCritical` | **CRITICAL** | Disco > 90% | Limpiar logs, backups antiguos, escalar volumen |
| `DatabaseConnectionHigh` | **WARNING** | Conexiones > 80% max | Ver PgBouncer (si aplica), leaks en app |
| `RedisMemoryHigh` | **WARNING** | Memoria > 85% | Ver keys, TTL, escalar Redis |

### Consultas Prometheus Útiles

```promql
# Request rate (req/s)
sum(rate(http_requests_total[5m])) by (handler, status)

# Error rate 5xx
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))

# Latency P95
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, handler))

# Queue depth (Celery)
celery_queue_length

# Contenedores arriba
count(container_memory_usage_bytes) by (name)

# Disco uso %
(node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} ) * 100
```

### Logs Centralizados

```bash
# Ver logs backend (últimos 100 líneas)
docker compose -f docker-compose.prod.yml logs --tail=100 -f backend

# Ver logs nginx
docker compose -f docker-compose.prod.yml logs --tail=100 -f nginx

# Buscar errores en logs (últimas 2h)
docker compose -f docker-compose.prod.yml logs --since=2h backend | grep -i "error\|exception\|traceback"

# Logs de backup
docker compose -f docker-compose.prod.yml logs backup
```

---

## Backup y Restauración

### Estrategia de Backup

| Qué | Cómo | Cuándo | Retención | Dónde |
|-----|------|--------|-----------|-------|
| **SQLite DB** | `sqlite3 .dump` + gzip | Diario 02:00 (cron en contenedor `backup`) | 30 días | `/backups` (volumen host) |
| **Redis** | RDB snapshot + AOF | Automático Redis (config save) | 14 días | Volumen `redis_data` |
| **Archivos recibos** | S3/MinIO Versioning | Continuo | 7 años (legal) | MinIO/S3 bucket |
| **Config/Secrets** | GitOps (repo) + .env.production | Continuo | Infinito | Git + servidor |
| **Volúmenes Docker** | `docker commit` / snapshot VM | Semanal manual | 4 semanas | Storage proveedor |

### Backup Automático (Contenedor `backup`)

```bash
# Verificar que está corriendo
docker compose -f docker-compose.prod.yml ps backup
# Debe mostrar: "Up (healthy)"

# Ver logs última ejecución
docker compose -f docker-compose.prod.yml logs backup --tail=50

# Ejecutar backup MANUAL ahora
docker compose -f docker-compose.prod.yml exec backup /backup.sh

# Ver backups existentes
ls -lh /backups/  # En host
# o
docker compose -f docker-compose.prod.yml exec backup ls -lh /backups/
```

### Restauración (Point-in-Time)

**Desde backup SQLite**:

```bash
# 1. Identificar backup a restaurar
ls -lh /backups/backup_*.sql.gz

# 2. Detener backend (evitar writes durante restore)
docker compose -f docker-compose.prod.yml stop backend

# 3. Restaurar
gunzip -c /backups/backup_20250115_020000.sql.gz | sqlite3 /data/recibos.db

# 4. Verificar integridad
sqlite3 /data/recibos.db "PRAGMA integrity_check;"
sqlite3 /data/recibos.db "SELECT count(*) FROM hr.employees;"

# 5. Reiniciar backend
docker compose -f docker-compose.prod.yml start backend

# 6. Health check
curl -f https://api.recibos.clebc.cl/health
```

**Restauración completa (Desastre)**:
Ver `docs/runbooks/restore.md` - Sección "Restauración Completa (Desastre Total)"

### Verificación de Backups (Mensual - Obligatorio)

```bash
# 1. Crear instancia temporal de prueba
# 2. Restaurar último backup
# 3. Verificar:
#    - Row counts tablas críticas (employees, periods, receipts)
#    - Checksums verification_hash en receipts
#    - Tamaño BD coherente
# 4. Documentar resultado en runbook/confluence
# 5. Limpiar instancia prueba
```

---

## Escalado (Scaling)

### Escalado Horizontal Automático (HPA/KEDA)

**Backend API** (HPA - CPU/Memory/RPS):
```bash
# Ver estado
kubectl get hpa -n clebc-prod  # Si K8s
# En Docker Compose: manual
docker compose -f docker-compose.prod.yml up -d --scale backend=6
```

**Workers Celery** (KEDA - Queue depth):
```bash
# Escalar manualmente si KEDA no responde
docker compose -f docker-compose.prod.yml up -d --scale celery-worker-payroll=5
docker compose -f docker-compose.prod.yml up -d --scale celery-worker-email=3
```

### Escalado Vertical (Requiere Rebuild/Restart)

| Comando | Acción |
|---------|--------|
| `docker compose up -d --no-deps --scale backend=1` | Recrea 1 réplica con nuevos límites |
| Editar `docker-compose.prod.yml` → `deploy.resources.limits.memory: 2G` | Aumentar memoria |
| Editar `docker-compose.prod.yml` → `deploy.resources.limits.cpus: '2.0'` | Aumentar CPU |

### Escalado de Emergencia (Script)

```bash
# ./scripts/emergency-scale.sh scale-up
# ./scripts/emergency-scale.sh scale-down
# ./scripts/emergency-scale.sh status
```

Ver `docs/runbooks/scaling.md` para detalles completos.

---

## Respuesta a Incidentes

### Clasificación de Severidad

| Nivel | Nombre | SLA Respuesta | SLA Resolución | Ejemplos |
|-------|--------|---------------|----------------|----------|
| **SEV-1** | Crítico | **5 min** | **1 hora** | Servicio caído, pérdida datos, brecha seguridad |
| **SEV-2** | Mayor | **15 min** | **4 horas** | Funcionalidad crítica degradada (login, recibos) |
| **SEV-3** | Menor | **1 hora** | **24 horas** | Funcionalidad no crítica (reportes, UI bugs) |
| **SEV-4** | Bajo | **1 día** | Próximo sprint | Mejoras, bugs cosméticos |

### Flujo de Respuesta

```
1. ALERTA (PagerDuty/Grafana/Usuario)
   ↓
2. IC (Incident Commander) asume mando
   ↓
3. CREAR WAR ROOM: Slack #incident-SEV-X-{timestamp}
   ↓
4. ASIGNAR ROLES: Tech Lead, DBA, Comms, Scribe
   ↓
5. DIAGNÓSTICO INICIAL (5 min SEV-1, 15 min SEV-2)
   ↓
6. MITIGACIÓN → VALIDACIÓN → RESOLUCIÓN
   ↓
7. COMUNICAR → CERRAR WAR ROOM → POST-MORTEM (48h)
```

### Playbooks Rápidos (Ver `docs/runbooks/incident-response.md`)

| Incidente | Comando Rápido |
|-----------|----------------|
| **BD caída** | `aws rds promote-read-replica --db-instance-identifier clebc-postgres-replica` |
| **API 5xx > 5%** | `kubectl rollout undo deployment/backend -n clebc-prod` |
| **Redis down** | `aws elasticache modify-replication-group --primary-cluster-id replica-001` |
| **Latencia alta** | `kubectl scale deployment backend --replicas=15` + revisar queries lentas |
| **Fuga datos** | `revoke_all_sessions()` + rotar JWT_SECRET + bloquear IP en WAF |

### Contactos de Escalamiento

```
NIVEL 1 (0-15 min): On-Call Engineer + DevOps On-Call
    Slack: #on-call | PagerDuty: clebc-oncall

NIVEL 2 (15-30 min): Tech Lead + DBA
    Tech Lead: @juan.perez (+56 9 XXXX XXXX)
    DBA: @carlos.lopez (+56 9 XXXX XXXX)

NIVEL 3 (30-60 min): Engineering Manager + Security
    EM: @ana.martinez (+56 9 XXXX XXXX)
    Security: @security-lead (+56 9 XXXX XXXX)

NIVEL 4 (> 60 min): CTO + Legal + PR
    CTO: @cto-name
    Legal: legal@clebc.cl
    PR: communications@clebc.cl
```

---

## Mantenimiento Rutinario

### Diario (Automatizado)

- [ ] Backup BD 02:00 (contenedor `backup`)
- [ ] Renovación SSL certbot (cron 03:00 en nginx)
- [ ] Limpieza logs Docker (json-file max-size 10m, max-file 5)
- [ ] Métricas Prometheus retention 30d

### Semanal (Manual - Lunes)

- [ ] **Verificar backups**: `ls -lh /backups/` + test restore mensual
- [ ] **Revisar alertas**: Grafana → Alerting → Silenced/Resolved
- [ ] **Revisar logs errores**: `docker compose logs --since=7d backend | grep -i error | wc -l`
- [ ] **Verificar SSL**: https://www.ssllabs.com/ssltest/analyze.html?d=recibos.clebc.cl
- [ ] **Actualizar imágenes base**: `docker pull redis:7-alpine prom/prometheus:v2.54.1 grafana/grafana:10.2.2` + rebuild

### Mensual (Manual - Primer lunes)

- [ ] **Test restore completo** (ver runbook backup.md)
- [ ] **Revisar capacidad**: Disco, CPU, Memoria tendencias 30d
- [ ] **Rotar secrets** (JWT, ENCRYPTION_KEY si política lo requiere)
- [ ] **Actualizar dependencias**: `docker compose build --no-cache` + deploy staging + tests
- [ ] **Revisar runbooks**: Actualizar contactos, IPs, procedimientos

### Trimestral

- [ ] **Penetration test** / Security scan
- [ ] **Disaster recovery drill** (failover a región DR)
- [ ] **Revisión arquitectura** (capacity planning, cost optimization)
- [ ] **Actualizar documentaciones** (runbooks, guides, diagramas)

---

## Accesos y Credenciales

### Dónde Están los Secretos

| Secreto | Ubicación | Cómo Acceder |
|---------|-----------|--------------|
| `SECRET_KEY`, `JWT_SECRET`, `ENCRYPTION_KEY` | `.env.production` (servidor prod) | `cat .env.production | grep SECRET` |
| `SMTP_PASSWORD` | `.env.production` | Idem |
| `SLACK_WEBHOOK_URL` | `.env.production` | Idem |
| `GRAFANA_ADMIN_PASSWORD` | `.env.production` | Idem |
| `DATABASE_URL` | `.env.production` | Idem |
| Certificados SSL | `/etc/letsencrypt/live/$DOMAIN/` | `sudo ls /etc/letsencrypt/live/` |
| SSH Keys | `~/.ssh/` (usuario deploy) | `ssh -i key deploy@server` |
| AWS Credentials | `~/.aws/credentials` / IAM Role | `aws configure list` |

### Rotación de Credenciales

| Credencial | Frecuencia | Proceso |
|------------|------------|---------|
| `SECRET_KEY` / `JWT_SECRET` | 90 días / post-incidente | 1. Generar nuevo `openssl rand -hex 32` 2. Actualizar `.env.production` 3. `docker compose restart backend` 4. Invalidar sesiones usuarios |
| `SMTP_PASSWORD` | 90 días | Coordinar con IT correo → Actualizar `.env.production` → Restart backend |
| `GRAFANA_ADMIN_PASSWORD` | 180 días | Grafana UI → Admin → Change password |
| SSL Certificates | 90 días (auto Let's Encrypt) | Automático via certbot cron. Verificar: `./scripts/setup-ssl.sh` |

> ⚠️ **NUNCA** commitear secrets a Git. Usar `.env.production` solo en servidor.

---

## Runbooks de Referencia Rápida

### Archivos en `docs/runbooks/`

| Runbook | Qué Cubre | Cuándo Usar |
|---------|-----------|-------------|
| `deploy.md` | Deploy, rollback, migraciones, checklist | Deploy release, rollback emergencia |
| `backup.md` | Backup strategy, pgBackRest, Velero, testing | Configurar backup, test restore, DR |
| `restore.md` | PITR, tabla específica, desastre total, DR failover | Restaurar datos, recuperación desastre |
| `scaling.md` | HPA, KEDA, Cluster Autoscaler, VPA, DB/Redis scaling | Escalar por carga, planificación capacidad |
| `incident-response.md` | Severidad, roles, playbooks INC-001 a 006, post-mortem | Durante incidente, post-mortem |

### Comandos de Emergencia (Cheatsheet)

```bash
# === DOCKER COMPOSE ===
docker compose -f docker-compose.prod.yml ps                    # Estado servicios
docker compose -f docker-compose.prod.yml logs -f backend       # Logs backend
docker compose -f docker-compose.prod.yml restart backend       # Reiniciar backend
docker compose -f docker-compose.prod.yml up -d --scale backend=6  # Escalar backend
docker compose -f docker-compose.prod.yml down                  # Parar todo (CUIDADO)

# === SSL ===
./scripts/setup-ssl.sh                                          # Setup/renovar SSL
openssl x509 -in /etc/letsencrypt/live/$DOMAIN/fullchain.pem -text -noout  # Ver cert

# === BACKUP ===
./scripts/backup-cron.sh                                        # Backup manual
docker compose -f docker-compose.prod.yml exec backup /backup.sh  # Backup en contenedor
ls -lh /backups/                                                # Listar backups

# === MONITOREO ===
curl -sf https://recibos.clebc.cl/health                        # Health frontend
curl -sf https://api.recibos.clebc.cl/health                    # Health backend
curl -sf https://api.recibos.clebc.cl/api/v1/health             # Health API v1
curl -sf https://recibos.clebc.cl/metrics                       # Métricas Prometheus

# === BASE DE DATOS ===
sqlite3 /data/recibos.db ".tables"                              # Ver tablas
sqlite3 /data/recibos.db "SELECT count(*) FROM hr.employees;"   # Contar empleados
sqlite3 /data/recibos.db "PRAGMA integrity_check;"              # Verificar integridad

# === REDIS ===
docker compose -f docker-compose.prod.yml exec redis redis-cli ping
docker compose -f docker-compose.prod.yml exec redis redis-cli INFO memory
docker compose -f docker-compose.prod.yml exec redis redis-cli DBSIZE

# === DISCO ===
df -h /                                                         # Espacio disco root
df -h /backups                                                  # Espacio backups
docker system df                                                # Uso Docker (imágenes, volúmenes, build cache)
docker system prune -f                                          # Limpiar Docker (CUIDADO: borra imágenes no usadas)

# === REDES ===
docker compose -f docker-compose.prod.yml exec nginx nginx -t   # Test config nginx
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload  # Reload nginx
```

---

## Checklist Operacional Diario (Para On-Call)

```
☐ 08:00 - Revisar alertas noche (Grafana/Slack/PagerDuty)
☐ 08:15 - Verificar health checks: frontend, backend, API, métricas
☐ 08:30 - Verificar backup 02:00 completado OK (logs contenedor backup)
☐ 09:00 - Revisar dashboards: System Overview, Application, Business
☐ 12:00 - Check rápido: SSL válido, disco < 80%, memoria Redis < 80%
☐ 17:00 - Revisar logs errores día (grep error backend)
☐ 22:00 - Confirmar backup próximo a iniciar (cron 02:00)
☐ 23:00 - Verificar que no hay deploys programados noche
```

---

*Versión 1.0 - Actualizado: 2025-01-15*
*Próxima revisión: 2025-04-15*

**Mantener esta guía impresa en la sala de guerra (war room) y accesible en repositorio Git.**