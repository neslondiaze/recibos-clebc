# Runbook: Despliegue

Procedimientos para desplegar el sistema CLEBC en diferentes entornos.

## Información General

| Entorno | URL Frontend | URL API | Kubernetes Context |
|---------|--------------|---------|-------------------|
| **Development** | http://localhost:3000 | http://localhost:8000 | `docker-desktop` |
| **Staging** | https://staging.recibos.clebc.cl | https://api-staging.recibos.clebc.cl | `arn:aws:eks:us-east-1:xxx:cluster/clebc-staging` |
| **Production** | https://recibos.clebc.cl | https://api.recibos.clebc.cl | `arn:aws:eks:us-east-1:xxx:cluster/clebc-prod` |

---

## Despliegue Local (Desarrollo)

### Prerrequisitos
- Docker 24+ y Docker Compose 2.24+
- 8 GB RAM disponibles
- Puertos 3000, 8000, 5432, 6379 libres

### Pasos

```bash
# 1. Clonar y configurar
git clone https://github.com/CLEBC/recibos-clebc.git
cd recibos-clebc
cp .env.example .env
# Editar .env con valores de desarrollo

# 2. Levantar servicios
docker-compose up -d

# 3. Verificar
docker-compose ps
# Deberían estar: frontend, backend, postgres, redis, nginx

# 4. Inicializar BD (primera vez)
docker-compose exec backend python -m scripts.init_db

# 5. Acceder
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
# Storybook: http://localhost:6006
```

### Comandos Útiles

```bash
# Ver logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Reiniciar servicio
docker-compose restart backend

# Rebuild tras cambios en Dockerfile
docker-compose build --no-cache backend
docker-compose up -d backend

# Ejecutar tests
docker-compose exec backend pytest -v
docker-compose exec frontend npm test

# Shell en contenedor
docker-compose exec backend bash
docker-compose exec frontend sh

# Backup local
docker-compose exec postgres pg_dump -U clebc_user recibos_clebc | gzip > backup_$(date +%F).sql.gz
```

---

## Despliegue Staging (Automático)

### Trigger
- Push a rama `develop`
- Pipeline: `deploy-staging` en GitHub Actions

### Proceso Automático

```mermaid
flowchart TD
    A[Push to develop] --> B[GitHub Actions: lint-test]
    B --> C[GitHub Actions: security]
    C --> D[GitHub Actions: build images]
    D --> E[Push a GHCR]
    E --> F[Deploy Staging via ArgoCD]
    F --> G[Update image tags en kustomize]
    G --> H[kubectl apply -k overlays/staging]
    H --> I[Rollout deployments]
    I --> J[Smoke tests]
    J --> K{¿Tests pasan?}
    K -- Sí --> L[✅ Deploy exitoso]
    K -- No --> M[🔴 Rollback automático]
    M --> N[Alert Slack + PagerDuty]
```

### Verificación Manual (si necesario)

```bash
# Configurar kubectl
aws eks update-kubeconfig --name clebc-staging --region us-east-1

# Ver estado
kubectl get pods -n clebc-staging
kubectl get deployments -n clebc-staging

# Ver rollout
kubectl rollout status deployment/backend -n clebc-staging --timeout=300s
kubectl rollout status deployment/frontend -n clebc-staging --timeout=300s

# Ver logs
kubectl logs -n clebc-staging -l app=backend --tail=100 -f
kubectl logs -n clebc-staging -l app=frontend --tail=100 -f

# Health checks
curl -f https://staging.recibos.clebc.cl/health
curl -f https://api-staging.recibos.clebc.cl/health
curl -f https://api-staging.recibos.clebc.cl/docs
```

---

## Despliegue Producción (Release)

### Trigger
- Publicación de Release en GitHub (tag `v*`)
- Pipeline: `deploy-production` en GitHub Actions

### Requisitos Previos

- [ ] Release notes completadas
- [ ] CHANGELOG.md actualizado
- [ ] Migraciones BD revisadas y testeadas en staging
- [ ] Aprobación de Tech Lead / Product Owner
- [ ] Ventana de mantenimiento comunicada (si breaking changes)

### Proceso (Blue/Green via ArgoCD)

```mermaid
flowchart TD
    A[Release published v1.2.3] --> B[GitHub Actions: deploy-production]
    B --> C[ArgoCD: Update image tags]
    C --> D[ArgoCD: Sync application]
    D --> E[PreSync: DB migrations]
    E --> F[Deploy: Canary 10%]
    F --> G{Health checks OK?}
    G -- Sí --> H[Promote: 50%]
    H --> I{Health checks OK?}
    I -- Sí --> J[Promote: 100%]
    J --> K[PostSync: Cache warmup]
    K --> L[Smoke tests E2E]
    L --> M{¿Tests pasan?}
    M -- Sí --> N[✅ Deploy completado]
    M -- No --> O[🔴 Rollback automático]
    O --> P[Alert: Slack + PagerDuty + Email]
    G -- No --> O
    I -- No --> O
```

### Verificación Post-Deploy

```bash
# 1. Health checks básicos
curl -f https://recibos.clebc.cl/health
curl -f https://api.recibos.clebc.cl/health

# 2. Verificar versión
curl -s https://api.recibos.clebc.cl/version
# {"version": "1.2.3", "commit": "abc123", "build_date": "2025-01-15T10:30:00Z"}

# 3. Smoke tests críticos
# Login
curl -X POST https://api.recibos.clebc.cl/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@clebc.cl","password":"***"}'

# Listar empleados
curl -H "Authorization: Bearer <token>" \
  https://api.recibos.clebc.cl/api/v1/employees?size=1

# 4. Verificar métricas
# Grafana: CLEBC - System Overview
# Ver: Request rate, Latency P95, Error rate

# 5. Verificar logs
kubectl logs -n clebc-prod -l app=backend --since=10m | grep -i error
```

