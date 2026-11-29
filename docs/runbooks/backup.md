# Runbook: Backup

Procedimientos de backup y verificación para el sistema CLEBC.

## Resumen de Estrategia

| Componente | Método | Frecuencia | Retención | RPO | RTO |
|------------|--------|------------|-----------|-----|-----|
| **PostgreSQL** | pgBackRest (Full + Incremental + WAL) | Diario 02:00 / 6h / Continuo | 30 días full / 90 días inc / 1 año WAL | < 1 min | < 15 min |
| **Redis** | RDB + AOF + Réplica | Cada 1h / Continuo / Temps real | 14 días snapshots | < 1 min | < 5 min |
| **MinIO/S3** | Cross-region replication + Versioning | Continuo | 7 años (legal) | 0 | < 10 min |
| **Kubernetes** | Velero (etcd + PV) | Diario 03:00 | 30 días | < 1 hora | < 30 min |
| **Config/Secrets** | GitOps (ArgoCD) + Vault | Continuo | Infinito (Git) | 0 | < 5 min |

---

## PostgreSQL Backup (pgBackRest)

### Arquitectura

```mermaid
flowchart LR
    PG[PostgreSQL Primary] -->|WAL Stream| PGB[pgBackRest Repository]
    PGB -->|Full Backup Diario| S3[(S3 / GCS\nus-east-1)]
    PGB -->|Incremental 6h| S3
    PGB -->|WAL Archive Continuo| S3
    S3 -->|Cross-Region Replication| S3_DR[(S3 DR\nus-west-2)]
    
    PGB -.->|Restore Test Semanal| TEST[Test Instance]
```

### Configuración pgBackRest

```ini
# /etc/pgbackrest/pgbackrest.conf
[global]
repo1-path=/backups
repo1-type=s3
repo1-s3-bucket=clebc-backups-postgres
repo1-s3-region=us-east-1
repo1-s3-endpoint=s3.us-east-1.amazonaws.com
repo1-retention-full=30
repo1-retention-diff=7
repo1-retention-archive=90
repo1-host=localhost
compress-type=lz4
compress-level=3
process-max=4
log-level-console=info
log-level-file=debug

[demo]
db-path=/var/lib/postgresql/15/main
db-port=5432
db-user=pgbackrest
```

### Jobs Programados (Cron)

```bash
# /etc/cron.d/pgbackrest
# Full backup diario a las 02:00 UTC
0 2 * * * postgres /usr/bin/pgbackrest --stanza=demo --type=full backup >> /var/log/pgbackrest/full.log 2>&1

# Incremental cada 6 horas
0 */6 * * * postgres /usr/bin/pgbackrest --stanza=demo --type=incr backup >> /var/log/pgbackrest/incr.log 2>&1

# Verificación semanal (domingo 04:00)
0 4 * * 0 postgres /usr/bin/pgbackrest --stanza=demo check >> /var/log/pgbackrest/check.log 2>&1

# Expire backups antiguos (diario 05:00)
0 5 * * * postgres /usr/bin/pgbackrest --stanza=demo expire >> /var/log/pgbackrest/expire.log 2>&1
```

### Comandos Manuales

```bash
# Ver estado
pgbackrest --stanza=demo info

# Backup full manual
pgbackrest --stanza=demo --type=full backup

# Backup incremental manual
pgbackrest --stanza=demo --type=incr backup

# Listar backups disponibles
pgbackrest --stanza=demo info --output=json

# Verificar integridad
pgbackrest --stanza=demo check

# Ver espacio usado
pgbackrest --stanza=demo info --output=json | jq '.backup[].size'
```

### Restore Point-in-Time (PITR)

```bash
# Restaurar a timestamp específico
pgbackrest --stanza=demo restore \
  --target-timestamp="2025-01-15 10:30:00" \
  --target-action=promote \
  --delta \
  --process-max=4

# Restaurar último backup completo
pgbackrest --stanza=demo restore \
  --type=full \
  --target-action=promote \
  --delta

# Restaurar en directorio alternativo (para testing)
pgbackrest --stanza=demo restore \
  --target-timestamp="2025-01-15 10:30:00" \
  --db-path=/mnt/restore_test \
  --target-action=none \
  --delta
```

