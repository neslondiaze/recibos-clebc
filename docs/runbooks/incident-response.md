# Runbook: Respuesta a Incidentes (Incident Response)

Procedimientos estandarizados para detectar, responder y recuperarse de incidentes en el sistema CLEBC.

## Filosofía de Respuesta

| Principio | Descripción |
|-----------|-------------|
| **People First** | Seguridad de personas > Datos > Servicio |
| **Blameless** | Post-mortems sin culpas, enfocados en sistemas |
| **Automation** | Automatizar detección y mitigación donde sea posible |
| **Communication** | Transparencia con stakeholders, usuarios y reguladores |
| **Learning** | Cada incidente genera mejoras documentadas |

---

## Clasificación de Severidad

| Nivel | Nombre | Definición | SLA Respuesta | SLA Resolución | Ejemplos |
|-------|--------|------------|---------------|----------------|----------|
| **SEV-1** | **Crítico** | Servicio completamente caído, pérdida de datos, brecha seguridad | **5 min** | **1 hora** | BD caída, API 100% errores, ransomware, leak PII |
| **SEV-2** | **Mayor** | Funcionalidad crítica degradada, impacto masivo usuarios | **15 min** | **4 horas** | Login falla, recibos no generan, pagos no procesan |
| **SEV-3** | **Menor** | Funcionalidad no crítica degradada, workaround existe | **1 hora** | **24 horas** | Reportes lentos, UI bugs, email notifications fallan |
| **SEV-4** | **Bajo** | Mejora, bug cosmético, deuda técnica | **1 día** | **Sprint próximo** | Typos, colors, performance no crítico |

---

## Estructura de Respuesta

### Roles en Incidente

| Rol | Responsable | Backup | Responsabilidades |
|-----|-------------|--------|-------------------|
| **Incident Commander (IC)** | DevOps Lead / Tech Lead | Senior Dev | Coordinación general, decisiones, comunicación |
| **Tech Lead** | Senior Backend Dev | Senior Frontend Dev | Diagnóstico técnico, fixes, rollback |
| **DBA** | Database Admin | DevOps | BD performance, recovery, queries |
| **Communications** | Product Manager / Tech Lead | Engineering Manager | Stakeholders, users, status page |
| **Scribe** | Rotativo (on-call) | Cualquier dev | Timeline, decisiones, acciones en documento |

### Canales de Comunicación

```mermaid
flowchart LR
    ALERT[Alert: PagerDuty/Datadog] --> IC[Incident Commander]
    IC --> WAR[War Room: Slack #incident-SEV-X]
    IC --> COMM[Communications Lead]
    
    WAR --> TECH[Tech Lead + DBA + Devs]
    WAR --> OBS[Observability: Grafana/Logs]
    
    COMM --> STAKE[Stakeholders: Email/Slack #leadership]
    COMM --> USERS[Users: Status Page + Banner]
    COMM --> REG[Regulators: Email formal si SEV-1 datos]
    
    IC --> EXEC[Executive Brief si > 30 min SEV-1]
```

---

## Flujo de Respuesta

```mermaid
flowchart TD
    A[Alerta Disparada] --> B{Severidad?}
    B -- SEV-1/2 --> C[Page IC + Tech Lead + DBA]
    B -- SEV-3 --> D[Notificar On-Call Slack]
    B -- SEV-4 --> E[Crear Issue GitHub]
    
    C --> F[Crear War Room Slack]
    F --> G[IC Asigna Roles]
    G --> H[Iniciar Timeline Document]
    H --> I[Diagnóstico Inicial 5 min]
    I --> J{¿Causa Identificada?}
    J -- Sí --> K[Aplicar Mitigación]
    J -- No --> L[Escalar: Expertos/Vendors]
    L --> J
    
    K --> M[Validar Fix]
    M --> N{¿Servicio Restaurado?}
    N -- Sí --> O[Comunicar Resolución]
    N -- No --> P[Rollback / Plan B]
    P --> K
    
    O --> Q[Cerrar War Room]
    Q --> R[Programar Post-Mortem 48h]
    R --> S[Actualizar Runbooks/Alertas]
```

---

## Playbooks por Tipo de Incidente

### INC-001: Base de Datos Caída / Inaccesible

**Síntomas**: `pg_isready` falla, conexiones time out, réplica promovida

