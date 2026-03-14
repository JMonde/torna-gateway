"""Provider pricing model."""

from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, UniqueConstraint
from sqlalchemy.sql import func
import uuid

from api.core.database import Base
from api.core.db_types import GUID


class ProviderPricing(Base):
    """Provider pricing information."""

    __tablename__ = "provider_pricing"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    provider_name = Column(String(50), nullable=False, index=True)
    model_pattern = Column(String(100), nullable=False)
    input_cost_per_1k = Column(Numeric(10, 6), nullable=False)
    output_cost_per_1k = Column(Numeric(10, 6), nullable=False)
    currency = Column(String(10), default="USD")
    is_active = Column(Boolean, default=True)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint("provider_name", "model_pattern", "effective_from", name="uq_provider_model_date"),
    )

    def __repr__(self) -> str:
        return f"<ProviderPricing(id={self.id}, provider={self.provider_name})>"
