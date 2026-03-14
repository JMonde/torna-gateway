"""Model registry."""

from sqlalchemy import Column, String, Boolean, DateTime, Integer, JSON, Numeric
from sqlalchemy.sql import func
import uuid

from api.core.database import Base
from api.core.db_types import GUID


class Model(Base):
    """Model registry for available LLM models."""

    __tablename__ = "models"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    model_id = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False)
    model_type = Column(String(50), default="chat")
    context_length = Column(Integer, nullable=False)
    input_cost_per_1k_tokens = Column(Numeric(10, 6), nullable=True)
    output_cost_per_1k_tokens = Column(Numeric(10, 6), nullable=True)
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    capabilities = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Model(id={self.id}, model_id={self.model_id})>"
