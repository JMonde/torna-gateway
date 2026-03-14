"""Billing schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class CostEstimate(BaseModel):
    """Cost estimation schema."""

    model: str
    tokens_input: int
    tokens_output: int
    estimated_cost: float
    currency: str = "USD"


class ProviderPricingResponse(BaseModel):
    """Provider pricing schema."""

    provider_name: str
    model_pattern: str
    input_cost_per_1k: float
    output_cost_per_1k: float
    currency: str
    effective_from: date
    effective_to: Optional[date]
