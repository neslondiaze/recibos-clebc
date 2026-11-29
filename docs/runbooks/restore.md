# Runbook: Restauración (Restore)

Procedimientos para restaurar el sistema CLEBC desde backups en diferentes escenarios.

## Matriz de Decisión de Restauración

| Escenario | Componente | Método | Tiempo Estimado | Complejidad |
|-----------|------------|--------|-----------------|-------------|
| **Borrado accidental tabla** | PostgreSQL | PITR a timestamp anterior | 15-30 min | Media |
| **Corrupción datos período** | PostgreSQL | Restore tabla específica | 10-20 min | Media |
| **Pérdida total BD** | PostgreSQL | Full restore + WAL replay | 30-60 min | Alta |
| **Redis corrupto** | Redis | Réplica → Primary + RDB | 5-10 min | Baja |
| **Archivos S3 borrados** | MinIO/S3 | Versioning restore | 1-5 min | Baja |
| **Cluster K8s caído** | Velero | Restore namespace | 20-40 min | Media |
| **Config/Secrets perdidos** | GitOps/Vault | Re-sync ArgoCD / Vault | 5-10 min | Baja |
| **Región completa perdida** | DR Failover | Promote DR + DNS switch | 15-30 min | Alta |

---

## 1. Restauración PostgreSQL

### 1.1 Point-in-Time Recovery (PITR) - Caso Común

**Cuándo usar**: Borrado accidental, UPDATE/DELETE sin WHERE, corrupción lógica reciente.

```bash
# PASO 1: Identificar timestamp objetivo
# Revisar logs de auditoría para saber cuándo ocurrió el problema
# audit.audit_logs → buscar acción DELETE/UPDATE en tabla afectada

# Ejemplo: Problema detectado a las 2025-01-15 14:32:00
# Objetivo: 2025-01-15 14:30:00 (2 min antes)

# PASO 2: Verificar backup disponible
pgbackrest --stanza=demo info --output=json | jq '.backup[] | select(.timestamp.start < "2025-01-15 14:30:00") | .[] | max_by(.timestamp.start)'

# PASO 3: Restaurar a nueva instancia (NO sobrescribir producción)
# Opción A: pgBackRest restore a directorio temporal
pgbackrest --stanza=demo restore \
  --target-timestamp="2025-01-15 14:30:00" \
  --db-path=/mnt/restore_pitr \
  --target-action=none \
  --delta \
  --process-max=4

# Opción B: RDS Restore to new instance (recomendado en AWS)
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier clebc-postgres-prod \
  --target-db-instance-identifier clebc-restore-pitr-$(date +%s) \
  --restore-time 2025-01-15T14:30:00.000Z \
  --db-instance-class db.r6g.large \
  --no-multi-az \
  --no-publicly-accessible

# PASO 4: Esperar a que esté disponible
aws rds wait db-instance-available --db-instance-identifier clebc-restore-pitr-xxx

# PASO 5: Extraer datos necesarios
# Conectar a instancia restaurada
export PGPASSWORD=$RESTORED_PASSWORD
psql -h $RESTORED_ENDPOINT -U clebc_user -d recibos_clebc -c "
  -- Verificar integridad
  SELECT count(*) FROM payroll.receipts WHERE issue_date = '2025-01-15';
  SELECT * FROM hr.employees WHERE id = 'uuid-afectado';
  
  -- Exportar datos a restaurar
  COPY (SELECT * FROM payroll.receipts WHERE period_id = 'uuid' AND employee_id = 'uuid') 
  TO STDOUT WITH CSV HEADER;
" > restore_data.csv

# PASO 6: Restaurar en producción
# Opción A: COPY desde CSV
psql -h $PROD_ENDPOINT -U clebc_user -d recibos_clebc -c "
  BEGIN;
  DELETE FROM payroll.receipts WHERE period_id = 'uuid' AND employee_id = 'uuid';
  COPY payroll.receipts FROM STDIN WITH CSV HEADER;
  COMMIT;
" < restore_data.csv

# Opción B: INSERT ... ON CONFLICT (si upsert)
# Usar script Python para lógica compleja
```

### 1.2 Restauración Tabla Específica