```bash
# 1. DIAGNÓSTICO (2 min)
# Ver estado RDS
aws rds describe-db-instances --db-instance-identifier clebc-postgres-prod \
  --query 'DBInstances[0].[DBInstanceStatus,Endpoint.Address,AvailabilityZone]'

# Ver réplica
aws rds describe-db-instances --db-instance-identifier clebc-postgres-replica \
  --query 'DBInstances[0].[DBInstanceStatus,ReadReplicaSourceDBInstanceIdentifier]'

# Ver logs recientes
aws rds describe-db-log-files --db-instance-identifier clebc-postgres-prod \
  --query 'DescribeDBLogFiles[?contains(LogFileName, `error`)].LogFileName' --output text

# 2. MITIGACIÓN
# Si primary down pero réplica OK → Promover réplica
aws rds promote-read-replica --db-instance-identifier clebc-postgres-replica

# Actualizar DNS / Connection String
# External Secrets debería auto-detectar si usa mismo secret name
# Verificar
kubectl exec -n clebc-prod deploy/backend -- python -c "
import psycopg2, os
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
print('DB Connection OK')
"

# 3. SI REPLICA TAMBIÉN DOWN → Restore desde backup (ver runbook restore.md)

# 4. COMUNICACIÓN
# Status page: "Investigando problemas de base de datos"
# Banner app: "Algunas funciones pueden estar lentas"
```

### INC-002: API Error Rate Alto (> 5% 5xx)

**Síntomas**: Alert `APIHighErrorRate`, usuarios reportan errores 500

```bash
# 1. DIAGNÓSTICO (3 min)
# Ver logs backend
kubectl logs -n clebc-prod -l app=backend --since=10m | grep -i "error\|exception\|traceback" | head -50

# Ver métricas por endpoint
curl -s "http://prometheus.monitoring:9090/api/v1/query?query=sum by (handler, status) (rate(http_requests_total{namespace='clebc-prod',app='backend',status=~'5..'}[5m]))" | jq .

# Ver deployments recientes
kubectl rollout history deployment/backend -n clebc-prod

# 2. MITIGACIÓN
# Si deploy reciente → Rollback inmediato
kubectl rollout undo deployment/backend -n clebc-prod

# Si OOM kills → Scale up + increase limits
kubectl patch deployment backend -n clebc-prod -p '{"spec":{"template":{"spec":{"containers":[{"name":"api","resources":{"limits":{"memory":"2Gi"}}}]}}}}'
kubectl rollout restart deployment/backend -n clebc-prod

# Si DB connection pool exhausted → Restart PgBouncer
kubectl rollout restart deployment/pgbouncer -n clebc-prod

# Si Redis down → Check Redis (INC-003)

# 3. COMUNICACIÓN
# Status page: "Investigando errores en API"
# Slack #incident: "Rollback deploy v1.2.3 en progreso, ETA 3 min"
```

### INC-003: Redis Inaccesible

**Síntomas**: Cache misses 100%, sessions fallan, rate limiting roto

```bash
# 1. DIAGNÓSTICO (2 min)
redis-cli -h $REDIS_ENDPOINT -a $AUTH PING
# Si timeout → Down

aws elasticache describe-replication-groups --replication-group-id clebc-redis-prod \
  --query 'ReplicationGroups[0].[Status,NodeGroups[0].PrimaryEndpoint.Address,NodeGroups[0].NodeGroupMembers[*].[CurrentRole,Status]]'

# 2. MITIGACIÓN
# Promover réplica
aws elasticache modify-replication-group \
  --replication-group-id clebc-redis-prod \
  --primary-cluster-id clebc-redis-prod-replica-001 \
  --apply-immediately

# Verificar app
kubectl exec -n clebc-prod deploy/backend -- python -c "
import redis, os
r = redis.from_url(os.getenv('REDIS_URL'))
print('Redis OK:', r.ping())
"

# Invalidar sessions si tokens corruptos
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.core.security import revoke_all_sessions
revoke_all_sessions()
"

# 3. COMUNICACIÓN
# "Problemas de cache/sesiones, reconexión automática en progreso"
```

### INC-004: Fuga de Datos / Brecha Seguridad

**Síntomas**: Alerta DLP, reporte externo, logs acceso anómalo

