# Architecture Documentation

## Overview

Torna Gateway is a production-grade LLM inference platform designed with scalability, reliability, and extensibility in mind.

## System Components

### 1. API Gateway Layer

**Purpose**: Entry point for all client requests

**Responsibilities**:
- SSL termination
- Rate limiting
- Load balancing
- Request routing

**Technologies**:
- Traefik (production)
- Nginx (alternative)
- Kubernetes Ingress

### 2. API Service (FastAPI)

**Purpose**: Core business logic and API endpoints

**Structure**:
```
api/
├── main.py              # Application entry point
├── core/
│   ├── config.py        # Configuration management
│   ├── database.py      # Database connection
│   └── exceptions.py    # Custom exceptions
├── models/              # SQLAlchemy ORM models
├── schemas/             # Pydantic schemas
├── routes/              # API endpoints
└── services/            # Business logic
    ├── auth.py          # Authentication service
    ├── rate_limiter.py  # Rate limiting
    └── mock_*.py        # Mock services for dev
```

**Key Features**:
- JWT authentication
- API key management
- Rate limiting (token bucket)
- Request validation
- Token accounting
- Cost tracking

### 3. Task Queue (Redis)

**Purpose**: Asynchronous job processing

**Responsibilities**:
- Job queue management
- Result backend
- Caching layer

**Flow**:
```
API Request → Redis Queue → GPU Worker → Result
```

### 4. Inference Server (vLLM)

**Purpose**: High-performance LLM inference

**Features**:
- Continuous batching
- PagedAttention
- CUDA graph support
- OpenAI-compatible API

**Models Supported**:
- Mistral 7B
- Llama 2/3
- Mixtral 8x7B
- Custom models

### 5. GPU Workers

**Purpose**: Model execution

**Architecture**:
- Multiple workers per GPU
- Model loading/unloading
- Memory management
- Health monitoring

### 6. Vector Database (RAG)

**Purpose**: Semantic search for RAG

**Implementation**:
- PostgreSQL + pgvector
- Alternative: Qdrant, Chroma

**Pipeline**:
```
Document → Chunking → Embedding → Vector Store
Query → Embedding → Similarity Search → Context → LLM
```

### 7. Monitoring Stack

**Components**:
- **Prometheus**: Metrics collection
- **Grafana**: Dashboards and visualization
- **AlertManager**: Alerting

**Key Metrics**:
- Request rate
- Latency (p50, p95, p99)
- Token throughput
- GPU memory usage
- Queue size
- Error rate

## Data Flow

### Chat Completion Flow

```
1. Client Request
   ↓
2. API Gateway (rate limiting, auth)
   ↓
3. FastAPI (validation, token accounting)
   ↓
4. Redis Queue (async processing)
   ↓
5. GPU Worker (model inference)
   ↓
6. Result Storage
   ↓
7. Response to Client (streaming)
```

### RAG Flow

```
1. Document Upload
   ↓
2. Text Extraction
   ↓
3. Chunking
   ↓
4. Embedding Generation
   ↓
5. Vector Store
   
--- Query Phase ---

6. User Query
   ↓
7. Query Embedding
   ↓
8. Vector Search (cosine similarity)
   ↓
9. Context Retrieval
   ↓
10. LLM Generation with Context
   ↓
11. Response with Sources
```

## Security

### Authentication

1. **JWT Tokens**
   - Access tokens (30 min)
   - Refresh tokens (7 days)
   - Token blacklist for logout

2. **API Keys**
   - SHA-256 hashed storage
   - Prefix for identification
   - Permissions-based access
   - Rate limiting per key

### Authorization

- Role-based access control (RBAC)
- Permission-based API key access
- User isolation for resources

## Scalability

### Horizontal Scaling

- Multiple API service replicas
- HPA based on CPU/memory
- Redis Cluster for queue
- PostgreSQL read replicas

### GPU Scaling

- KEDA for GPU-based autoscaling
- Multiple GPU nodes
- Model parallelism support

## Deployment

### Development

```bash
docker-compose up -d
```

### Production (Kubernetes)

```bash
kubectl apply -f kubernetes/
```

### Configuration Management

- Environment variables
- Kubernetes ConfigMaps
- Kubernetes Secrets
- Helm charts (optional)

## Extensibility

### Adding New Models

1. Update model registry
2. Configure vLLM
3. Update pricing table
4. Deploy

### Adding New Providers

1. Implement provider adapter
2. Add authentication flow
3. Configure routing
4. Update pricing

### Alternative Orchestrators

The architecture supports:
- Kubernetes (primary)
- Docker Swarm (alternative)
- HashiCorp Nomad (future)

## Performance Optimization

### Caching

- Redis for session storage
- Embedding cache
- Response cache for repeated queries

### Database Optimization

- Connection pooling
- Query optimization
- Indexes on frequently queried columns
- Materialized views for analytics

### Inference Optimization

- vLLM continuous batching
- Model quantization
- GPU memory optimization
- Request coalescing

## Monitoring & Observability

### Logging

- Structured JSON logs
- Correlation IDs
- Log aggregation (ELK/Loki)

### Tracing

- OpenTelemetry integration
- Distributed tracing
- Performance profiling

### Alerting

- Error rate thresholds
- Latency SLOs
- Resource utilization
- Queue backlog
