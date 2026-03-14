# Deployment Guide

## Prerequisites

- Kubernetes cluster (1.25+)
- kubectl configured
- Helm 3+ (optional)
- Docker registry access
- SSL certificates (for production)

## Quick Deploy

### 1. Clone and Configure

```bash
git clone https://github.com/your-org/torna-gateway.git
cd torna-gateway

# Copy and edit secrets
cp kubernetes/secrets.yaml kubernetes/secrets.custom.yaml
# Edit secrets.custom.yaml with your values
```

### 2. Create Namespace

```bash
kubectl apply -f kubernetes/namespace.yaml
```

### 3. Apply Secrets

```bash
kubectl apply -f kubernetes/secrets.custom.yaml -n llm-platform
```

### 4. Deploy Infrastructure

```bash
# Redis
kubectl apply -f kubernetes/redis-deployment.yaml

# PostgreSQL
kubectl apply -f kubernetes/postgres-deployment.yaml
```

### 5. Deploy Application

```bash
# API Service
kubectl apply -f kubernetes/api-deployment.yaml

# Frontend
kubectl apply -f kubernetes/frontend-deployment.yaml
```

### 6. Configure Ingress

```bash
kubectl apply -f kubernetes/ingress.yaml
```

### 7. Verify Deployment

```bash
kubectl get pods -n llm-platform
kubectl get services -n llm-platform
kubectl get ingress -n llm-platform
```

## Production Configuration

### Database Migration

For production, use PostgreSQL with pgvector:

```bash
# Update secrets
DATABASE_URL=postgresql+asyncpg://user:pass@postgres-service:5432/torna

# Run migrations
kubectl exec -it deployment/api-service -n llm-platform -- python scripts/migrate.py
```

### vLLM Integration

```bash
# Deploy vLLM
kubectl apply -f kubernetes/vllm-deployment.yaml

# Update API config
INFERENCE_ENGINE=vllm
VLLM_BASE_URL=http://vllm-service:8000
```

### Monitoring Stack

```bash
# Prometheus
kubectl apply -f kubernetes/monitoring/prometheus.yaml

# Grafana
kubectl apply -f kubernetes/monitoring/grafana.yaml
```

## Helm Chart (Optional)

### Install Helm Chart

```bash
helm repo add torna https://charts.torna.dev
helm repo update

helm install torna-gateway torna/torna-gateway \
  --namespace llm-platform \
  --values values.yaml
```

### Values Configuration

```yaml
# values.yaml
replicaCount: 3

image:
  repository: torna-gateway/api
  tag: latest

resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 250m
    memory: 256Mi

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70

database:
  type: postgresql
  host: postgres-service
  port: 5432

redis:
  enabled: true
  host: redis-service
  port: 6379

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: api.torna.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: torna-tls
      hosts:
        - api.torna.example.com
```

## GPU Configuration

### NVIDIA GPU Setup

```yaml
# Add to api-deployment.yaml
spec:
  template:
    spec:
      containers:
        - name: api
          # ... existing config ...
      
      # For GPU workers
      - name: gpu-worker
        image: torna-gateway/gpu-worker:latest
        resources:
          limits:
            nvidia.com/gpu: 1
```

### KEDA Autoscaling

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: gpu-worker-scaler
  namespace: llm-platform
spec:
  scaleTargetRef:
    name: gpu-worker
  minReplicaCount: 1
  maxReplicaCount: 10
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://prometheus:9090
        metricName: queue_depth
        query: sum(redis_queue_length)
        threshold: '10'
```

## Backup & Recovery

### Database Backup

```bash
# PostgreSQL backup
kubectl exec postgres-0 -n llm-platform -- pg_dump -U torna torna > backup.sql

# Restore
kubectl exec -i postgres-0 -n llm-platform -- psql -U torna < backup.sql
```

### Volume Snapshots

```yaml
apiVersion: snapshot.storage.k8s.io/v1
kind: VolumeSnapshot
metadata:
  name: postgres-snapshot
  namespace: llm-platform
spec:
  volumeSnapshotClassName: csi-volumesnapshotclass
  source:
    persistentVolumeClaimName: postgres-pvc
```

## Monitoring

### Prometheus Queries

```promql
# Request rate
rate(http_requests_total[5m])

# Latency percentiles
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
rate(http_requests_total{status=~"5.."}[5m])

# Token throughput
rate(tokens_processed_total[5m])

# GPU memory usage
gpu_memory_used_bytes / gpu_memory_total_bytes
```

### Alert Rules

```yaml
groups:
  - name: torna-alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        annotations:
          summary: High error rate detected
      
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
        for: 5m
        annotations:
          summary: High latency detected
      
      - alert: GPUHighMemory
        expr: gpu_memory_used_bytes / gpu_memory_total_bytes > 0.9
        for: 5m
        annotations:
          summary: GPU memory usage above 90%
```

## Troubleshooting

### Check Pod Status

```bash
kubectl get pods -n llm-platform
kubectl describe pod <pod-name> -n llm-platform
kubectl logs <pod-name> -n llm-platform
```

### Database Connection Issues

```bash
kubectl exec -it deployment/api-service -n llm-platform -- env | grep DATABASE
kubectl exec -it postgres-0 -n llm-platform -- psql -U torna -c "SELECT 1"
```

### Scale Manually

```bash
kubectl scale deployment api-service -n llm-platform --replicas=5
```

### Rolling Restart

```bash
kubectl rollout restart deployment/api-service -n llm-platform
```
