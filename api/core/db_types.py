"""Cross-database compatible types."""

import uuid
import json
from typing import Any

from sqlalchemy import TypeDecorator, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


class GUID(TypeDecorator):
    """Platform-independent GUID type.
    
    Uses PostgreSQL's UUID type when available, otherwise uses CHAR(32)
    storing hex-encoded UUIDs.
    """
    
    impl = String
    cache_ok = True
    
    def __init__(self):
        super().__init__(36)  # UUID string length with hyphens
    
    def process_bind_param(self, value: uuid.UUID | None, dialect) -> str | None:
        """Convert Python UUID to database format."""
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value  # PostgreSQL accepts UUID objects
        return str(value)  # SQLite needs string
    
    def process_result_value(self, value: Any, dialect) -> uuid.UUID | None:
        """Convert database format to Python UUID."""
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(value)


class JSONString(TypeDecorator):
    """JSON type that stores as string for SQLite compatibility."""
    
    impl = String
    cache_ok = True
    
    def __init__(self):
        super().__init__(10000)  # Large enough for JSON data
    
    def process_bind_param(self, value: Any | None, dialect) -> str | None:
        """Convert Python object to JSON string."""
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value)
    
    def process_result_value(self, value: Any | None, dialect) -> Any | None:
        """Convert JSON string back to Python object."""
        if value is None:
            return None
        if isinstance(value, dict) or isinstance(value, list):
            return value
        return json.loads(value)