```bash
# Cuando solo una tabla está afectada
# 1. Restaurar BD completa a instancia temporal (como 1.1 PASO 3)
# 2. Hacer pg_dump solo de la tabla
pg_dump -h $RESTORED_ENDPOINT -U clebc_user -d recibos_clebc \
  --table=payroll.receipts \
  --where="period_id = 'uuid-periodo'" \
  --data-only \
  --column-inserts > receipts_restore.sql

# 3. Aplicar en producción
psql -h $PROD_ENDPOINT -U clebc_user -d recibos_clebc < receipts_restore.sql

# 4. Verificar
psql -h $PROD_ENDPOINT -U clebc_user -d recibos_clebc -c "
  SELECT count(*), sum(totals->>'net')::bigint 
  FROM payroll.receipts WHERE period_id = 'uuid-periodo';
"
```

### 1.3 Restauración Completa (Desastre Total)

```bash
# ESCENARIO: BD primaria irrecuperable, necesitan rebuild total

# PASO 1: Identificar último backup full válido
pgbackrest --stanza=demo info --output=json | jq '.backup[] | select(.type=="full") | .[] | max_by(.timestamp.stop)'

# PASO 2: Restaurar full backup
pgbackrest --stanza=demo restore \
  --type=full \
  --target-action=promote \
  --delta \
  --process-max=4

# PASO 3: Verificar WAL replay automático
# pgBackRest automáticamente replaya WALs hasta el final disponible

# PASO 4: Verificar integridad post-restore
psql -U clebc_user -d recibos_clebc -c "
  -- Conteos básicos
  SELECT 'employees', count(*) FROM hr.employees WHERE status='active';
  SELECT 'periods', count(*) FROM payroll.periods;
  SELECT 'receipts', count(*) FROM payroll.receipts WHERE issue_date >= '2025-01-01';
  SELECT 'uploads', count(*) FROM payroll.uploads WHERE status='confirmed';
  
  -- Verificar checksums
  SELECT count(*) FROM payroll.receipts WHERE verification_hash IS NOT NULL;
  
  -- Tamaño
  SELECT pg_size_pretty(pg_database_size('recibos_clebc'));
"

# PASO 5: Actualizar conexión aplicación
# Si endpoint cambió: actualizar External Secrets / ConfigMaps
kubectl patch secret backend-secrets -n clebc-prod -p '{"data":{"DATABASE_URL":"'$NEW_DB_URL_BASE64'"}}'
kubectl rollout restart deployment/backend -n clebc-prod
```

### 1.4 Restauración desde Snapshot RDS (AWS)

```bash
# Más rápido que pgBackRest para restore completo

# 1. Listar snapshots disponibles
aws rds describe-db-snapshots \
  --db-instance-identifier clebc-postgres-prod \
  --snapshot-type automated \
  --query 'reverse(sort_by(DBSnapshots, &SnapshotCreateTime))[:5].[DBSnapshotIdentifier,SnapshotCreateTime,AllocatedStorage]' \
  --output table

# 2. Restaurar a nueva instancia
SNAPSHOT_ID="rds:clebc-postgres-prod-2025-01-15-02-00"
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier clebc-restore-full-$(date +%s) \
  --db-snapshot-identifier $SNAPSHOT_ID \
  --db-instance-class db.r6g.xlarge \
  --db-subnet-group-name clebc-private \
  --vpc-security-group-ids sg-xxx \
  --no-multi-az \
  --no-publicly-accessible \
  --tags Key=Environment,Value=restore Key=Purpose,Value=disaster-recovery

# 3. Esperar y proceder como en 1.1 PASO 4-6
```

---

## 2. Restauración Redis

### 2.1 Desde Réplica (Recomendado - RTO < 5 min)

```bash
# En ElastiCache: Promover réplica a primary
aws elasticache modify-replication-group \
  --replication-group-id clebc-redis-prod \
  --primary-cluster-id clebc-redis-prod-replica-001 \
  --apply-immediately

# Verificar promoción
aws elasticache describe-replication-groups \
  --replication-group-id clebc-redis-prod \
  --query 'ReplicationGroups[0].NodeGroups[0].PrimaryEndpoint.Address'

# Actualizar conexión en aplicación (External Secrets auto-sync)
# Verificar
redis-cli -h $NEW_PRIMARY_ENDPOINT -a $AUTH PING
```

