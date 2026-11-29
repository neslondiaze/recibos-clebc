# Runbook: Escalado (Scaling)

Procedimientos para escalar el sistema CLEBC horizontal y verticalmente.

## Tipos de Escalado

| Tipo | Componente | Trigger | Tiempo | Automatizado |
|------|------------|---------|--------|--------------|
| **HPA** | Backend API | CPU > 70%, Memory > 80%, RPS > 100/pod | 1-3 min | ✅ |
| **HPA** | Frontend | CPU > 70%, Memory > 80% | 1-3 min | ✅ |
| **KEDA** | Celery Workers | Queue depth > 10 | 30-60 seg | ✅ |
| **Cluster Autoscaler** | Nodos K8s | Pods unschedulable > 2 min | 3-10 min | ✅ |
| **Vertical** | PostgreSQL | Connections > 80%, CPU > 80% | 10-30 min | ⚠️ Manual |
| **Vertical** | Redis | Memory > 85% | 10-30 min | ⚠️ Manual |
| **Read Replicas** | PostgreSQL | Replica lag > 30s, Read load alto | 10-20 min | ⚠️ Manual |

---

## 1. Horizontal Pod Autoscaler (HPA) - Backend

### Configuración Actual

```yaml
# k8s/base/backend-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: clebc-prod
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend
  minReplicas: 4
  maxReplicas: 30
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: http_requests_per_second
      target:
        type: AverageValue
        averageValue: "100"
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300  # 5 min
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
      - type: Pods
        value: 2
        periodSeconds: 60
      selectPolicy: Min
    scaleUp:
      stabilizationWindowSeconds: 30   # 30 seg
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
      - type: Pods
        value: 4
        periodSeconds: 15
      selectPolicy: Max
```

### Métricas Personalizadas (Prometheus Adapter)

```yaml
# prometheus-adapter-config.yaml
rules:
- seriesQuery: 'http_requests_total{namespace=~"clebc-.*",app="backend"}'
  resources:
    overrides:
      namespace:
        resource: namespace
      pod:
        resource: pod
  name:
    matches: "^(.*)_total$"
    as: "http_requests_per_second"
  metricsQuery: 'sum(rate(<<.Series>>{<<.LabelMatchers>>}[2m])) by (<<.GroupBy>>)'
```

### Verificación HPA

```bash
# Ver estado HPA
kubectl get hpa -n clebc-prod
kubectl describe hpa backend-hpa -n clebc-prod

# Ver métricas actuales
kubectl top pods -n clebc-prod -l app=backend

# Simular carga para testear scale-up
kubectl run -n clebc-prod load-test --rm -i --restart=Never \
  --image=ghcr.io/clebc/load-test:latest -- \
  -url https://api.recibos.clebc.cl/health -qps 500 -duration 2m

# Ver eventos de escalado
kubectl get events -n clebc-prod --field-selector reason=HorizontalPodAutoscaler
```

---

## 2. KEDA - Celery Workers (Event-Driven)

### Configuración

```yaml
# k8s/base/keda-scaledobjects.yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: celery-payroll-scaler
  namespace: clebc-prod
spec:
  scaleTargetRef:
    name: celery-worker-payroll
  pollingInterval: 30
  cooldownPeriod: 300
  minReplicaCount: 1
  maxReplicaCount: 15
  fallback:
    failureThreshold: 3
    replicas: 2
  triggers:
  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      metricName: celery_queue_length
      query: 'celery_queue_length{queue="payroll"}'
      threshold: "10"
      authModes: "none"
  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      metricName: celery_queue_length
      query: 'celery_queue_length{queue="email"}'
      threshold: "50"
      authModes: "none"
  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      metricName: celery_queue_length
      query: 'celery_queue_length{queue="reports"}'
      threshold: "5"
      authModes: "none"

---
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: celery-email-scaler
  namespace: clebc-prod
spec:
  scaleTargetRef:
    name: celery-worker-email
  pollingInterval: 30
  cooldownPeriod: 180
  minReplicaCount: 1
  maxReplicaCount: 10
  triggers:
  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      metricName: celery_queue_length
      query: 'celery_queue_length{queue="email"}'
      threshold: "50"
      authModes: "none"
```

### Verificación KEDA

