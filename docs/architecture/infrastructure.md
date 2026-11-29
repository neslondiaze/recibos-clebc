# Arquitectura de Infraestructura

Despliegue, redes, seguridad y operaciones del Sistema CLEBC.

## Topología de Red

```mermaid
graph TB
    subgraph "Internet"
        USERS[Usuarios\nEmpleados + Admins]
        WEBHOOKS[Webhooks\nSistemas externos]
    end

    subgraph "DMZ / Edge"
        CF[CloudFlare\nCDN + WAF + DDoS]
        DNS[Route53 / CloudFlare DNS]
    end

    subgraph "VPC Privada (10.0.0.0/16)"
        subgraph "Public Subnets (10.0.0.0/24, 10.0.1.0/24)"
            NAT[NAT Gateway\nHA Multi-AZ]
            ALB[Application Load Balancer\nPublic]
        end

        subgraph "Private Subnets App (10.0.10.0/24, 10.0.11.0/24)"
            K8S_WORKERS[K8s Worker Nodes\nAuto Scaling Group]
        end

        subgraph "Private Subnets Data (10.0.20.0/24, 10.0.21.0/24)"
            PG_PRIMARY[PostgreSQL Primary\nMulti-AZ]
            PG_STANDBY[PostgreSQL Standby\nRead Replica]
            REDIS_PRIMARY[Redis Primary\nCluster Mode]
            REDIS_REPLICA[Redis Replicas\nx2]
            MINIO[MinIO Cluster\n4 Nodes Distributed]
        end

        subgraph "Private Subnets Mgmt (10.0.30.0/24)"
            BASTION[Bastion Host\nSSM Only]
            MONITORING[Prometheus + Grafana\nLoki + Tempo]
            CI_RUNNERS[GitHub Actions\nSelf-hosted Runners]
        end
    end

    subgraph "Servicios AWS/GCP"
        S3_BACKUP[S3 / GCS\nBackups + WAL Archive]
        SES[SES / SendGrid\nEmail Transaccional]
        SM[Secrets Manager\nVault]
        CW[CloudWatch\nLogs + Metrics]
    end

    USERS --> CF
    CF --> DNS
    DNS --> ALB
    ALB --> K8S_WORKERS
    K8S_WORKERS --> PG_PRIMARY
    K8S_WORKERS --> REDIS_PRIMARY
    K8S_WORKERS --> MINIO
    K8S_WORKERS --> NAT
    NAT --> S3_BACKUP
    NAT --> SES
    NAT --> SM
    PG_PRIMARY --> PG_STANDBY
    PG_PRIMARY --> S3_BACKUP
    REDIS_PRIMARY --> REDIS_REPLICA
    MINIO --> S3_BACKUP
    MONITORING --> CW
    WEBHOOKS --> ALB
```

## Kubernetes (EKS/GKE/AKS)

### Cluster Specs

| Componente | Configuración |
|------------|---------------|
| **Control Plane** | Managed (EKS/GKE), 3 AZs |
| **Worker Nodes** | `m6i.xlarge` (4 vCPU, 16 GB) - Spot + On-Demand mix |
| **Auto Scaling** | Cluster Autoscaler + KEDA (event-driven) |
| **CNI** | VPC CNI + Calico (Network Policies) |
| **CSI** | EBS CSI Driver (gp3) + EFS CSI (shared) |
| **Ingress** | ALB Ingress Controller + cert-manager |
| **Service Mesh** | Istio (mTLS, traffic management) - opcional |

### Node Groups

```yaml
# node-groups.yaml
nodeGroups:
  - name: general
    instanceType: m6i.xlarge
    desiredCapacity: 3
    minSize: 2
    maxSize: 20
    labels:
      workload: general
    taints:
      - key: "workload"
        value: "general"
        effect: "NoSchedule"
    iam:
      withAddonPolicies:
        autoScaler: true
        ebs: true
        efs: true
        cloudWatch: true

  - name: workers
    instanceType: m6i.large
    desiredCapacity: 2
    minSize: 1
    maxSize: 10
    labels:
      workload: background
    taints:
      - key: "workload"
        value: "background"
        effect: "NoSchedule"
    spot: true  # Spot instances para workers batch

  - name: memory-optimized
    instanceType: r6i.xlarge
    desiredCapacity: 1
    minSize: 0
    maxSize: 5
    labels:
      workload: memory-intensive
    taints:
      - key: "workload"
        value: "memory-intensive"
        effect: "NoSchedule"
```

