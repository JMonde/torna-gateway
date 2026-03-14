"""Authentication schemas."""

from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator, ConfigDict
from typing import Optional, Any
from datetime import datetime
import uuid


def validate_uuid_field(value: Any) -> str:
    """Convert UUID to string."""
    if isinstance(value, uuid.UUID):
        return str(value)
    return value


class UserCreate(BaseModel):
    """User registration schema."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)


class UserLogin(BaseModel):
    """User login schema."""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """User response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, value: Any) -> str:
        """Convert UUID to string."""
        return validate_uuid_field(value)


class UserProfile(BaseModel):
    """Current user profile schema."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    api_keys_count: int = 0

    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, value: Any) -> str:
        """Convert UUID to string."""
        return validate_uuid_field(value)


class TokenResponse(BaseModel):
    """JWT token response schema."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenRefresh(BaseModel):
    """Token refresh schema."""

    refresh_token: str
