"""Model routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid
from decimal import Decimal

from api.core.database import get_db
from api.schemas.model import ModelResponse, ModelList
from api.models.model import Model

router = APIRouter(tags=["Models"])


# Default models for mock mode
DEFAULT_MODELS = [
    {
        "model_id": "mistral-7b",
        "display_name": "Mistral 7B Instruct",
        "provider": "mock",
        "model_type": "chat",
        "context_length": 8192,
        "input_cost_per_1k_tokens": Decimal("0.0005"),
        "output_cost_per_1k_tokens": Decimal("0.0015"),
        "is_active": True,
        "is_default": True,
        "capabilities": {"streaming": True, "function_calling": False, "vision": False},
    },
    {
        "model_id": "llama-13b",
        "display_name": "Llama 2 13B Chat",
        "provider": "mock",
        "model_type": "chat",
        "context_length": 4096,
        "input_cost_per_1k_tokens": Decimal("0.0008"),
        "output_cost_per_1k_tokens": Decimal("0.0016"),
        "is_active": True,
        "is_default": False,
        "capabilities": {"streaming": True, "function_calling": False, "vision": False},
    },
    {
        "model_id": "mixtral-8x7b",
        "display_name": "Mixtral 8x7B Instruct",
        "provider": "mock",
        "model_type": "chat",
        "context_length": 32768,
        "input_cost_per_1k_tokens": Decimal("0.001"),
        "output_cost_per_1k_tokens": Decimal("0.003"),
        "is_active": True,
        "is_default": False,
        "capabilities": {"streaming": True, "function_calling": True, "vision": False},
    },
    {
        "model_id": "gpt-3.5-turbo",
        "display_name": "GPT-3.5 Turbo",
        "provider": "openai",
        "model_type": "chat",
        "context_length": 16385,
        "input_cost_per_1k_tokens": Decimal("0.0015"),
        "output_cost_per_1k_tokens": Decimal("0.002"),
        "is_active": True,
        "is_default": False,
        "capabilities": {"streaming": True, "function_calling": True, "vision": False},
    },
    {
        "model_id": "gpt-4",
        "display_name": "GPT-4 Turbo",
        "provider": "openai",
        "model_type": "chat",
        "context_length": 128000,
        "input_cost_per_1k_tokens": Decimal("0.01"),
        "output_cost_per_1k_tokens": Decimal("0.03"),
        "is_active": True,
        "is_default": False,
        "capabilities": {"streaming": True, "function_calling": True, "vision": True},
    },
    {
        "model_id": "claude-3-haiku",
        "display_name": "Claude 3 Haiku",
        "provider": "anthropic",
        "model_type": "chat",
        "context_length": 200000,
        "input_cost_per_1k_tokens": Decimal("0.00025"),
        "output_cost_per_1k_tokens": Decimal("0.00125"),
        "is_active": True,
        "is_default": False,
        "capabilities": {"streaming": True, "function_calling": True, "vision": True},
    },
    {
        "model_id": "text-embedding-ada-002",
        "display_name": "Text Embedding Ada-002",
        "provider": "openai",
        "model_type": "embedding",
        "context_length": 8191,
        "input_cost_per_1k_tokens": Decimal("0.0001"),
        "output_cost_per_1k_tokens": None,
        "is_active": True,
        "is_default": True,
        "capabilities": {"streaming": False, "function_calling": False, "vision": False},
    },
]


async def get_or_create_default_models(db: AsyncSession) -> List[Model]:
    """Get models from DB or create defaults for mock mode."""
    result = await db.execute(select(Model).where(Model.is_active == True))
    models = result.scalars().all()
    
    if not models:
        # Create default models
        for model_data in DEFAULT_MODELS:
            model = Model(
                id=uuid.uuid4(),
                **model_data,
            )
            db.add(model)
        
        await db.commit()
        
        result = await db.execute(select(Model).where(Model.is_active == True))
        models = result.scalars().all()
    
    return models


@router.get("/v1/models", response_model=ModelList)
async def list_models(
    db: AsyncSession = Depends(get_db),
):
    """List all available models."""
    models = await get_or_create_default_models(db)
    
    return ModelList(
        object="list",
        data=[ModelResponse.model_validate(m) for m in models],
    )


@router.get("/v1/models/{model_id}", response_model=ModelResponse)
async def get_model(
    model_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific model by ID."""
    result = await db.execute(
        select(Model).where(Model.model_id == model_id)
    )
    model = result.scalar_one_or_none()
    
    if not model:
        # Check default models
        for model_data in DEFAULT_MODELS:
            if model_data["model_id"] == model_id:
                return ModelResponse(
                    id=str(uuid.uuid4()),
                    created_at=None,
                    **model_data,
                )
    
    return ModelResponse.model_validate(model)