```bash
# Ver ScaledObjects
kubectl get scaledobjects -n clebc-prod

# Ver detalle
kubectl describe scaledobject celery-payroll-scaler -n clebc-prod

# Ver métricas de cola
curl -s "http://prometheus.monitoring:9090/api/v1/query?query=celery_queue_length" | jq .

# Forzar escalado manual (test)
kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
  -p '{"spec":{"minReplicaCount":5}}' --type=merge
# Revertir
kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
  -p '{"spec":{"minReplicaCount":1}}' --type=merge
```

---

## 3. Cluster Autoscaler (Nodos K8s)

### Configuración AWS (EKS)

```yaml
# cluster-autoscaler-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cluster-autoscaler
  namespace: kube-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: cluster-autoscaler
  template:
    metadata:
      labels:
        app: cluster-autoscaler
    spec:
      serviceAccountName: cluster-autoscaler
      containers:
      - image: registry.k8s.io/autoscaling/cluster-autoscaler:v1.28.0
        name: cluster-autoscaler
        resources:
          limits:
            cpu: 100m
            memory: 300Mi
          requests:
            cpu: 100m
            memory: 300Mi
        command:
        - ./cluster-autoscaler
        - --v=4
        - --stderrthreshold=info
        - --cloud-provider=aws
        - --skip-nodes-with-local-storage=false
        - --expander=least-waste
        - --node-group-auto-discovery=asg:tag=k8s.io/cluster-autoscaler/enabled,k8s.io/cluster-autoscaler/clebc-prod
        - --balance-similar-node-groups=true
        - --skip-nodes-with-system-pods=false
        - --pod-priority-threshold=-10
        - --scale-down-delay-after-add=10m
        - --scale-down-unneeded-time=10m
        - --scale-down-unready-time=20m
        - --scale-down-utilization-threshold=0.5
        - --max-node-provision-time=15m
```

### Node Groups para Auto-Discovery

```bash
# Tags requeridos en ASG
aws autoscaling create-or-update-tags --tags \
  ResourceId=clebc-prod-general,ResourceType=auto-scaling-group,Key=k8s.io/cluster-autoscaler/enabled,Value=true,PropagateAtLaunch=true \
  ResourceId=clebc-prod-general,ResourceType=auto-scaling-group,Key=k8s.io/cluster-autoscaler/clebc-prod,Value=owned,PropagateAtLaunch=true \
  ResourceId=clebc-prod-workers,ResourceType=auto-scaling-group,Key=k8s.io/cluster-autoscaler/enabled,Value=true,PropagateAtLaunch=true \
  ResourceId=clebc-prod-workers,ResourceType=auto-scaling-group,Key=k8s.io/cluster-autoscaler/clebc-prod,Value=owned,PropagateAtLaunch=true
```

### Verificación Cluster Autoscaler

```bash
# Logs
kubectl logs -n kube-system -l app=cluster-autoscaler -f

# Ver nodos
kubectl get nodes -L node.kubernetes.io/instance-type,topology.kubernetes.io/zone

# Ver pods pendientes (trigger scale-up)
kubectl get pods -A --field-selector=status.phase=Pending

# Simular escala
kubectl scale deployment backend -n clebc-prod --replicas=50
# Verificar que añade nodos
watch kubectl get nodes
```

---

## 4. Escalado Vertical (Vertical Pod Autoscaler)

### VPA para Backend (Recomendaciones)

```yaml
# vpa-backend.yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: backend-vpa
  namespace: clebc-prod
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend
  updatePolicy:
    updateMode: "Auto"  # "Off" para solo recomendaciones
  resourcePolicy:
    containerPolicies:
    - containerName: api
      minAllowed:
        cpu: 250m
        memory: 256Mi
      maxAllowed:
        cpu: 4000m
        memory: 4Gi
      controlledResources: ["cpu", "memory"]
    - containerName: celery-worker
      minAllowed:
        cpu: 250m
        memory: 512Mi
      maxAllowed:
        cpu: 4000m
        memory: 8Gi
```

### Aplicar Recomendaciones VPA

