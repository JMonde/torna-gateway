"""API schemas (Pydantic models)."""

from api.schemas.auth import (
    UserCreate,
    UserResponse,
    UserLogin,
    TokenResponse,
    TokenRefresh,
    UserProfile,
)
from api.schemas.api_key import (
    APIKeyResponse,
    APIKeyCreate,
    APIKeyUsage,
)
from api.schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionChunk,
    ChatMessage,
    UsageInfo,
)
from api.schemas.embedding import (
    EmbeddingRequest,
    EmbeddingResponse,
    EmbeddingData,
)
from api.schemas.model import (
    ModelResponse,
    ModelList,
)
from api.schemas.document import (
    DocumentResponse,
    DocumentCreate,
    DocumentList,
)
from api.schemas.rag import (
    RAGQueryRequest,
    RAGQueryResponse,
    RAGSource,
)
from api.schemas.usage import (
    UsageStats,
    UsageSummary,
    UsageByModel,
)
from api.schemas.billing import (
    CostEstimate,
    ProviderPricingResponse,
)
from api.schemas.system import (
    HealthResponse,
    SystemStatus,
    ServiceStatus,
    GPUWorkerStatus,
)

__all__ = [
    # Auth
    "UserCreate",
    "UserResponse",
    "UserLogin",
    "TokenResponse",
    "TokenRefresh",
    "UserProfile",
    # API Key
    "APIKeyResponse",
    "APIKeyCreate",
    "APIKeyUsage",
    # Chat
    "ChatCompletionRequest",
    "ChatCompletionResponse",
    "ChatCompletionChunk",
    "ChatMessage",
    "UsageInfo",
    # Embedding
    "EmbeddingRequest",
    "EmbeddingResponse",
    "EmbeddingData",
    # Model
    "ModelResponse",
    "ModelList",
    # Document
    "DocumentResponse",
    "DocumentCreate",
    "DocumentList",
    # RAG
    "RAGQueryRequest",
    "RAGQueryResponse",
    "RAGSource",
    # Usage
    "UsageStats",
    "UsageSummary",
    "UsageByModel",
    # Billing
    "CostEstimate",
    "ProviderPricingResponse",
    # System
    "HealthResponse",
    "SystemStatus",
    "ServiceStatus",
    "GPUWorkerStatus",
]