---

## Redis Backup

### Snapshots Automáticos (RDB)

```redis
# redis.conf
save 900 1      # Si al menos 1 cambio en 15 min
save 300 10     # Si al menos 10 cambios en 5 min
save 60 10000   # Si al menos 10000 cambios en 1 min

# AOF para durabilidad
appendonly yes
appendfilename "appendonly.aof"
appendfsync everysec
auto-aof-rewrite-percentage 100
auto-aof-rewrite-min-size 64mb
```

### Réplica para HA

```yaml
# En terraform/elasticache.tf - ya configurado:
# - Multi-AZ enabled
# - Automatic failover
# - 2 replicas de lectura
```

### Backup Manual (si necesario)

```bash
# Trigger BGSAVE (no bloqueante)
redis-cli -h clebc-redis-prod.xxx.use1.cache.amazonaws.com -p 6379 -a $REDIS_AUTH BGSAVE

# Ver último save
redis-cli -h ... LASTSAVE

# Copiar RDB a S3 (desde instancia EC2 con acceso)
aws s3 cp /var/lib/redis/dump.rdb s3://clebc-backups-redis/dump_$(date +%F_%H%M).rdb

# Backup AOF
aws s3 cp /var/lib/redis/appendonly.aof s3://clecb-backups-redis/aof_$(date +%F_%H%M).aof
```

### Restauración Redis

```bash
# 1. Detener Redis (si standalone)
# En ElastiCache: crear nuevo cluster desde snapshot

# 2. Desde snapshot RDB
# En nueva instancia:
redis-cli -h new-redis ... SHUTDOWN NOSAVE
# Copiar dump.rdb a /var/lib/redis/
# Iniciar Redis

# 3. Verificar
redis-cli -h new-redis INFO memory
redis-cli -h new-redis DBSIZE
redis-cli -h new-redis KEYS "*" | head -20
```

---

## MinIO / S3 Backup

### Versioning + Lifecycle (Ya Configurado)

```yaml
# Buckets con versioning habilitado
buckets:
  - name: clebc-receipts
    versioning: true
    lifecycle:
      - Transition: 30 días → STANDARD_IA
      - Transition: 365 días → GLACIER
      - Expiration: 2555 días (7 años legal)
  
  - name: clebc-documents
    versioning: true
    lifecycle:
      - Expiration: 2555 días
```

### Cross-Region Replication (CRR)

```json
{
  "Role": "arn:aws:iam::123456789:role/MinIOReplicationRole",
  "Rules": [
    {
      "ID": "ReplicateAll",
      "Status": "Enabled",
      "Priority": 1,
      "DeleteMarkerReplication": { "Status": "Disabled" },
      "Filter": {},
      "Destination": {
        "Bucket": "arn:aws:s3:::clebc-backups-dr-us-west-2",
        "StorageClass": "STANDARD_IA",
        "EncryptionConfiguration": {
          "ReplicaKmsKeyID": "arn:aws:kms:us-west-2:123456789:key/xxx"
        }
      }
    }
  ]
}
```

### Verificación de Replicación

```bash
# Ver estado replicación
aws s3api get-bucket-replication --bucket clebc-receipts

# Comparar conteo objetos
aws s3 ls s3://clebc-receipts --recursive --summarize | grep "Total Objects"
aws s3 ls s3://clebc-backups-dr-us-west-2/clebc-receipts --recursive --summarize | grep "Total Objects"

# Ver métricas CloudWatch
# S3 > Replication > BytesPendingReplication, ReplicationLatency
```

---

## Kubernetes Backup (Velero)

### Instalación

```bash
# Instalar Velero CLI
velero install \
  --provider aws \
  --plugins velero/velero-plugin-for-aws:v1.8.0 \
  --bucket clebc-backups-velero \
  --backup-location-config region=us-east-1 \
  --snapshot-location-config region=us-east-1 \
  --secret-file ./credentials-velero \
  --use-volume-snapshots=true \
  --default-volumes-to-fs-backup
```

### Schedule Diario