```bash
# Ver recomendaciones (modo Off)
kubectl describe vpa backend-vpa -n clebc-prod

# Output ejemplo:
# Recommended:
#   cpu: 1200m
#   memory: 1.5Gi
# Current:
#   cpu: 500m
#   memory: 512Mi

# Aplicar manualmente (si updateMode: Off)
kubectl patch deployment backend -n clebc-prod -p '{"spec":{"template":{"spec":{"containers":[{"name":"api","resources":{"requests":{"cpu":"1200m","memory":"1.5Gi"},"limits":{"cpu":"2000m","memory":"2Gi"}}}]}}}}'
```

---

## 5. Escalado Base de Datos (PostgreSQL)

### 5.1 Vertical Scaling (Instance Class)

```bash
# CUÁNDO: CPU > 80% sostenido, Connections > 80% max_connections, Latency P95 > 500ms

# 1. Ver métricas actuales
aws rds describe-db-instances --db-instance-identifier clebc-postgres-prod \
  --query 'DBInstances[0].[DBInstanceClass,AllocatedStorage,MaxAllocatedStorage]' --output table

# 2. Modificar instance class (requiere reinicio ~5-10 min)
aws rds modify-db-instance \
  --db-instance-identifier clebc-postgres-prod \
  --db-instance-class db.r6g.2xlarge \
  --apply-immediately

# 3. Verificar
aws rds wait db-instance-available --db-instance-identifier clebc-postgres-prod

# 4. Verificar réplica también (debe ser >= primary)
aws rds modify-db-instance \
  --db-instance-identifier clebc-postgres-replica \
  --db-instance-class db.r6g.xlarge \
  --apply-immediately
```

### 5.2 Storage Autoscaling

```bash
# Configurado en terraform: max_allocated_storage = 2000 (GB)
# Se expande automáticamente cuando > 90% usado

# Verificar estado
aws rds describe-db-instances --db-instance-identifier clebc-postgres-prod \
  --query 'DBInstances[0].[AllocatedStorage,MaxAllocatedStorage,StorageEncrypted]' --output table

# Forzar expansión si urgente
aws rds modify-db-instance \
  --db-instance-identifier clebc-postgres-prod \
  --allocated-storage 1000 \
  --apply-immediately
```

### 5.3 Read Replicas (Escalado Lectura)

```bash
# CUÁNDO: Replica lag > 30s, Read queries > 70% total, Reportes lentos

# 1. Crear nueva read replica
aws rds create-db-instance-read-replica \
  --db-instance-identifier clebc-postgres-replica-02 \
  --source-db-instance-identifier clebc-postgres-prod \
  --db-instance-class db.r6g.large \
  --db-subnet-group-name clebc-private \
  --vpc-security-group-ids sg-xxx \
  --tags Key=Purpose,Value=read-scaling

# 2. Actualizar configuración aplicación (PgBouncer / connection string)
# En External Secrets / ConfigMap:
# READ_REPLICA_ENDPOINTS=replica-01.xxx,replica-02.xxx

# 3. Configurar routing en aplicación (PgBouncer o driver)
# pgbouncer.ini:
# [databases]
# recibos_clebc = host=primary.xxx port=5432
# recibos_clebc_ro = host=replica-01.xxx,replica-02.xxx port=5432

# En código: usar read replica para SELECT, primary para WRITE
```

### 5.4 Connection Pooling (PgBouncer Scaling)

```bash
# Si connections > 80% max_connections
# 1. Aumentar pool size en PgBouncer
kubectl patch configmap pgbouncer-config -n clebc-prod -p '{"data":{"pgbouncer.ini":"[pgbouncer]\npool_mode = transaction\nmax_client_conn = 2000\ndefault_pool_size = 200\nmin_pool_size = 50\nreserve_pool_size = 20\nmax_db_connections = 500\nmax_user_connections = 500"}}'

# 2. Reiniciar PgBouncer
kubectl rollout restart deployment/pgbouncer -n clebc-prod

# 3. Verificar
kubectl exec -n clebc-prod pgbouncer-0 -- psql -U pgbouncer -c "SHOW POOLS;"
```

---

## 6. Escalado Redis (ElastiCache)

### 6.1 Vertical (Node Type)

