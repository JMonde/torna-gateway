"""API routes."""

from api.routes.auth import router as auth_router
from api.routes.api_keys import router as api_keys_router
from api.routes.chat import router as chat_router
from api.routes.embeddings import router as embeddings_router
from api.routes.models import router as models_router
from api.routes.documents import router as documents_router
from api.routes.rag import router as rag_router
from api.routes.usage import router as usage_router
from api.routes.billing import router as billing_router
from api.routes.health import router as health_router

__all__ = [
    "auth_router",
    "api_keys_router",
    "chat_router",
    "embeddings_router",
    "models_router",
    "documents_router",
    "rag_router",
    "usage_router",
    "billing_router",
    "health_router",
]
