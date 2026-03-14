"""Billing routes."""

from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from api.core.database import get_db
from api.schemas.billing import CostEstimate, ProviderPricingResponse
from api.models.provider import ProviderPricing
from api.routes.models import DEFAULT_MODELS

router = APIRouter(prefix="/api/v1/billing", tags=["Billing"])


# Default provider pricing
DEFAULT_PRICING = [
    {
        "provider_name": "openai",
        "model_pattern": "gpt-4",
        "input_cost_per_1k": Decimal("0.01"),
        "output_cost_per_1k": Decimal("0.03"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "openai",
        "model_pattern": "gpt-3.5-turbo",
        "input_cost_per_1k": Decimal("0.0015"),
        "output_cost_per_1k": Decimal("0.002"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "openai",
        "model_pattern": "text-embedding-ada-002",
        "input_cost_per_1k": Decimal("0.0001"),
        "output_cost_per_1k": Decimal("0"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "anthropic",
        "model_pattern": "claude-3-opus",
        "input_cost_per_1k": Decimal("0.015"),
        "output_cost_per_1k": Decimal("0.075"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "anthropic",
        "model_pattern": "claude-3-sonnet",
        "input_cost_per_1k": Decimal("0.003"),
        "output_cost_per_1k": Decimal("0.015"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "anthropic",
        "model_pattern": "claude-3-haiku",
        "input_cost_per_1k": Decimal("0.00025"),
        "output_cost_per_1k": Decimal("0.00125"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "mock",
        "model_pattern": "mistral-7b",
        "input_cost_per_1k": Decimal("0.0005"),
        "output_cost_per_1k": Decimal("0.0015"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "mock",
        "model_pattern": "llama-13b",
        "input_cost_per_1k": Decimal("0.0008"),
        "output_cost_per_1k": Decimal("0.0016"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
    {
        "provider_name": "mock",
        "model_pattern": "mixtral-8x7b",
        "input_cost_per_1k": Decimal("0.001"),
        "output_cost_per_1k": Decimal("0.003"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    },
]


def get_pricing_for_model(model_id: str) -> dict:
    """Get pricing for a specific model."""
    for pricing in DEFAULT_PRICING:
        if pricing["model_pattern"] in model_id:
            return pricing
    
    # Default pricing if not found
    return {
        "provider_name": "unknown",
        "model_pattern": model_id,
        "input_cost_per_1k": Decimal("0.001"),
        "output_cost_per_1k": Decimal("0.002"),
        "currency": "USD",
        "effective_from": datetime.now(timezone.utc).date(),
    }


@router.get("/cost", response_model=CostEstimate)
async def estimate_cost(
    model: str,
    tokens_input: int = Query(default=0, ge=0),
    tokens_output: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Estimate cost for a given token count."""
    pricing = get_pricing_for_model(model)
    
    input_cost = Decimal(str(tokens_input)) / 1000 * pricing["input_cost_per_1k"]
    output_cost = Decimal(str(tokens_output)) / 1000 * pricing["output_cost_per_1k"]
    total_cost = input_cost + output_cost
    
    return CostEstimate(
        model=model,
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        estimated_cost=float(total_cost),
        currency=pricing["currency"],
    )


@router.get("/providers", response_model=List[ProviderPricingResponse])
async def list_provider_pricing(
    db: AsyncSession = Depends(get_db),
):
    """List all provider pricing."""
    # Try to get from database first
    result = await db.execute(
        select(ProviderPricing).where(ProviderPricing.is_active == True)
    )
    pricing_records = result.scalars().all()
    
    if pricing_records:
        return [
            ProviderPricingResponse(
                provider_name=p.provider_name,
                model_pattern=p.model_pattern,
                input_cost_per_1k=float(p.input_cost_per_1k),
                output_cost_per_1k=float(p.output_cost_per_1k),
                currency=p.currency,
                effective_from=p.effective_from,
                effective_to=p.effective_to,
            )
            for p in pricing_records
        ]
    
    # Return default pricing
    return [
        ProviderPricingResponse(
            provider_name=p["provider_name"],
            model_pattern=p["model_pattern"],
            input_cost_per_1k=float(p["input_cost_per_1k"]),
            output_cost_per_1k=float(p["output_cost_per_1k"]),
            currency=p["currency"],
            effective_from=p["effective_from"],
            effective_to=None,
        )
        for p in DEFAULT_PRICING
    ]