```bash
# CUÁNDO: Memory > 85%, CPU > 80%, Network > 80%

# 1. Modificar node type (requiere reboot ~5-10 min)
aws elasticache modify-replication-group \
  --replication-group-id clebc-redis-prod \
  --cache-node-type cache.r6g.2xlarge \
  --apply-immediately

# 2. Verificar
aws elasticache wait replication-group-available \
  --replication-group-id clebc-redis-prod

# 3. Verificar memoria
redis-cli -h $ENDPOINT -a $AUTH INFO memory
```

### 6.2 Horizontal (Shards - Cluster Mode)

```bash
# CUÁNDO: Dataset > 50GB, Throughput > 100k ops/sec
# Requiere Cluster Mode enabled (no está en config actual)

# Migración a Cluster Mode:
# 1. Crear nuevo cluster con cluster mode
aws elasticache create-replication-group \
  --replication-group-id clebc-redis-cluster \
  --engine redis \
  --engine-version 7.1 \
  --cache-node-type cache.r6g.xlarge \
  --num-node-groups 4 \
  --replicas-per-node-group 2 \
  --automatic-failover-enabled \
  --multi-az-enabled \
  --cluster-mode enabled \
  --auth-token $REDIS_AUTH

# 2. Migrar datos (redis-cli --cluster reshard o dma)
# 3. Actualizar aplicación para cluster client
# 4. Switch DNS
```

### 6.3 Read Replicas (Ya Configurado: 2 replicas)

```bash
# Verificar lag de réplicas
redis-cli -h $PRIMARY -a $AUTH INFO replication
# master_link_status:up
# slave0:ip=xxx,port=6379,state=online,offset=xxx,lag=0

# Si lag > 100: investigar network / CPU en réplica
```

---

## 7. Escalado de Emergencia (Manual Override)

### Script de Escalado Rápido

```bash
#!/bin/bash
# emergency-scale.sh

set -e

ACTION=${1:-status}  # scale-up, scale-down, status
COMPONENT=${2:-all}  # backend, frontend, workers, pgbouncer, all

case $ACTION in
  scale-up)
    echo "🚀 Emergency Scale UP"
    
    # Backend: max replicas
    kubectl patch hpa backend-hpa -n clebc-prod -p '{"spec":{"maxReplicas":50}}'
    kubectl scale deployment backend -n clebc-prod --replicas=20
    
    # Frontend
    kubectl scale deployment frontend -n clebc-prod --replicas=10
    
    # Workers: aumentar min en KEDA
    kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
      -p '{"spec":{"minReplicaCount":5}}'
    kubectl patch scaledobject celery-email-scaler -n clebc-prod \
      -p '{"spec":{"minReplicaCount":3}}'
    
    # PgBouncer: aumentar pool
    kubectl patch configmap pgbouncer-config -n clebc-prod \
      -p '{"data":{"pgbouncer.ini":"[pgbouncer]\npool_mode = transaction\nmax_client_conn = 2000\ndefault_pool_size = 200\nreserve_pool_size = 50\nmax_db_connections = 500"}}'
    kubectl rollout restart deployment/pgbouncer -n clebc-prod
    
    echo "✅ Scale UP completado"
    ;;
    
  scale-down)
    echo "🔻 Emergency Scale DOWN (volver a normal)"
    
    # Restaurar HPA defaults
    kubectl patch hpa backend-hpa -n clebc-prod -p '{"spec":{"maxReplicas":30}}'
    
    # Restaurar KEDA mins
    kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
      -p '{"spec":{"minReplicaCount":1}}'
    kubectl patch scaledobject celery-email-scaler -n clebc-prod \
      -p '{"spec":{"minReplicaCount":1}}'
    
    # Restaurar PgBouncer
    kubectl patch configmap pgbouncer-config -n clebc-prod \
      -p '{"data":{"pgbouncer.ini":"[pgbouncer]\npool_mode = transaction\nmax_client_conn = 1000\ndefault_pool_size = 100\nreserve_pool_size = 10\nmax_db_connections = 400"}}'
    kubectl rollout restart deployment/pgbouncer -n clebc-prod
    
    echo "✅ Scale DOWN completado"
    ;;
    
  status)
    echo "=== Scaling Status ==="
    echo ""
    echo "--- HPA ---"
    kubectl get hpa -n clebc-prod
    echo ""
    echo "--- KEDA ---"
    kubectl get scaledobjects -n clebc-prod
    echo ""
    echo "--- Replicas Actuales ---"
    kubectl get deployments -n clebc-prod -o custom-columns=NAME:.metadata.name,REPLICAS:.spec.replicas,READY:.status.readyReplicas,AVAILABLE:.status.availableReplicas
    echo ""
    echo "--- Nodos ---"
    kubectl get nodes --no-headers | wc -l
    kubectl top nodes 2>/dev/null || echo "metrics-server no disponible"
    ;;
    
  *)
    echo "Usage: $0 {scale-up|scale-down|status} [component]"
    exit 1
    ;;
esac
```