### 2.2 Desde Snapshot RDB

```bash
# 1. Crear nuevo cluster desde snapshot
aws elasticache create-replication-group \
  --replication-group-id clebc-redis-restore-$(date +%s) \
  --replication-group-description "Restored from snapshot" \
  --snapshot-name clebc-redis-snapshot-2025-01-15-02-00 \
  --cache-node-type cache.r6g.xlarge \
  --num-cache-clusters 3 \
  --automatic-failover-enabled \
  --multi-az-enabled \
  --auth-token $REDIS_AUTH \
  --subnet-group-name clebc-private \
  --security-group-ids sg-xxx

# 2. Esperar disponible
aws elasticache wait replication-group-available \
  --replication-group-id clebc-redis-restore-xxx

# 3. Verificar datos
redis-cli -h $NEW_ENDPOINT -a $AUTH INFO memory
redis-cli -h $NEW_ENDPOINT -a $AUTH DBSIZE
redis-cli -h $NEW_ENDPOINT -a $AUTH --scan --pattern "session:*" | head -5
```

### 2.3 Restauración Selectiva (Keys Específicas)

```bash
# Si solo perdieron algunas keys (ej: sessions de usuarios activos)

# 1. Desde réplica o snapshot, extraer keys
redis-cli -h $SOURCE -a $AUTH --scan --pattern "session:*" | \
  while read key; do
    redis-cli -h $SOURCE -a $AUTH --raw DUMP "$key" | \
    redis-cli -h $TARGET -a $AUTH -x RESTORE "$key" 0
  done

# 2. Para TTL preservation
redis-cli -h $SOURCE -a $AUTH --scan --pattern "session:*" | \
  while read key; do
    ttl=$(redis-cli -h $SOURCE -a $AUTH TTL "$key")
    dump=$(redis-cli -h $SOURCE -a $AUTH --raw DUMP "$key")
    redis-cli -h $TARGET -a $AUTH -x RESTORE "$key" $ttl <<< "$dump"
  done
```

---

## 3. Restauración MinIO / S3

### 3.1 Versioning Restore (Archivos Borrados/Modificados)

```bash
# Ver versiones de un objeto
aws s3api list-object-versions \
  --bucket clebc-receipts \
  --prefix "period-uuid/employee-uuid/" \
  --output table

# Restaurar versión anterior (Delete Marker removal)
aws s3api delete-object \
  --bucket clebc-receipts \
  --key "period-uuid/employee-uuid/receipt_xxx.pdf" \
  --version-id "VERSION_ID_DEL_DELETE_MARKER"

# O copiar versión específica como actual
aws s3api copy-object \
  --bucket clebc-receipts \
  --copy-source clebc-receipts/period-uuid/employee-uuid/receipt_xxx.pdf?versionId=VERSION_ID_ANTERIOR \
  --key "period-uuid/employee-uuid/receipt_xxx.pdf"

# Verificar
aws s3api head-object --bucket clebc-receipts --key "period-uuid/employee-uuid/receipt_xxx.pdf"
```

### 3.2 Restauración Masiva (Prefijo Completo)

```bash
# Restaurar todo un "directorio" a versión de hace 24h
# Usar script Python para lógica compleja

cat > restore_s3_prefix.py << 'EOF'
import boto3
from datetime import datetime, timedelta

s3 = boto3.client('s3')
bucket = 'clebc-receipts'
prefix = '2025-01/uuid-employee/'
target_time = datetime.now() - timedelta(hours=24)

paginator = s3.get_paginator('list_object_versions')
for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
    for version in page.get('Versions', []):
        if version['LastModified'].replace(tzinfo=None) <= target_time:
            # Esta es la versión que queremos
            s3.copy_object(
                Bucket=bucket,
                CopySource={'Bucket': bucket, 'Key': version['Key'], 'VersionId': version['VersionId']},
                Key=version['Key']
            )
            print(f"Restored: {version['Key']} -> version {version['VersionId']}")
EOF

python3 restore_s3_prefix.py
```

### 3.3 Cross-Region Replication Failover

