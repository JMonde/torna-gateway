"""Document schemas for RAG."""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid


def validate_uuid_field(value: Any) -> str:
    """Convert UUID to string."""
    if isinstance(value, uuid.UUID):
        return str(value)
    return value


class DocumentCreate(BaseModel):
    """Document creation schema (for file upload)."""

    filename: str
    file_size: int
    mime_type: str
    content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class DocumentResponse(BaseModel):
    """Document response schema."""

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    filename: str
    file_size: int
    mime_type: str
    status: str
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    @field_validator('id', mode='before')
    @classmethod
    def validate_id(cls, value: Any) -> str:
        """Convert UUID to string."""
        return validate_uuid_field(value)


class DocumentList(BaseModel):
    """Document list response schema."""

    object: str = "list"
    data: List[DocumentResponse]
    total: int