```yaml
# velero-schedule.yaml
apiVersion: velero.io/v1
kind: Schedule
metadata:
  name: clebc-daily-backup
  namespace: velero
spec:
  schedule: "0 3 * * *"  # 03:00 UTC
  template:
    ttl: 720h  # 30 días
    includedNamespaces:
    - clebc-prod
    - clebc-staging
    - monitoring
    - ingress-nginx
    - cert-manager
    - external-secrets
    excludedResources:
    - events
    - pods
    - replicasets
    storageLocation: default
    volumeSnapshotLocations:
    - default
```

### Backup Manual

```bash
# Backup completo
velero backup create clebc-manual-$(date +%F) \
  --include-namespaces clebc-prod,clebc-staging,monitoring \
  --ttl 720h

# Backup solo producción
velero backup create clebc-prod-$(date +%F_%H%M) \
  --include-namespaces clebc-prod \
  --ttl 720h

# Ver backups
velero backup get

# Ver detalles
velero backup describe clebc-prod-2025-01-15_1030
```

### Restauración

```bash
# Listar backups disponibles
velero backup get

# Restaurar namespace completo
velero restore create --from-backup clebc-prod-2025-01-15_1030

# Restaurar solo namespace específico
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --include-namespaces clebc-prod

# Restaurar con mapeo de namespace (staging → prod test)
velero restore create --from-backup clebc-prod-2025-01-15_1030 \
  --namespace-mappings clebc-prod:clebc-restore-test

# Ver progreso
velero restore get
velero restore logs <restore-name>
```

---

## Verificación de Backups (Testing)

### Test Semanal Automatizado

```yaml
# .github/workflows/backup-test.yaml
name: Weekly Backup Restore Test

on:
  schedule:
    - cron: '0 6 * * 0'  # Domingo 06:00 UTC
  workflow_dispatch:

jobs:
  test-postgres-restore:
    name: Test PostgreSQL Restore
    runs-on: ubuntu-latest
    steps:
      - name: Create test instance
        run: |
          # Crear RDS temporal desde último backup
          aws rds restore-db-instance-from-db-snapshot \
            --db-instance-identifier clebc-test-restore-${{ github.run_id }} \
            --db-snapshot-identifier $(aws rds describe-db-snapshots \
              --db-instance-identifier clebc-postgres-prod \
              --query 'DBSnapshots[0].DBSnapshotIdentifier' --output text)
      
      - name: Wait for available
        run: |
          aws rds wait db-instance-available \
            --db-instance-identifier clebc-test-restore-${{ github.run_id }}
      
      - name: Run integrity checks
        run: |
          # Conectar y verificar
          PGPASSWORD=$TEST_PASSWORD psql -h $TEST_ENDPOINT -U clebc_user -d recibos_clebc -c "
            SELECT count(*) FROM payroll.receipts WHERE issue_date >= '2025-01-01';
            SELECT count(*) FROM hr.employees WHERE status = 'active';
            SELECT pg_size_pretty(pg_database_size('recibos_clebc'));
          "
      
      - name: Cleanup
        if: always()
        run: |
          aws rds delete-db-instance \
            --db-instance-identifier clebc-test-restore-${{ github.run_id }} \
            --skip-final-snapshot

  test-velero-restore:
    name: Test Velero Restore
    runs-on: ubuntu-latest
    steps:
      - name: Create test cluster
        run: |
          # Usar kind o EKS temporal
          kind create cluster --name velero-test-${{ github.run_id }}
      
      - name: Install Velero
        run: |
          velero install --provider aws --bucket clebc-backups-velero ...
      
      - name: Restore latest backup
        run: |
          LATEST=$(velero backup get -o json | jq -r '.[0].metadata.name')
          velero restore create --from-backup $LATEST --namespace-mappings clebc-prod:clebc-restore-test
      
      - name: Verify resources
        run: |
          kubectl get pods -n clebc-restore-test
          kubectl get pvc -n clebc-restore-test
      
      - name: Cleanup
        if: always()
        run: |
          kind delete cluster --name velero-test-${{ github.run_id }}
```

### Checklist Verificación Manual (Mensual)

