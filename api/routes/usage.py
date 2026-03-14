"""Usage tracking routes."""

from datetime import datetime, timezone, timedelta, date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
from decimal import Decimal

from api.core.database import get_db
from api.core.exceptions import AuthenticationException
from api.models.user import User
from api.models.usage import UsageStat
from api.models.chat_completion import ChatCompletion
from api.schemas.usage import UsageStats, UsageSummary, UsageByModel
from api.services.auth import decode_token

router = APIRouter(prefix="/api/v1/usage", tags=["Usage"])
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user."""
    try:
        payload = decode_token(credentials.credentials, token_type="access")
    except AuthenticationException:
        raise AuthenticationException(
            message="Invalid or expired token",
            status_code=401,
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise AuthenticationException(
            message="User not found",
            status_code=404,
        )
    
    return user


@router.get("", response_model=UsageSummary)
async def get_usage(
    days: int = Query(default=30, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get token usage statistics."""
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days)
    
    # Get completions for the period
    result = await db.execute(
        select(ChatCompletion).where(
            ChatCompletion.user_id == current_user.id,
            ChatCompletion.status == "completed",
            func.date(ChatCompletion.created_at) >= start_date,
            func.date(ChatCompletion.created_at) <= end_date,
        ).order_by(ChatCompletion.created_at.desc())
    )
    completions = result.scalars().all()
    
    # Aggregate by model
    by_model_dict = {}
    for comp in completions:
        model_id = comp.model_id
        if model_id not in by_model_dict:
            by_model_dict[model_id] = {
                "model_id": model_id,
                "tokens_total": 0,
                "cost_usd": 0.0,
                "request_count": 0,
            }
        by_model_dict[model_id]["tokens_total"] += comp.tokens_total or 0
        by_model_dict[model_id]["cost_usd"] += float(comp.cost_usd or 0)
        by_model_dict[model_id]["request_count"] += 1
    
    by_model = [UsageByModel(**data) for data in by_model_dict.values()]
    
    # Aggregate by day
    by_day_dict = {}
    for comp in completions:
        day = comp.created_at.date()
        if day not in by_day_dict:
            by_day_dict[day] = {
                "date": day,
                "model_id": "all",
                "tokens_input": 0,
                "tokens_output": 0,
                "tokens_total": 0,
                "cost_usd": 0.0,
                "request_count": 0,
            }
        by_day_dict[day]["tokens_input"] += comp.tokens_input or 0
        by_day_dict[day]["tokens_output"] += comp.tokens_output or 0
        by_day_dict[day]["tokens_total"] += comp.tokens_total or 0
        by_day_dict[day]["cost_usd"] += float(comp.cost_usd or 0)
        by_day_dict[day]["request_count"] += 1
    
    by_day = [UsageStats(**data) for data in sorted(by_day_dict.values(), key=lambda x: x["date"], reverse=True)]
    
    # Calculate totals
    total_tokens = sum(d.tokens_total for d in by_day)
    total_cost = sum(d.cost_usd for d in by_day)
    total_requests = sum(d.request_count for d in by_day)
    
    return UsageSummary(
        total_tokens=total_tokens,
        total_cost=total_cost,
        total_requests=total_requests,
        by_model=by_model,
        by_day=by_day,
    )