---

## Rollback

### Automático (Pipeline)
Si smoke tests fallan → Rollback automático a versión anterior.

### Manual (Emergencia)

```bash
# Opción 1: ArgoCD Rollback (recomendado)
argocd app rollback clebc-prod <REVISION_NUMBER>

# Ver revisiones
argocd app history clebc-prod

# Opción 2: Kubernetes Rollback
kubectl rollout undo deployment/backend -n clebc-prod
kubectl rollout undo deployment/frontend -n clebc-prod

# Verificar rollback
kubectl rollout status deployment/backend -n clebc-prod
kubectl rollout status deployment/frontend -n clebc-prod

# Opción 3: Re-deploy tag anterior
argocd app set clebc-prod --parameter backend.image.tag=v1.2.2
argocd app set clebc-prod --parameter frontend.image.tag=v1.2.2
argocd app sync clebc-prod --prune
```

### Rollback de Base de Datos (Si migración falla)

```bash
# 1. Identificar migración problemática
docker-compose exec backend alembic current
# o en K8s
kubectl exec -n clebc-prod deploy/backend -- alembic current

# 2. Downgrade
kubectl exec -n clebc-prod deploy/backend -- alembic downgrade -1

# 3. Verificar
kubectl exec -n clebc-prod deploy/backend -- alembic current

# 4. Si hay corrupción de datos → Restore desde backup (ver runbook restore.md)
```

---

## Migraciones de Base de Datos

### En Pipeline (Automático)

```yaml
# ArgoCD PreSync Hook
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: clebc-prod
spec:
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
    - CreateNamespace=true
    - PrunePropagationPolicy=foreground
  hooks:
  - name: run-migrations
    kind: Job
    hook: PreSync
    manifest: |
      apiVersion: batch/v1
      kind: Job
      metadata:
        name: db-migrations-{{ .Release.Name }}
        annotations:
          argocd.argoproj.io/hook: PreSync
          argocd.argoproj.io/hook-delete-policy: HookSucceeded
      spec:
        template:
          spec:
            restartPolicy: OnFailure
            containers:
            - name: migrate
              image: ghcr.io/clebc/recibos-backend:{{ .Values.image.tag }}
              command: ["alembic", "upgrade", "head"]
              envFrom:
              - secretRef:
                  name: backend-secrets
```

### Manual (Si Falla)

```bash
# Ver estado
kubectl exec -n clebc-prod deploy/backend -- alembic current

# Ver migraciones pendientes
kubectl exec -n clebc-prod deploy/backend -- alembic heads

# Aplicar manualmente
kubectl exec -n clebc-prod deploy/backend -- alembic upgrade head

# Si error: ver logs
kubectl logs -n clebc-prod job/db-migrations-xxx
```

---

## Checklist Pre-Deploy

### Desarrollo → Staging
- [ ] Tests unitarios pasan (cobertura > 80%)
- [ ] Tests de integración pasan
- [ ] Linting sin errores
- [ ] Security scan sin vulnerabilidades CRITICAL/HIGH
- [ ] Storybook build exitoso
- [ ] Docker build sin errores
- [ ] Migraciones probadas en staging

### Staging → Producción
- [ ] Deploy staging exitoso
- [ ] Smoke tests staging pasan
- [ ] Pruebas QA firmadas
- [ ] Performance tests (k6) pasan
- [ ] Migraciones BD validadas
- [ ] Release notes aprobadas
- [ ] Ventana de mantenimiento confirmada
- [ ] Rollback plan documentado
- [ ] Equipo de guardia notificado

---

## Post-Deploy Monitoring

### Primeras 2 Horas (Críticas)

| Métrica | Umbral Alerta | Acción |
|---------|---------------|--------|
| Error rate 5xx | > 1% | Investigar logs, considerar rollback |
| Latency P95 | > 2s | Verificar DB, escalar pods |
| CPU/Memory | > 85% | HPA debería escalar, verificar |
| Queue depth | > 1000 | Escalar workers, investigar jobs lentos |
| DB connections | > 80% | Verificar PgBouncer, leaks |

### Primeras 24 Horas

- [ ] Monitorear dashboards cada 30 min
- [ ] Revisar logs de errores cada hora
- [ ] Verificar métricas de negocio (recibos generados, logins)
- [ ] Confirmar backups nocturnos exitosos
- [ ] Verificar alertas PagerDuty/Slack

---

## Contactos de Emergencia

| Rol | Nombre | Slack | Teléfono | Disponibilidad |
|-----|--------|-------|----------|----------------|
| Tech Lead | Juan Pérez | @juan.perez | +56 9 XXXX XXXX | 24/7 rotativo |
| DevOps | María González | @maria.gonzalez | +56 9 XXXX XXXX | 24/7 rotativo |
| DBA | Carlos López | @carlos.lopez | +56 9 XXXX XXXX | Horario extendido |
| Product Owner | Ana Martínez | @ana.martinez | +56 9 XXXX XXXX | Horario laboral |

### Escalamiento

```
Nivel 1 (0-15 min): Dev de guardia + DevOps de guardia
    ↓ No resuelto
Nivel 2 (15-30 min): Tech Lead + DBA
    ↓ No resuelto
Nivel 3 (30-60 min): CTO + Vendor Support (AWS/GCP)
    ↓ No resuelto
Nivel 4 (> 60 min): Crisis Management Team
```