- [ ] **PostgreSQL**: Restore PITR a timestamp aleatorio → verify row counts, checksums
- [ ] **Redis**: Crear réplica desde snapshot → verify keys, memory
- [ ] **MinIO**: Verificar replicación cross-region → compare object counts
- [ ] **Velero**: Restore namespace staging → verify pods, PVCs, secrets
- [ ] **Documentar**: Resultados en Confluence / GitHub Wiki con timestamp

---

## Monitoreo de Backups

### Alertas Críticas

```yaml
# prometheus-rules-backup.yaml
groups:
- name: backup.alerts
  rules:
  - alert: PostgreSQLBackupFailed
    expr: |
      pgbackrest_backup_status{status="failed"} == 1
    for: 0m
    labels:
      severity: critical
    annotations:
      summary: "PostgreSQL backup failed"
      
  - alert: PostgreSQLBackupOverdue
    expr: |
      time() - pgbackrest_backup_timestamp_seconds{type="full"} > 86400 * 1.5
    for: 15m
    labels:
      severity: critical
    annotations:
      summary: "PostgreSQL full backup overdue (> 36h)"
      
  - alert: RedisSnapshotFailed
    expr: |
      redis_last_save_time_seconds < time() - 3600 * 2
    for: 15m
    labels:
      severity: warning
    annotations:
      summary: "Redis snapshot overdue (> 2h)"
      
  - alert: VeleroBackupFailed
    expr: |
      velero_backup_status{status="Failed"} == 1
    for: 0m
    labels:
      severity: critical
    annotations:
      summary: "Velero backup failed"
      
  - alert: VeleroBackupOverdue
    expr: |
      time() - velero_backup_timestamp_seconds > 86400 * 1.5
    for: 15m
    labels:
      severity: critical
    annotations:
      summary: "Velero backup overdue (> 36h)"
      
  - alert: S3ReplicationLag
    expr: |
      s3_replication_bytes_pending > 1000000000  # 1GB
    for: 30m
    labels:
      severity: warning
    annotations:
      summary: "S3 Cross-region replication lag > 1GB"
```

### Dashboard Backup Health

```json
{
  "panels": [
    {
      "title": "PostgreSQL Last Backup",
      "type": "stat",
      "targets": [{"expr": "time() - pgbackrest_backup_timestamp_seconds{type=\"full\"}"}]
    },
    {
      "title": "Backup Success Rate (7d)",
      "type": "stat",
      "targets": [{"expr": "sum(rate(pgbackrest_backup_status{status=\"success\"}[7d])) / sum(rate(pgbackrest_backup_status[7d]))"}]
    },
    {
      "title": "Velero Backup Status",
      "type": "table",
      "targets": [{"expr": "velero_backup_status"}]
    },
    {
      "title": "S3 Replication Lag",
      "type": "graph",
      "targets": [{"expr": "s3_replication_bytes_pending"}]
    }
  ]
}
```

---

## Recuperación de Emergencia

### Escenario: Pérdida Total Región Primaria

```bash
# 1. Activar región DR (us-west-2)
# 2. Promover réplicas
aws rds promote-read-replica --db-instance-identifier clebc-postgres-dr --region us-west-2
aws elasticache modify-replication-group \
  --replication-group-id clebc-redis-dr \
  --primary-cluster-id clebc-redis-dr-primary \
  --region us-west-2

# 3. Actualizar DNS (Route53 failover)
aws route53 change-resource-record-sets --hosted-zone-id ZXXX --change-batch file://failover-dns.json

# 4. Actualizar secrets (External Secrets apunta a DR)
# Automático si usan mismo nombre de secret en ambas regiones

# 5. Desplegar en cluster DR (ArgoCD ya configurado)
argocd app set clebc-dr --parameter replicaCount=3
argocd app sync clebc-dr

# 6. Verificar
curl -f https://recibos.clebc.cl/health  # Ahora apunta a DR
```

### Contactos de Backup

| Rol | Responsable | Contacto |
|-----|-------------|----------|
| **Backup Owner** | DevOps Team | #devops-backups (Slack) |
| **DBA** | Carlos López | @carlos.lopez / +56 9 XXXX XXXX |
| **Storage Admin** | María González | @maria.gonzalez / +56 9 XXXX XXXX |
| **Security** | Security Team | #security-alerts (Slack) |