---

## 8. Escalado Programado (Eventos Conocidos)

### CronJobs para Pre-scaling

```yaml
# k8s/cronjobs/prescale-payroll.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: prescale-payroll-period
  namespace: clebc-prod
spec:
  schedule: "0 8 25 * *"  # Día 25 cada mes a las 08:00 (inicio carga)
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 3
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: k8s-scaler
          containers:
          - name: scaler
            image: bitnami/kubectl:latest
            command:
            - /bin/bash
            - -c
            - |
              # Pre-escalar workers para carga masiva
              kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
                -p '{"spec":{"minReplicaCount":5}}'
              kubectl patch scaledobject celery-email-scaler -n clebc-prod \
                -p '{"spec":{"minReplicaCount":3}}'
              # Pre-escalar backend
              kubectl scale deployment backend -n clebc-prod --replicas=10
              echo "Pre-scaling completado para período de nómina"
          restartPolicy: OnFailure

---
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postscale-payroll-period
  namespace: clebc-prod
spec:
  schedule: "0 20 5 * *"  # Día 5 cada mes a las 20:00 (post-pago)
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: scaler
            image: bitnami/kubectl:latest
            command:
            - /bin/bash
            - -c
            - |
              # Restaurar escalado normal
              kubectl patch scaledobject celery-payroll-scaler -n clebc-prod \
                -p '{"spec":{"minReplicaCount":1}}'
              kubectl patch scaledobject celery-email-scaler -n clebc-prod \
                -p '{"spec":{"minReplicaCount":1}}'
              kubectl scale deployment backend -n clebc-prod --replicas=4
              echo "Post-scaling completado"
          restartPolicy: OnFailure
```

---

## Monitoreo de Escalado

### Alertas de Escalado

```yaml
# prometheus-rules-scaling.yaml
groups:
- name: scaling.alerts
  rules:
  - alert: HPAAtMaxReplicas
    expr: |
      kube_hpa_status_desired_replicas == kube_hpa_spec_max_replicas
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "HPA {{ $labels.hpa }} at max replicas"
      
  - alert: KEDAAtMaxReplicas
    expr: |
      keda_scaledobject_status_desired_replicas == keda_scaledobject_spec_max_replica_count
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "KEDA {{ $labels.scaledobject }} at max replicas"
      
  - alert: ClusterAutoscalerNodeGroupMaxed
    expr: |
      cluster_autoscaler_node_group_max_nodes == cluster_autoscaler_node_group_desired_nodes
    for: 15m
    labels:
      severity: warning
    annotations:
      summary: "Node group {{ $labels.node_group }} at max capacity"
      
  - alert: PodsPendingTooLong
    expr: |
      kube_pod_status_phase{phase="Pending",namespace=~"clebc-.*"} > 0
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "{{ $value }} pods pending > 5min"
      
  - alert: VPARecommendationSignificant
    expr: |
      (vpa_recommended_cpu_cores / vpa_current_cpu_cores > 1.5) or (vpa_recommended_memory_bytes / vpa_current_memory_bytes > 1.5)
    for: 1h
    labels:
      severity: info
    annotations:
      summary: "VPA recommends >50% more resources for {{ $labels.target }}"
```

### Dashboard Escalado