### Namespaces

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: clebc-prod
  labels:
    environment: production
    team: platform
---
apiVersion: v1
kind: Namespace
metadata:
  name: clebc-staging
  labels:
    environment: staging
    team: platform
---
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
  labels:
    team: platform
---
apiVersion: v1
kind: Namespace
metadata:
  name: ingress-nginx
---
apiVersion: v1
kind: Namespace
metadata:
  name: cert-manager
---
apiVersion: v1
kind: Namespace
metadata:
  name: external-secrets
```

### Deployments Principales

```yaml
# frontend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: clebc-prod
spec:
  replicas: 3
  selector:
    matchLabels:
      app: frontend
  template:
    metadata:
      labels:
        app: frontend
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "3000"
    spec:
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchExpressions:
                - key: app
                  operator: In
                  values:
                  - frontend
              topologyKey: kubernetes.io/hostname
      containers:
      - name: frontend
        image: ghcr.io/clebc/recibos-frontend:v1.2.3
        ports:
        - containerPort: 3000
        resources:
          requests:
            cpu: "250m"
            memory: "256Mi"
          limits:
            cpu: "1000m"
            memory: "512Mi"
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 3000
          initialDelaySeconds: 5
          periodSeconds: 10
        envFrom:
        - configMapRef:
            name: frontend-config
        - secretRef:
            name: frontend-secrets
---
# backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: clebc-prod
spec:
  replicas: 4
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
    spec:
      containers:
      - name: api
        image: ghcr.io/clebc/recibos-backend:v1.2.3
        ports:
        - containerPort: 8000
        resources:
          requests:
            cpu: "500m"
            memory: "512Mi"
          limits:
            cpu: "2000m"
            memory: "1Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 15
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        envFrom:
        - configMapRef:
            name: backend-config
        - secretRef:
            name: backend-secrets
      - name: celery-worker
        image: ghcr.io/clebc/recibos-backend:v1.2.3
        command: ["celery", "-A", "app.tasks", "worker", "--loglevel=info", "-Q", "payroll,email,reports"]
        resources:
          requests:
            cpu: "500m"
            memory: "1Gi"
          limits:
            cpu: "2000m"
            memory: "2Gi"
        envFrom:
        - configMapRef:
            name: backend-config
        - secretRef:
            name: backend-secrets
```

### HPA (Horizontal Pod Autoscaler)

```yaml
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
  maxReplicas: 20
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
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 50
        periodSeconds: 30
      - type: Pods
        value: 4
        periodSeconds: 30
      selectPolicy: Max
```

### KEDA (Event-driven scaling para workers)

```yaml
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
  maxReplicaCount: 10
  triggers:
  - type: prometheus
    metadata:
      serverAddress: http://prometheus.monitoring:9090
      metricName: celery_queue_length
      query: celery_queue_length{queue="payroll"}
      threshold: "10"
      authModes: "none"
```

---

## Base de Datos (PostgreSQL)

### RDS / Cloud SQL Config

```yaml
# terraform/rds.tf
resource "aws_db_instance" "primary" {
  identifier             = "clebc-postgres-prod"
  engine                 = "postgres"
  engine_version         = "15.5"
  instance_class         = "db.r6g.xlarge"  # 4 vCPU, 32 GB RAM
  allocated_storage      = 500
  max_allocated_storage  = 2000
  storage_type           = "gp3"
  storage_encrypted      = true
  kms_key_id             = aws_kms_key.rds.arn
  
  db_name                = "recibos_clebc"
  username               = "clebc_admin"
  password               = random_password.db.result
  port                   = 5432
  
  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = aws_db_subnet_group.private.name
  
  multi_az               = true
  publicly_accessible    = false
  
  backup_retention_period = 30
  backup_window          = "03:00-04:00"
  maintenance_window     = "mon:04:00-mon:05:00"
  
  performance_insights_enabled = true
  monitoring_interval     = 60
  monitoring_role_arn     = aws_iam_role.rds_monitoring.arn
  
  deletion_protection    = true
  skip_final_snapshot    = false
  final_snapshot_identifier = "clebc-prod-final-${formatdate("YYYY-MM-DD", timestamp())}"
  
  # Parámetros optimizados
  parameter_group_name   = aws_db_parameter_group.pg15.name
  
  tags = {
    Environment = "production"
    Application = "clebc-recibos"
  }
}

