# API Reference

## Base URL
```
Development: http://localhost:8000
Production: https://api.your-domain.com
```

## Authentication

Most endpoints require authentication using either:

### JWT Token
```bash
Authorization: Bearer <access_token>
```

### API Key
```bash
X-API-Key: <your-api-key>
```

---

## Authentication Endpoints

### Register User
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123",
  "full_name": "John Doe"
}
```

**Response (201)**:
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (200)**:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Refresh Token
```http
POST /api/v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJ..."
}
```

### Get Current User
```http
GET /api/v1/auth/me
Authorization: Bearer <token>
```

---

## API Key Endpoints

### List API Keys
```http
GET /api/v1/api-keys
Authorization: Bearer <token>
```

### Create API Key
```http
POST /api/v1/api-keys
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Production Key",
  "permissions": {
    "chat": true,
    "embeddings": true,
    "rag": true
  },
  "rate_limit_per_minute": 100,
  "rate_limit_per_day": 10000
}
```

### Revoke API Key
```http
DELETE /api/v1/api-keys/{key_id}
Authorization: Bearer <token>
```

### Get API Key Usage
```http
GET /api/v1/api-keys/{key_id}/usage
Authorization: Bearer <token>
```

---

## Chat Completions

### Create Completion
```http
POST /v1/chat/completions
Content-Type: application/json
X-API-Key: <your-api-key>

{
  "model": "mistral-7b",
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Hello!"}
  ],
  "temperature": 0.7,
  "max_tokens": 1024,
  "stream": false
}
```

**Response (200)**:
```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "mistral-7b",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! How can I help you?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 8,
    "total_tokens": 18
  }
}
```

### Streaming Completion
```http
POST /v1/chat/completions
Content-Type: application/json
X-API-Key: <your-api-key>

{
  "model": "mistral-7b",
  "messages": [{"role": "user", "content": "Hello!"}],
  "stream": true
}
```

**Response**: Server-Sent Events stream

---

## Embeddings

### Create Embeddings
```http
POST /v1/embeddings
Content-Type: application/json
X-API-Key: <your-api-key>

{
  "model": "text-embedding-ada-002",
  "input": "The quick brown fox jumps over the lazy dog"
}
```

**Response (200)**:
```json
{
  "object": "list",
  "data": [
    {
      "object": "embedding",
      "index": 0,
      "embedding": [0.0023, -0.0123, ...]
    }
  ],
  "model": "text-embedding-ada-002",
  "usage": {
    "prompt_tokens": 9,
    "total_tokens": 9
  }
}
```

---

## Models

### List Models
```http
GET /v1/models
X-API-Key: <your-api-key>
```

**Response (200)**:
```json
{
  "object": "list",
  "data": [
    {
      "id": "uuid",
      "model_id": "mistral-7b",
      "display_name": "Mistral 7B Instruct",
      "provider": "mock",
      "model_type": "chat",
      "context_length": 8192,
      "input_cost_per_1k_tokens": 0.0005,
      "output_cost_per_1k_tokens": 0.0015,
      "is_active": true,
      "is_default": true,
      "capabilities": {
        "streaming": true,
        "function_calling": false,
        "vision": false
      }
    }
  ]
}
```

---

## Documents (RAG)

### Upload Document
```http
POST /api/v1/documents
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <file>
```

### List Documents
```http
GET /api/v1/documents
Authorization: Bearer <token>
```

### Delete Document
```http
DELETE /api/v1/documents/{doc_id}
Authorization: Bearer <token>
```

---

## RAG Query

### Query with RAG Context
```http
POST /api/v1/rag/query
Authorization: Bearer <token>
Content-Type: application/json

{
  "query": "What is the document about?",
  "model": "mistral-7b",
  "top_k": 5,
  "temperature": 0.7,
  "max_tokens": 1024
}
```

**Response (200)**:
```json
{
  "answer": "The document is about...",
  "sources": [
    {
      "document_id": "uuid",
      "filename": "document.pdf",
      "content": "Relevant excerpt...",
      "score": 0.95
    }
  ],
  "model": "mistral-7b",
  "usage": {
    "prompt_tokens": 150,
    "completion_tokens": 100,
    "total_tokens": 250
  }
}
```

---

## Usage & Billing

### Get Usage Stats
```http
GET /api/v1/usage?days=30
Authorization: Bearer <token>
```

**Response (200)**:
```json
{
  "total_tokens": 100000,
  "total_cost": 15.50,
  "total_requests": 500,
  "by_model": [
    {
      "model_id": "mistral-7b",
      "tokens_total": 80000,
      "cost_usd": 12.00,
      "request_count": 400
    }
  ],
  "by_day": [
    {
      "date": "2024-01-01",
      "model_id": "all",
      "tokens_input": 5000,
      "tokens_output": 3000,
      "tokens_total": 8000,
      "cost_usd": 1.20,
      "request_count": 50
    }
  ]
}
```

### Estimate Cost
```http
GET /api/v1/billing/cost?model=mistral-7b&tokens_input=1000&tokens_output=500
```

### List Provider Pricing
```http
GET /api/v1/billing/providers
```

---

## Health & System

### Health Check
```http
GET /health
```

**Response (200)**:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### System Status
```http
GET /api/v1/system/status
```

**Response (200)**:
```json
{
  "status": "healthy",
  "api_service": {
    "status": "up",
    "latency_ms": 5,
    "last_check": "2024-01-01T00:00:00Z"
  },
  "queue": {
    "status": "up",
    "latency_ms": 2,
    "last_check": "2024-01-01T00:00:00Z"
  },
  "inference": {
    "status": "up",
    "latency_ms": 50,
    "last_check": "2024-01-01T00:00:00Z"
  },
  "vector_db": {
    "status": "up",
    "latency_ms": 10,
    "last_check": "2024-01-01T00:00:00Z"
  },
  "gpu_workers": [
    {
      "worker_id": "gpu-worker-1",
      "status": "idle",
      "model_loaded": "mistral-7b",
      "gpu_memory_used": 8192,
      "gpu_memory_total": 24576,
      "queue_size": 0
    }
  ]
}
```

### Prometheus Metrics
```http
GET /metrics
```

---

## Error Responses

### 400 Bad Request
```json
{
  "error": {
    "type": "validation_error",
    "message": "Invalid input data"
  }
}
```

### 401 Unauthorized
```json
{
  "error": {
    "type": "authentication_error",
    "message": "Invalid or expired token"
  }
}
```

### 403 Forbidden
```json
{
  "error": {
    "type": "authorization_error",
    "message": "Not authorized to access this resource"
  }
}
```

### 404 Not Found
```json
{
  "error": {
    "type": "not_found_error",
    "message": "Resource not found"
  }
}
```

### 409 Conflict
```json
{
  "error": {
    "type": "duplicate_error",
    "message": "Resource already exists"
  }
}
```

### 429 Rate Limit Exceeded
```json
{
  "error": {
    "type": "rate_limit_error",
    "message": "Rate limit exceeded",
    "retry_after": 60
  }
}
```

### 500 Internal Server Error
```json
{
  "error": {
    "type": "internal_error",
    "message": "An internal error occurred"
  }
}
```

---

## Rate Limits

| Tier | Requests/Minute | Requests/Day |
|------|-----------------|--------------|
| Default | 60 | 10,000 |
| Premium | 1000 | 100,000 |
| Enterprise | Custom | Custom |

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 55
X-RateLimit-Reset: 1640000000
```