```bash
# 1. CONTENCIÓN INMEDIATA (1 min)
# Revocar tokens comprometidos
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.core.security import revoke_all_sessions
revoke_all_sessions()  # O revoke_user_sessions(user_id)
"

# Rotar secrets comprometidos
# JWT_SECRET, ENCRYPTION_KEY, DB_PASSWORD
NEW_JWT=$(openssl rand -hex 32)
vault kv put secret/clebc/prod/auth jwt_secret=$NEW_JWT
kubectl annotate externalsecret backend-secrets -n clebc-prod force-sync=$(date +%s) --overwrite
kubectl rollout restart deployment/backend -n clebc-prod

# Bloquear IPs sospechosas en WAF
aws wafv2 update-ip-set --name blocked-ips --scope REGIONAL --id xxx --addresses 1.2.3.4/32

# 2. INVESTIGACIÓN (paralelo)
# Audit logs
kubectl exec -n clebc-prod deploy/backend -- psql -c "
SELECT * FROM audit.audit_logs 
WHERE created_at > NOW() - INTERVAL '24 hours'
AND (ip_address = '1.2.3.4' OR user_id = 'compromised-uuid')
ORDER BY created_at DESC;
"

# Verificar acceso a datos sensibles
# receipts, employees, backup_codes

# 3. NOTIFICACIÓN LEGAL (si datos personales expuestos)
# Ley 19.628 Chile - Notificar a afectados y autoridad en 72h
# Preparar reporte para DPO / Legal

# 4. COMUNICACIÓN
# Interno: #security-alerts + Leadership
# Externo: Solo si confirmado impacto usuarios (coordinar con Legal)
```

### INC-005: Degradación Performance (Latency P95 > 2s)

**Síntomas**: Usuarios reportan lentitud, alerta `APIHighLatency`

```bash
# 1. DIAGNÓSTICO (5 min)
# Top queries lentas
kubectl exec -n clebc-prod pgbouncer-0 -- psql -U pgbouncer -c "
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
WHERE mean_exec_time > 1000
ORDER BY mean_exec_time DESC LIMIT 20;
"

# Ver conexiones
kubectl exec -n clebc-prod pgbouncer-0 -- psql -U pgbouncer -c "SHOW POOLS;"

# Ver CPU/Memory pods
kubectl top pods -n clebc-prod -l app=backend --sort-by=memory

# Ver queue workers
curl -s "http://prometheus.monitoring:9090/api/v1/query?query=celery_queue_length" | jq .

# 2. MITIGACIÓN
# Si query lenta → Crear índice / Optimizar query
# CREATE INDEX CONCURRENTLY idx_receipts_emp_period ON payroll.receipts(employee_id, period_id);

# Si pool exhausted → Aumentar PgBouncer
kubectl patch configmap pgbouncer-config -n clebc-prod -p '{"data":{"pgbouncer.ini":"[pgbouncer]\ndefault_pool_size = 200\nmax_db_connections = 500"}}'
kubectl rollout restart deployment/pgbouncer -n clebc-prod

# Si workers backlog → Scale up
kubectl patch scaledobject celery-payroll-scaler -n clebc-prod -p '{"spec":{"minReplicaCount":10}}'

# Si CPU high → Scale up backend
kubectl scale deployment backend -n clebc-prod --replicas=15
```

### INC-006: Carga Masiva Fallida / Recibos No Generados

**Síntomas**: Job `generate_receipts` falla, recibos en estado `draft`

```bash
# 1. DIAGNÓSTICO (3 min)
# Ver logs worker
kubectl logs -n clebc-prod -l app=celery-worker-payroll --since=30m | grep -i "error\|failed\|traceback" | head -30

# Ver job status
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.tasks.payroll import generate_receipts_task
# Ver celery inspect
"

# Ver período estado
psql -h $DB -U $USER -d recibos_clebc -c "
SELECT id, name, status, total_employees, paid_at 
FROM payroll.periods 
WHERE status IN ('validating', 'closed') 
ORDER BY created_at DESC LIMIT 5;
"

# 2. MITIGACIÓN
# Reintentar job fallido
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.tasks.payroll import generate_receipts_task
generate_receipts_task.delay(period_id='uuid', user_id='admin-uuid')
"

# Si error datos → Corregir y re-generar
# Ver upload_errors
psql -c "SELECT * FROM payroll.upload_errors WHERE upload_id = (SELECT id FROM payroll.uploads WHERE period_id = 'uuid' ORDER BY created_at DESC LIMIT 1);"

# Si período bloqueado → Forzar estado
psql -c "UPDATE payroll.periods SET status = 'closed' WHERE id = 'uuid' AND status = 'validating';"

# 3. COMUNICACIÓN
# "Generación de recibos en proceso, notificación cuando listos"
```

---

## Comunicación Durante Incidente

### Plantillas de Mensajes