# Read Replica
resource "aws_db_instance" "replica" {
  replicate_source_db    = aws_db_instance.primary.identifier
  instance_class         = "db.r6g.large"
  monitoring_interval    = 60
  performance_insights_enabled = true
}
```

### Parameter Group (Optimizado)

```ini
# postgresql-15-optimized
shared_buffers = 8GB                    # 25% RAM
effective_cache_size = 24GB             # 75% RAM
work_mem = 64MB                         # Por operación
maintenance_work_mem = 1GB
max_connections = 500                   # Con PgBouncer
max_parallel_workers_per_gather = 4
max_parallel_workers = 8
wal_buffers = 64MB
checkpoint_completion_target = 0.9
wal_writer_delay = 10ms
effective_io_concurrency = 200          # gp3 IOPS
random_page_cost = 1.1                  # SSD
seq_page_cost = 1.0
log_min_duration_statement = 1000       # Log slow queries > 1s
log_checkpoints = on
log_connections = on
log_disconnections = on
log_lock_waits = on
temp_file_limit = 10GB
idle_in_transaction_session_timeout = 30000
statement_timeout = 30000
```

### PgBouncer (Connection Pooling)

```yaml
# pgbouncer-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: pgbouncer-config
  namespace: clebc-prod
data:
  pgbouncer.ini: |
    [databases]
    recibos_clebc = host=clebc-postgres-prod.cluster-xyz.us-east-1.rds.amazonaws.com port=5432 dbname=recibos_clebc
    
    [pgbouncer]
    pool_mode = transaction
    max_client_conn = 1000
    default_pool_size = 100
    min_pool_size = 20
    reserve_pool_size = 10
    reserve_pool_timeout = 5
    max_db_connections = 400
    max_user_connections = 400
    
    auth_type = md5
    auth_file = /etc/pgbouncer/userlist.txt
    
    admin_users = clebc_admin
    stats_users = clebc_monitor
    
    log_connections = 1
    log_disconnections = 1
    log_pooler_errors = 1
    
    ignore_startup_parameters = extra_float_digits
    
    # TLS
    server_tls_sslmode = require
    client_tls_sslmode = require
```

---

## Redis (ElastiCache / Memorystore)

### Configuración Cluster Mode

```yaml
# terraform/elasticache.tf
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "clebc-redis-prod"
  engine                     = "redis"
  engine_version             = "7.1"
  node_type                  = "cache.r6g.xlarge"  # 4 vCPU, 32 GB
  number_cache_clusters      = 3  # 1 primary + 2 replicas
  automatic_failover_enabled = true
  multi_az_enabled           = true
  
  port                       = 6379
  parameter_group_name       = aws_elasticache_parameter_group.redis7.name
  
  subnet_group_name          = aws_elasticache_subnet_group.private.name
  security_group_ids         = [aws_security_group.redis.id]
  
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token_enabled         = true
  auth_token                 = random_password.redis_auth.result
  
  snapshot_retention_limit   = 14
  snapshot_window            = "03:00-05:00"
  maintenance_window         = "tue:04:00-tue:05:00"
  
  tags = {
    Environment = "production"
  }
}

# Parameter Group
resource "aws_elasticache_parameter_group" "redis7" {
  name   = "clebc-redis7"
  family = "redis7"
  
  parameter {
    name  = "maxmemory-policy"
    value = "allkeys-lru"
  }
  parameter {
    name  = "timeout"
    value = "300"
  }
  parameter {
    name  = "tcp-keepalive"
    value = "60"
  }
  parameter {
    name  = "lazyfree-lazy-eviction"
    value = "yes"
  }
  parameter {
    name  = "lazyfree-lazy-expire"
    value = "yes"
  }
}
```

---

## Object Storage (MinIO / S3)

### MinIO en Kubernetes (Operator)

```yaml
# minio-tenant.yaml
apiVersion: minio.min.io/v2
kind: Tenant
metadata:
  name: clebc-minio
  namespace: minio-operator
spec:
  image: minio/minio:RELEASE.2024-01-16T16-07-38Z
  pools:
  - name: pool-0
    servers: 4
    volumesPerServer: 4
    size: 500Gi
    storageClassName: gp3
  configuration:
    name: clebc-minio-config
  certification:
    name: clebc-minio-certs
  console:
    image: minio/console:v0.27.0
  requestAutoCert: true
