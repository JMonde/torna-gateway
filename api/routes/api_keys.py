"""API Key management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone
from typing import List

from api.core.database import get_db
from api.core.exceptions import (
    AuthenticationException,
    NotFoundException,
    ValidationException,
)
from api.models.user import User
from api.models.api_key import APIKey
from api.models.chat_completion import ChatCompletion
from api.schemas.api_key import (
    APIKeyResponse,
    APIKeyCreate,
    APIKeyPermissions,
    APIKeyUsage,
)
from api.services.auth import (
    decode_token,
    generate_api_key,
    hash_api_key,
)

router = APIRouter(prefix="/api/v1/api-keys", tags=["API Keys"])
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


@router.get("", response_model=List[APIKeyResponse])
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all API keys for the current user."""
    result = await db.execute(
        select(APIKey)
        .where(APIKey.user_id == current_user.id)
        .order_by(APIKey.created_at.desc())
    )
    api_keys = result.scalars().all()
    return api_keys


@router.post("", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new API key."""
    raw_key, key_prefix = generate_api_key()
    
    permissions = key_data.permissions
    if permissions is None:
        permissions = APIKeyPermissions()
    
    api_key = APIKey(
        user_id=current_user.id,
        key_hash=hash_api_key(raw_key),
        key_prefix=key_prefix,
        name=key_data.name,
        permissions=permissions.model_dump(),
        rate_limit_per_minute=key_data.rate_limit_per_minute or 60,
        rate_limit_per_day=key_data.rate_limit_per_day or 10000,
        expires_at=key_data.expires_at,
    )
    
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    
    # Return the key with the raw key (only time it's shown)
    response = APIKeyResponse.model_validate(api_key)
    response.key_prefix = f"{key_prefix}... (save your full key now)"
    
    return response


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke an API key."""
    result = await db.execute(
        select(APIKey).where(APIKey.id == key_id, APIKey.user_id == current_user.id)
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise NotFoundException(
            message="API key not found",
            status_code=404,
        )
    
    api_key.is_active = False
    await db.commit()
    
    return None


@router.get("/{key_id}/usage", response_model=APIKeyUsage)
async def get_api_key_usage(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get usage statistics for an API key."""
    result = await db.execute(
        select(APIKey).where(APIKey.id == key_id, APIKey.user_id == current_user.id)
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise NotFoundException(
            message="API key not found",
            status_code=404,
        )
    
    # Get usage stats
    today = datetime.now(timezone.utc).date()
    
    # Total usage
    result = await db.execute(
        select(
            func.sum(ChatCompletion.tokens_total),
            func.sum(ChatCompletion.cost_usd),
            func.count(ChatCompletion.id),
        ).where(
            ChatCompletion.api_key_id == api_key.id,
            ChatCompletion.status == "completed",
        )
    )
    total = result.one()
    
    # Today's usage
    result = await db.execute(
        select(
            func.sum(ChatCompletion.tokens_total),
            func.count(ChatCompletion.id),
        ).where(
            ChatCompletion.api_key_id == api_key.id,
            ChatCompletion.status == "completed",
            func.date(ChatCompletion.created_at) == today,
        )
    )
    today = result.one()
    
    return APIKeyUsage(
        api_key_id=str(api_key.id),
        key_prefix=api_key.key_prefix,
        total_requests=total[2] or 0,
        total_tokens=total[0] or 0,
        total_cost=float(total[1] or 0),
        requests_today=today[1] or 0,
        tokens_today=today[0] or 0,
        last_used_at=api_key.last_used_at,
    )