#### Alerta Inicial (Slack #incident-SEV-X)
```
🚨 INCIDENTE SEV-{1/2/3} DECLARADO
**Componente**: [API / DB / Redis / Workers / Frontend]
**Impacto**: [Descripción breve impacto usuarios]
**IC**: @nombre
**Tech Lead**: @nombre
**War Room**: #incident-SEV-X-{timestamp}
**Status Page**: https://status.clebc.cl/incidents/xxx
```

#### Actualización Periódica (cada 15 min SEV-1, 30 min SEV-2)
```
🔄 UPDATE #{n} - SEV-{1/2} - {Componente}
**Estado**: [Investigando / Mitigando / Validando / Resuelto]
**Causa raíz**: [Si conocida]
**Acción**: [Qué se está haciendo]
**ETA Resolución**: [Tiempo estimado]
**Próximo update**: [Timestamp]
```

#### Resolución
```
✅ INCIDENTE RESUELTO - SEV-{1/2/3}
**Componente**: [Componente]
**Duración**: [X min/horas]
**Causa raíz**: [Resumen técnico]
**Impacto usuarios**: [Números si disponibles]
**Acciones correctivas**: [Lista]
**Post-mortem**: Programado para [fecha] - [enlace doc]
```

### Status Page (Ejemplo: Atlassian Statuspage / Cachet)

```json
{
  "name": "Investigando errores en API",
  "status": "investigating",
  "components": [
    {"id": "api", "status": "degraded_performance"},
    {"id": "portal", "status": "operational"},
    {"id": "admin", "status": "degraded_performance"}
  ],
  "updates": [
    {
      "status": "investigating",
      "body": "Estamos investigando reportes de errores 500 en la API.",
      "created_at": "2025-01-15T14:30:00Z"
    }
  ]
}
```

---

## Post-Mortem (Blameless)

### Timeline (48h post-incidente)

```markdown
# Post-Mortem: INC-YYYYMMDD-XXX - [Título]

## Resumen Ejecutivo
- **Fecha**: YYYY-MM-DD HH:MM - HH:MM (Zona horaria)
- **Duración**: XX minutos/horas
- **Severidad**: SEV-1/2/3
- **Servicios afectados**: [Lista]
- **Usuarios impactados**: [Número/%]

## Timeline
| Hora | Evento | Actor | Notas |
|------|--------|-------|-------|
| 14:30 | Alerta disparada | PagerDuty | APIHighErrorRate > 5% |
| 14:31 | IC notificado | PagerDuty | @juan.perez |
| 14:32 | War room creado | IC | #incident-SEV-1-20250115 |
| 14:33 | Tech Lead asignado | IC | @maria.gonzalez |
| 14:35 | Diagnóstico: Deploy v1.2.3 introdujo bug | Tech Lead | Commit abc123 |
| 14:36 | Rollback iniciado | Tech Lead | `kubectl rollout undo` |
| 14:39 | Servicio restaurado | Tech Lead | Health checks OK |
| 14:40 | Usuarios notificados | Comms | Status page updated |
| 14:45 | War room cerrado | IC | Post-mortem programado |

## Causa Raíz (5 Whys)
1. **¿Qué pasó?** Deploy v1.2.3 causó 500 errors en `/receipts`
2. **¿Por qué?** Nuevo endpoint usaba query N+1 sin eager loading
3. **¿Por qué no se detectó en CI?** Test de integración no cubría ese endpoint
4. **¿Por qué no hay test?** Equipo priorizó feature over testing, debt técnico
5. **¿Por qué?** Falta de policy de coverage mínimo para nuevos endpoints

**Causa raíz**: Falta de gate de calidad (coverage + integration tests) en pipeline para nuevos endpoints.

## Impacto
- **Usuarios afectados**: 1,240 (15% base activa)
- **Errores 5xx**: 2,340 requests fallidos
- **Recibos no generados**: 0 (job programado para 02:00)
- **Pérdida financiera**: $0

## Acciones Correctivas
| Acción | Responsable | Fecha Límite | Estado |
|--------|-------------|--------------|--------|
| Añadir test integración endpoint `/receipts` | @dev-team | 2025-01-22 | 🟡 En progreso |
| Implementar gate coverage > 80% en PRs | @devops | 2025-01-29 | 🔴 Pendiente |
| Añadir canary deploy para backend | @devops | 2025-02-15 | 🔴 Pendiente |
| Documentar pattern eager loading en guía | @tech-lead | 2025-01-22 | 🟡 En progreso |

## Lecciones Aprendidas
- **Qué funcionó bien**: Rollback rápido (< 5 min), comunicación clara, war room efectivo
- **Qué mejorar**: Gate de calidad en CI, canary deploys, alertas más granulares por endpoint
- **Suerte**: Bug no afectó datos, ocurrió en horario laboral con equipo disponible

## Métricas
- **MTTD** (Mean Time to Detect): 1 min
- **MTTA** (Mean Time to Acknowledge): 2 min
- **MTTR** (Mean Time to Resolve): 9 min
- **MTTC** (Mean Time to Communicate): 10 min
```