```

### Buckets y Políticas

```yaml
# buckets.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: minio-buckets
  namespace: clebc-prod
data:
  buckets.yaml: |
    buckets:
    - name: clebc-receipts
      policy: private
      versioning: true
      lifecycle:
        - action: Transition
          days: 30
          storageClass: STANDARD_IA
        - action: Transition
          days: 365
          storageClass: GLACIER
        - action: Expiration
          days: 2555  # 7 años legal
      cors:
        - allowedOrigins: ["https://recibos.clebc.cl"]
          allowedMethods: ["GET", "HEAD"]
          maxAgeSeconds: 3600
    
    - name: clebc-documents
      policy: private
      versioning: true
      lifecycle:
        - action: Expiration
          days: 2555
    
    - name: clebc-reports
      policy: private
      versioning: false
      lifecycle:
        - action: Expiration
          days: 365
    
    - name: clebc-templates
      policy: public-read
      versioning: true
    
    - name: clebc-exports
      policy: private
      versioning: false
      lifecycle:
        - action: Expiration
          days: 7
```

---

## CI/CD Pipeline (GitHub Actions)

### Workflow Principal

```yaml
# .github/workflows/ci-cd.yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  release:
    types: [published]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  # ==========================================
  # LINT & TEST
  # ==========================================
  lint-test:
    name: Lint & Test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      # Backend
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'
      
      - name: Install backend deps
        run: |
          cd backend
          pip install -r requirements.txt -r requirements-dev.txt
      
      - name: Run backend lint
        run: |
          cd backend
          ruff check .
          black --check .
          mypy app/
      
      - name: Run backend tests
        run: |
          cd backend
          pytest --cov=app --cov-report=xml --cov-fail-under=80
      
      # Frontend
      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install frontend deps
        run: |
          cd frontend
          npm ci
      
      - name: Run frontend lint
        run: |
          cd frontend
          npm run lint
      
      - name: Run frontend tests
        run: |
          cd frontend
          npm run test -- --coverage --coverageThreshold=80
      
      - name: Build Storybook
        run: |
          cd frontend
          npm run build-storybook

  # ==========================================
  # SECURITY SCAN
  # ==========================================
  security:
    name: Security Scan
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'
      
      - name: Upload Trivy results to GitHub Security
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: 'trivy-results.sarif'
      
      - name: Run Snyk
        uses: snyk/actions/node@master
        with:
          command: test
          args: --severity-threshold=high

  # ==========================================
  # BUILD IMAGES
  # ==========================================
  build:
    name: Build & Push Images
    needs: [lint-test, security]
    runs-on: ubuntu-latest
    if: github.event_name != 'pull_request'
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Login to GHCR
        uses: docker/login-action@v3
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      # Backend
      - name: Build backend
        uses: docker/build-push-action@v5
        with:
          context: ./backend
          push: true
          tags: |
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-backend:${{ github.sha }}
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-backend:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max
          platforms: linux/amd64,linux/arm64
      
      # Frontend
      - name: Build frontend
        uses: docker/build-push-action@v5
        with:
          context: ./frontend
          push: true
          tags: |
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-frontend:${{ github.sha }}
            ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-frontend:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max
          platforms: linux/amd64,linux/arm64

  # ==========================================
  # DEPLOY STAGING
  # ==========================================
  deploy-staging:
    name: Deploy Staging
    needs: build
    if: github.ref == 'refs/heads/develop'
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - uses: actions/checkout@v4
      
      - name: Deploy to Staging
        uses: azure/k8s-set-context@v1
        with:
          kubeconfig: ${{ secrets.KUBECONFIG_STAGING }}
      
      - name: Update image tags
        run: |
          cd k8s/overlays/staging
          kustomize edit set image \
            ghcr.io/clebc/recibos-backend=ghcr.io/clebc/recibos-backend:${{ github.sha }} \
            ghcr.io/clebc/recibos-frontend=ghcr.io/clebc/recibos-frontend:${{ github.sha }}
          kustomize build . | kubectl apply -f -
      
      - name: Wait for rollout
        run: |
          kubectl rollout status deployment/backend -n clebc-staging --timeout=300s
          kubectl rollout status deployment/frontend -n clebc-staging --timeout=300s
      
      - name: Run smoke tests
        run: |
          curl -f https://staging.recibos.clebc.cl/health
          curl -f https://api-staging.recibos.clebc.cl/health

  # ==========================================
  # DEPLOY PRODUCTION
  # ==========================================
  deploy-production:
    name: Deploy Production
    needs: build
    if: github.event_name == 'release' && github.event.action == 'published'
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      
      - name: Deploy to Production (Blue/Green)
        run: |
          # Usar ArgoCD para deploy progresivo
          argocd app set clebc-prod --parameter backend.image.tag=${{ github.sha }}
          argocd app set clebc-prod --parameter frontend.image.tag=${{ github.sha }}
          argocd app sync clebc-prod --prune --auto-prune
      
      - name: Verify deployment
        run: |
          # Health checks
          for i in {1..10}; do
            if curl -f https://recibos.clebc.cl/health && curl -f https://api.recibos.clebc.cl/health; then
              echo "Deployment healthy"
              exit 0
            fi
            sleep 30
          done
          exit 1
      
      - name: Notify success
        uses: slackapi/slack-github-action@v1.24.0
        with:
          payload: |
            {
              "text": "✅ Deploy Production v${{ github.event.release.tag_name }} completado",
              "blocks": [
                {"type": "section", "text": {"type": "mrkdwn", "text": "*Deploy Production Exitoso*\nVersion: ${{ github.event.release.tag_name }}\nCommit: ${{ github.sha }}"}}
              ]
            }
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK }}
```

---

## Monitoreo y Observabilidad

### Prometheus Rules

```yaml
# prometheus-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: clebc-alerts
  namespace: monitoring