```json
{
  "panels": [
    {
      "title": "HPA Replicas (Actual vs Deseado vs Max)",
      "type": "graph",
      "targets": [
        {"expr": "kube_hpa_status_current_replicas", "legendFormat": "Current"},
        {"expr": "kube_hpa_status_desired_replicas", "legendFormat": "Desired"},
        {"expr": "kube_hpa_spec_max_replicas", "legendFormat": "Max"}
      ]
    },
    {
      "title": "KEDA Workers Queue Depth vs Replicas",
      "type": "graph",
      "targets": [
        {"expr": "celery_queue_length", "legendFormat": "Queue: {{queue}}"},
        {"expr": "keda_scaledobject_status_desired_replicas", "legendFormat": "Replicas: {{scaledobject}}"}
      ]
    },
    {
      "title": "Cluster Nodes Count",
      "type": "stat",
      "targets": [{"expr": "count(kube_node_info)"}]
    },
    {
      "title": "Resource Utilization vs Requests",
      "type": "heatmap",
      "targets": [
        {"expr": "sum(container_cpu_usage_seconds_total) by (pod) / sum(kube_pod_container_resource_requests{resource=\"cpu\"}) by (pod)"}
      ]
    }
  ]
}
```

---

## Capacidad y Planificación

### Cálculo de Capacidad

```python
# capacity_planning.py

# Parámetros actuales
CURRENT = {
    "backend_replicas": 4,
    "cpu_per_replica_request": 0.5,      # cores
    "memory_per_replica_request": 0.5,   # GB
    "rps_per_replica": 100,              # requests/second
    "avg_rps": 250,                      # current
    "peak_rps": 800,                     # historical peak
}

# Crecimiento proyectado
GROWTH = {
    "monthly_users": 1.15,      # 15% mensual
    "monthly_rps": 1.20,        # 20% mensual (más uso por user)
}

def project_capacity(months: int):
    peak_rps = CURRENT["peak_rps"] * (GROWTH["monthly_rps"] ** months)
    replicas_needed = math.ceil(peak_rps / CURRENT["rps_per_replica"])
    cpu_needed = replicas_needed * CURRENT["cpu_per_replica_request"]
    memory_needed = replicas_needed * CURRENT["memory_per_replica_request"]
    
    return {
        "months": months,
        "projected_peak_rps": round(peak_rps),
        "replicas_needed": replicas_needed,
        "cpu_cores": round(cpu_needed, 1),
        "memory_gb": round(memory_needed, 1),
        "nodes_needed_m6i_xlarge": math.ceil((cpu_needed / 4) * 1.3)  # 30% buffer
    }

for m in [0, 3, 6, 12, 24]:
    p = project_capacity(m)
    print(f"Mes {m}: {p['projected_peak_rps']} RPS → {p['replicas_needed']} replicas → {p['nodes_needed_m6i_xlarge']} nodos m6i.xlarge")
```

### Output Ejemplo
```
Mes 0: 800 RPS → 8 replicas → 3 nodos
Mes 3: 1382 RPS → 14 replicas → 5 nodos
Mes 6: 2387 RPS → 24 replicas → 8 nodos
Mes 12: 7116 RPS → 72 replicas → 24 nodos
Mes 24: 63300 RPS → 633 replicas → 206 nodos  # ¡Revisar arquitectura!
```

### Acciones Preventivas

| Horizonte | Acción |
|-----------|--------|
| **0-3 meses** | Aumentar maxReplicas HPA a 30, verificar cluster autoscaler |
| **3-6 meses** | Evaluar migración a instancias larger (m6i.2xlarge), read replicas PG |
| **6-12 meses** | Diseñar sharding BD, migración a cluster mode Redis, CDN para assets |
| **12+ meses** | Re-arquitectura: microservicios, event-driven, multi-region |

---

## Checklist de Escalado

### Pre-Escala
- [ ] Identificar bottleneck real (CPU, Memory, Network, DB, Redis)
- [ ] Verificar que no es bug de aplicación (memory leak, query N+1)
- [ ] Confirmar que HPA/KEDA no están ya escalando
- [ ] Verificar cuotas AWS (EC2, RDS, ElastiCache)
- [ ] Estimar costo incremental

### Durante Escala
- [ ] Monitorear métricas clave cada 2 min
- [ ] Verificar que nuevos pods pasan readiness
- [ ] Confirmar que tráfico se distribuye (no sticky sessions)
- [ ] Verificar logs de nuevos pods (no errores de inicio)

### Post-Escala
- [ ] Confirmar métricas mejoradas (latency, error rate)
- [ ] Documentar en incidente/runbook
- [ ] Programar scale-down automático o manual
- [ ] Actualizar capacity planning
- [ ] Revisar alertas de "at max replicas"