---

## Métricas de Salud de Incidentes

### KPIs Objetivo

| Métrica | Objetivo | Actual | Tendencia |
|---------|----------|--------|-----------|
| **MTTD** | < 2 min | 1.5 min | 🟢 |
| **MTTA** | < 5 min | 3 min | 🟢 |
| **MTTR SEV-1** | < 30 min | 22 min | 🟢 |
| **MTTR SEV-2** | < 2 horas | 1.5 h | 🟢 |
| **Incidentes SEV-1/mes** | < 1 | 0.3 | 🟢 |
| **Post-mortems completados 48h** | 100% | 95% | 🟡 |
| **Acciones correctivas cerradas 30d** | 90% | 75% | 🟡 |

### Dashboard Incidentes

```json
{
  "panels": [
    {"title": "Incidentes por Severidad (30d)", "type": "pie", "targets": [{"expr": "count by (severity) (incidents_total{window=\"30d\"})"}]},
    {"title": "MTTR Trend", "type": "graph", "targets": [{"expr": "incident_mttr_minutes{severity=\"SEV-1\"}", "legendFormat": "SEV-1"}, {"expr": "incident_mttr_minutes{severity=\"SEV-2\"}", "legendFormat": "SEV-2"}]},
    {"title": "Top Root Causes", "type": "table", "targets": [{"expr": "topk(10, count by (root_cause) (incidents_total))"}]},
    {"title": "Action Items Abiertos", "type": "stat", "targets": [{"expr": "count(action_items{status=\"open\"})"}]}
  ]
}
```

---

## Herramientas y Accesos

### Accesos Requeridos por Rol

| Herramienta | IC | Tech Lead | DBA | Comms |
|-------------|----|-----------|-----|-------|
| PagerDuty | Admin | Responder | Responder | Viewer |
| AWS Console | ReadOnly | PowerUser | DatabaseAdmin | - |
| Kubernetes | Admin | Admin | View | - |
| Grafana | Admin | Editor | Viewer | Viewer |
| Loki/Logs | Admin | Editor | Viewer | - |
| Vault/Secrets | - | Admin | - | - |
| Status Page | - | - | - | Admin |
| Slack | Admin | Admin | Admin | Admin |
| GitHub | Admin | Write | Read | - |

### Comandos de Emergencia (Cheatsheet)

```bash
# === KUBERNETES ===
# Rollback deployment
kubectl rollout undo deployment/<name> -n <ns>

# Scale deployment
kubectl scale deployment <name> -n <ns> --replicas=N

# Restart pods
kubectl rollout restart deployment <name> -n <ns>

# Ver logs recientes
kubectl logs -n <ns> -l app=<name> --since=10m --tail=100

# Exec en pod
kubectl exec -n <ns> deploy/<name> -- <command>

# Patch recurso
kubectl patch deployment <name> -n <ns> -p '{"spec":{"replicas":10}}'

# === AWS ===
# RDS Promote replica
aws rds promote-read-replica --db-instance-identifier <replica-id>

# ElastiCache Failover
aws elasticache modify-replication-group --replication-group-id <id> --primary-cluster-id <replica-id> --apply-immediately

# Ver logs RDS
aws rds download-db-log-file-portion --db-instance-identifier <id> --log-file-name error/postgresql.log.XXX

# === DATABASE ===
# Matar queries largas
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'active' AND now() - query_start > interval '5 min';

# Ver locks
SELECT * FROM pg_locks WHERE NOT granted;

# Vacuum analyze
VACUUM ANALYZE payroll.receipts;

# === REDIS ===
# Flush cache (CUIDADO)
redis-cli -h $ENDPOINT -a $AUTH FLUSHDB

# Ver keys
redis-cli -h $ENDPOINT -a $AUTH --scan --pattern "session:*" | wc -l

# === KEDA ===
# Escalar manualmente
kubectl patch scaledobject <name> -n <ns> -p '{"spec":{"minReplicaCount":10}}'
```

---

## Contactos de Escalamiento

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

VENDORS:
- AWS Support: Enterprise Support Case (15 min SLA)
- GitHub: github.com/clebc/recibos-clebc/issues
- PagerDuty: support@pagerduty.com
```