spec:
  groups:
  - name: clebc.infrastructure
    rules:
    - alert: HighCPUUsage
      expr: |
        sum(rate(container_cpu_usage_seconds_total{namespace=~"clebc-.*"}[5m])) by (pod)
        / sum(container_spec_cpu_quota/container_spec_cpu_period) by (pod) > 0.85
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "High CPU usage on {{ $labels.pod }}"
        
    - alert: HighMemoryUsage
      expr: |
        (container_memory_working_set_bytes{namespace=~"clebc-.*"} 
        / container_spec_memory_limit_bytes) > 0.85
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "High memory usage on {{ $labels.pod }}"
        
    - alert: PodRestartLoop
      expr: |
        increase(kube_pod_container_status_restarts_total{namespace=~"clebc-.*"}[15m]) > 3
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "Pod {{ $labels.pod }} restarting frequently"
        
    - alert: PersistentVolumeUsageHigh
      expr: |
        (kubelet_volume_stats_used_bytes / kubelet_volume_stats_capacity_bytes) > 0.85
      for: 15m
      labels:
        severity: warning
      annotations:
        summary: "PVC {{ $labels.persistentvolumeclaim }} usage > 85%"

  - name: clebc.application
    rules:
    - alert: APIHighLatency
      expr: |
        histogram_quantile(0.95, 
          sum(rate(http_request_duration_seconds_bucket{namespace="clebc-prod",app="backend"}[5m])) by (le)
        ) > 1
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "API P95 latency > 1s"
        
    - alert: APIHighErrorRate
      expr: |
        sum(rate(http_requests_total{namespace="clebc-prod",app="backend",status=~"5.."}[5m]))
        / sum(rate(http_requests_total{namespace="clebc-prod",app="backend"}[5m])) > 0.05
      for: 2m
      labels:
        severity: critical
      annotations:
        summary: "API 5xx error rate > 5%"
        
    - alert: QueueBacklog
      expr: |
        celery_queue_length{queue=~"payroll|email|reports"} > 500
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Celery queue {{ $labels.queue }} backlog > 500"
        
    - alert: ReceiptGenerationFailed
      expr: |
        increase(payroll_receipts_generated_total{status="failed"}[15m]) > 0
      for: 1m
      labels:
        severity: critical
      annotations:
        summary: "Receipt generation failures detected"
        
    - alert: DatabaseConnectionsHigh
      expr: |
        pg_stat_database_numbackends / pg_settings_max_connections > 0.8
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "PostgreSQL connections > 80%"
        
    - alert: RedisMemoryHigh
      expr: |
        redis_memory_used_bytes / redis_memory_max_bytes > 0.85
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Redis memory usage > 85%"
```

### Grafana Dashboards

```json
{
  "dashboard": {
    "title": "CLEBC - System Overview",
    "tags": ["clebc", "overview"],
    "timezone": "America/Santiago",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {"expr": "sum(rate(http_requests_total{namespace=~\"clebc-.*\"}[5m])) by (app, status)"}
        ]
      },
      {
        "title": "Latency P50/P95/P99",
        "type": "graph",
        "targets": [
          {"expr": "histogram_quantile(0.50, sum(rate(http_request_duration_seconds_bucket{namespace=~\"clebc-.*\"}[5m])) by (le, app))"},
          {"expr": "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{namespace=~\"clebc-.*\"}[5m])) by (le, app))"},
          {"expr": "histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket{namespace=~\"clebc-.*\"}[5m])) by (le, app))"}
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {"expr": "sum(rate(http_requests_total{namespace=~\"clebc-.*\",status=~\"5..\"}[5m])) by (app) / sum(rate(http_requests_total{namespace=~\"clebc-.*\"}[5m])) by (app)"}
        ]
      },
      {
        "title": "Active Users",
        "type": "stat",
        "targets": [
          {"expr": "count(count by (user_id) (increase(http_requests_total{namespace=~\"clebc-.*\"}[1h])))"}
        ]
      }
    ]
  }
}
```

---

## Secrets Management

### External Secrets Operator

```yaml
# external-secret.yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: backend-secrets
  namespace: clebc-prod
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secretsmanager
    kind: ClusterSecretStore
  target:
    name: backend-secrets
    creationPolicy: Owner
  data:
  - secretKey: POSTGRES_PASSWORD
    remoteRef:
      key: clebc/prod/postgres
      property: password
  - secretKey: JWT_SECRET
    remoteRef:
      key: clebc/prod/auth
      property: jwt_secret
  - secretKey: SECRET_KEY
    remoteRef:
      key: clebc/prod/auth
      property: secret_key
  - secretKey: REDIS_AUTH_TOKEN
    remoteRef:
      key: clebc/prod/redis
      property: auth_token
  - secretKey: S3_ACCESS_KEY
    remoteRef:
      key: clebc/prod/s3
      property: access_key
  - secretKey: S3_SECRET_KEY
    remoteRef:
      key: clebc/prod/s3
      property: secret_key
  - secretKey: SMTP_PASSWORD
    remoteRef:
      key: clebc/prod/smtp
      property: password
  - secretKey: ENCRYPTION_KEY
    remoteRef:
      key: clebc/prod/encryption
      property: key