```bash
# Si región primaria perdida, promover bucket DR
# 1. Verificar replicación al día
aws s3api get-bucket-replication --bucket clebc-receipts --region us-west-2

# 2. Hacer bucket DR "source of truth"
# Actualizar aplicación para usar endpoint DR
# En MinIO: mc mirror --overwrite dr/ clebc-receipts/ clebc-receipts-dr/

# 3. Configurar nueva replicación inversa cuando primaria vuelva
```

---

## 4. Restauración Kubernetes (Velero)

### 4.1 Restore Namespace Completo

```bash
# 1. Ver backups disponibles
velero backup get -o json | jq -r '.[] | select(.status.phase=="Completed") | "\(.metadata.name)\t\(.status.startTimestamp)\t\(.status.expiration)"' | head -10

# 2. Restaurar a namespace de test (validación)
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --namespace-mappings clebc-prod:clebc-restore-test

# 3. Verificar restore
velero restore get
velero restore logs <restore-name>

# Verificar recursos
kubectl get all -n clebc-restore-test
kubectl get pvc -n clebc-restore-test
kubectl get secrets -n clebc-restore-test

# 4. Si OK, restaurar a producción (SOLO si namespace perdido completamente)
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --include-namespaces clebc-prod

# NOTA: Esto REEMPLAZA recursos existentes. Usar con extrema precaución.
```

### 4.2 Restore Selectivo (Solo Recursos Específicos)

```bash
# Restaurar solo Deployments y Services
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --include-resources deployments,services,configmaps,secrets \
  --include-namespaces clebc-prod

# Restaurar solo PVCs (datos persistentes)
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --include-resources persistentvolumeclaims \
  --include-namespaces clebc-prod

# Excluir recursos que no queremos sobrescribir
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --exclude-resources ingresses,networkpolicies \
  --include-namespaces clebc-prod
```

### 4.3 Restore desde Schedule (Último Automático)

```bash
# Obtener último backup del schedule
LATEST=$(velero backup get -o json | jq -r '.[] | select(.spec.scheduleName=="clebc-daily-backup" and .status.phase=="Completed") | .metadata.name' | head -1)

velero restore create --from-backup $LATEST \
  --namespace-mappings clebc-prod:clebc-restore-test
```

---

## 5. Restauración Config/Secrets (GitOps + Vault)

### 5.1 ArgoCD Sync (ConfigMaps, Secrets no sensibles)

```bash
# Si configs perdidos/corruptos
# 1. Ver estado ArgoCD
argocd app get clebc-prod

# 2. Forzar sync desde Git (source of truth)
argocd app sync clebc-prod --prune --force

# 3. Si solo un recurso
argocd app sync clebc-prod --resource configmap:clebc-prod:backend-config

# 4. Verificar
kubectl get configmap backend-config -n clebc-prod -o yaml
```

### 5.2 External Secrets / Vault (Secrets Sensibles)

```bash
# Si secrets perdidos en K8s pero existen en Vault/Secrets Manager
# 1. Verificar secret en Vault
vault kv get secret/clebc/prod/auth

# 2. Forzar re-sync External Secrets
kubectl annotate externalsecret backend-secrets -n clebc-prod \
  force-sync=$(date +%s) --overwrite

# 3. O recrear ExternalSecret
kubectl delete externalsecret backend-secrets -n clebc-prod
kubectl apply -f external-secret-backend.yaml

# 4. Verificar
kubectl get secret backend-secrets -n clebc-prod -o jsonpath='{.data.JWT_SECRET}' | base64 -d
```

### 5.3 Rotación Emergencia (Si Secret Comprometido)

```bash
# 1. Generar nuevo secret
NEW_JWT=$(openssl rand -hex 32)

# 2. Actualizar en Vault
vault kv put secret/clebc/prod/auth jwt_secret=$NEW_JWT

# 3. Forzar sync
kubectl annotate externalsecret backend-secrets -n clebc-prod \
  force-sync=$(date +%s) --overwrite

# 4. Rollout pods para tomar nuevo secret
kubectl rollout restart deployment/backend -n clebc-prod

# 5. Invalidar todos los tokens (logout all users)
# Ejecutar script en backend
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.core.security import revoke_all_sessions
revoke_all_sessions()
print('All sessions revoked')
"
```

---

## 6. Validación Post-Restore

### Checklist Obligatorio

