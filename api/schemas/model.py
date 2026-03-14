"""Model schemas."""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime
import uuid


def validate_uuid_field(value: Any) -> str:
    """Convert UUID to string."""
    if isinstance(value, uuid.UUID):
        return str(value)
    return value


class ModelCapabilities(BaseModel):
    """Model capabilities schema."""

    model_config = ConfigDict(protected_namespaces=())

    streaming: Optional[bool] = True
    function_calling: Optional[bool] = False
    vision: Optional[bool] = False
    fine_tuning: Optional[bool] = False


class ModelResponse(BaseModel):
    """Model response schema."""

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    model_id: str
    display_name: str
    provider: str
    model_type: Literal["chat", "embedding", "completion"]
    context_length: int
    input_cost_per_1k_tokens: Optional[float]
    output_cost_per_1k_tokens: Optional[float]
    is_active: bool
    is_default: bool
    capabilities: Optional[Dict[str, bool]]
    created_at: datetime

    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, value: Any) -> str:
        """Convert UUID to string."""
        return validate_uuid_field(value)


class ModelList(BaseModel):
    """Model list response schema."""

    object: str = "list"
    data: List[ModelResponse]