```

### Rotación Automática

```yaml
# rotation.yaml
apiVersion: secrets.hashicorp.com/v1beta1
kind: VaultStaticSecret
metadata:
  name: jwt-secret-rotation
  namespace: clebc-prod
spec:
  type: kv-v2
  path: secret/clebc/prod/auth
  refreshAfter: 720h  # 30 días
  destination:
    name: backend-secrets
    create: true
```

---

## Disaster Recovery

### Runbook: Failover BD

```markdown
# Runbook: PostgreSQL Failover

## Trigger
- Primary DB inaccesible > 2 min
- Alerta: `DatabasePrimaryDown`

## Pasos
1. Verificar estado en AWS Console / CloudWatch
2. Confirmar que Standby está sincronizado (lag < 1s)
3. Promover Standby a Primary:
   ```bash
   aws rds promote-read-replica --db-instance-identifier clebc-postgres-replica
   ```
4. Actualizar DNS / Connection String en External Secrets
5. Verificar conectividad desde pods
6. Recrear Read Replica nueva
7. Notificar al equipo

## Rollback
- Si promoción falla: restaurar desde snapshot más reciente
- RPO: < 5 min (WAL sync)
- RTO: < 15 min
```

### Runbook: Restore from Backup

```markdown
# Runbook: Point-in-Time Recovery

## Trigger
- Corrupción de datos confirmada
- Solicitud legal/auditoría
- Testing programado (mensual)

## Pasos
1. Identificar timestamp objetivo (antes de corrupción)
2. Crear nueva instancia temporal:
   ```bash
   pgbackrest --stanza=demo restore \
     --target-timestamp="2025-01-15 10:30:00" \
     --target-action=promote \
     --db-path=/mnt/restore
   ```
3. Validar integridad datos
4. Exportar tablas afectadas
5. Importar en producción (transacción)
5. Verificar aplicación

## Validación Post-Restore
- [ ] Row counts coinciden
- [ ] Checksums tablas críticas
- [ ] App health checks pasan
- [ ] Smoke tests E2E pasan
```