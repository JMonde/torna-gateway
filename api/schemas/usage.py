"""Usage tracking schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date, datetime


class UsageStats(BaseModel):
    """Daily usage statistics schema."""

    date: date
    model_id: str
    tokens_input: int
    tokens_output: int
    tokens_total: int
    cost_usd: float
    request_count: int


class UsageByModel(BaseModel):
    """Usage aggregated by model schema."""

    model_id: str
    tokens_total: int
    cost_usd: float
    request_count: int


class UsageSummary(BaseModel):
    """Usage summary schema."""

    total_tokens: int
    total_cost: float
    total_requests: int
    by_model: List[UsageByModel]
    by_day: List[UsageStats]
