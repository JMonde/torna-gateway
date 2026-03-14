"""Embedding routes (OpenAI-compatible)."""

from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from api.core.database import get_db
from api.core.exceptions import (
    AuthenticationException,
    ValidationException,
)
from api.models.api_key import APIKey
from api.models.model import Model
from api.schemas.embedding import (
    EmbeddingRequest,
    EmbeddingResponse,
    EmbeddingData,
    UsageInfo,
)
from api.services.mock_inference import mock_inference_service
from api.services.rate_limiter import check_api_key_rate_limit
from api.routes.chat import get_api_key_from_header, validate_model, calculate_cost

router = APIRouter(tags=["Embeddings"])


@router.post("/v1/embeddings")
async def create_embeddings(
    request: EmbeddingRequest,
    api_key: APIKey = Depends(get_api_key_from_header),
    db: AsyncSession = Depends(get_db),
):
    """Create embeddings (OpenAI-compatible)."""
    # Check rate limit
    await check_api_key_rate_limit(db, api_key)
    
    # Check permissions
    if not api_key.permissions.get("embeddings", True):
        raise ValidationException(
            message="API key does not have embeddings permission",
            status_code=403,
        )
    
    # Validate model
    model = await validate_model(request.model, db)
    
    # Generate embeddings
    response = await mock_inference_service.embeddings(
        input=request.input,
        model=request.model,
    )
    
    # Calculate cost
    input_tokens = response["usage"]["prompt_tokens"]
    cost = calculate_cost(input_tokens, 0, model)
    
    # Update API key last used
    api_key.last_used_at = datetime.now(timezone.utc)
    await db.commit()
    
    return EmbeddingResponse(**response)
