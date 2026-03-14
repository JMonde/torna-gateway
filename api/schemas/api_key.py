"""API Key schemas."""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


def validate_uuid_field(value: Any) -> str:
    """Convert UUID to string."""
    if isinstance(value, uuid.UUID):
        return str(value)
    return value


class APIKeyPermissions(BaseModel):
    """API Key permissions schema."""

    chat: bool = True
    embeddings: bool = True
    rag: bool = True


class APIKeyCreate(BaseModel):
    """API Key creation schema."""

    name: Optional[str] = Field(None, max_length=100)
    permissions: Optional[APIKeyPermissions] = None
    rate_limit_per_minute: Optional[int] = Field(None, ge=1, le=1000)
    rate_limit_per_day: Optional[int] = Field(None, ge=1, le=1000000)
    expires_at: Optional[datetime] = None


class APIKeyResponse(BaseModel):
    """API Key response schema."""

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    key_prefix: str
    name: Optional[str]
    permissions: Dict[str, bool]
    rate_limit_per_minute: int
    rate_limit_per_day: int
    is_active: bool
    expires_at: Optional[datetime]
    last_used_at: Optional[datetime]
    created_at: datetime

    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, value: Any) -> str:
        """Convert UUID to string."""
        return validate_uuid_field(value)


class APIKeyUsage(BaseModel):
    """API Key usage statistics schema."""

    api_key_id: str
    key_prefix: str
    total_requests: int
    total_tokens: int
    total_cost: float
    requests_today: int
    tokens_today: int
    last_used_at: Optional[datetime]