```bash
# Ejecutar tras CUALQUIER restauración

# 1. Health Checks
curl -f https://recibos.clebc.cl/health
curl -f https://api.recibos.clebc.cl/health

# 2. Conectividad BD
kubectl exec -n clebc-prod deploy/backend -- python -c "
from app.db.session import SessionLocal
db = SessionLocal()
db.execute('SELECT 1')
print('DB OK')
"

# 3. Conectividad Redis
kubectl exec -n clebc-prod deploy/backend -- python -c "
import redis
r = redis.from_url('redis://:password@redis:6379/0')
r.ping()
print('Redis OK')
"

# 4. Conectividad S3
kubectl exec -n clebc-prod deploy/backend -- python -c "
import boto3
s3 = boto3.client('s3')
s3.head_bucket(Bucket='clebc-receipts')
print('S3 OK')
"

# 5. Test funcional crítico: Login
TOKEN=$(curl -s -X POST https://api.recibos.clebc.cl/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@clebc.cl","password":"***"}' | jq -r .access_token)

# 6. Test funcional: Listar empleados
curl -s -H "Authorization: Bearer $TOKEN" \
  https://api.recibos.clebc.cl/api/v1/employees?size=1

# 7. Test funcional: Ver recibo (si aplica)
curl -s -H "Authorization: Bearer $TOKEN" \
  https://api.recibos.clebc.cl/api/v1/receipts?size=1

# 8. Verificar métricas en Grafana
# - Request rate normal
# - Error rate < 0.1%
# - Latency P95 < 500ms
```

### Script de Validación Automatizado

```bash
#!/bin/bash
# validate_restore.sh

set -e

echo "=== Post-Restore Validation ==="
echo "Timestamp: $(date)"

checks=(
  "Frontend Health:curl -sf https://recibos.clebc.cl/health"
  "API Health:curl -sf https://api.recibos.clebc.cl/health"
  "API Docs:curl -sf https://api.recibos.clebc.cl/docs"
  "Storybook:curl -sf https://storybook.recibos.clebc.cl"
)

for check in "${checks[@]}"; do
  name="${check%%:*}"
  cmd="${check#*:}"
  echo -n "Checking $name... "
  if eval $cmd > /dev/null; then
    echo "✅ PASS"
  else
    echo "❌ FAIL"
    exit 1
  fi
done

echo ""
echo "=== Functional Tests ==="
# Requiere credenciales de test en vault
# source <(vault kv get -format=json secret/clebc/test/credentials | jq -r '.data | to_entries[] | "export \(.key)=\(.value)"')

echo "All validations passed! ✅"
```

---

## Comunicación Durante Incidente

### Plantilla de Notificación

```markdown
# Incidente: Restauración [Componente] - [Fecha]

## Resumen
- **Componente**: PostgreSQL / Redis / S3 / K8s
- **Causa**: [Borrado accidental / Corrupción / Fallo hardware / Ataque]
- **Impacto**: [Usuarios afectados / Funcionalidad degradada / Indisponibilidad]
- **RTO Objetivo**: [15 min / 1 hora / 4 horas]
- **RPO Objetivo**: [1 min / 1 hora / 24 horas]

## Acciones Tomadas
1. [Timestamp] - Detección: [Cómo se detectó]
2. [Timestamp] - Inicio restauración: [Método usado]
3. [Timestamp] - Validación: [Checks pasados]
4. [Timestamp] - Servicio restaurado: [Confirmación]

## Próximos Pasos
- [ ] Análisis de causa raíz (RCA) en 48h
- [ ] Mejora de backup/monitoreo para prevenir recurrencia
- [ ] Actualización de runbooks si procede

## Contactos
- **Incident Commander**: @nombre
- **DevOps Lead**: @nombre  
- **DBA**: @nombre
- **Comms**: @nombre
```

### Canales de Comunicación

| Audiencia | Canal | Frecuencia |
|-----------|-------|------------|
| **Equipo técnico** | #incident-response (Slack) | Cada 15 min |
| **Stakeholders** | Email + Slack #leadership | Cada 30 min |
| **Usuarios** | Banner en app + Email | Al inicio y al final |
| **Reguladores** (si aplica) | Email formal | Según SLA legal |