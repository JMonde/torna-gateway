"""Usage tracking model."""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Numeric, Date, UniqueConstraint
from sqlalchemy.sql import func
import uuid

from api.core.database import Base
from api.core.db_types import GUID


class UsageStat(Base):
    """Usage statistics tracking."""

    __tablename__ = "usage_stats"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey("users.id"), nullable=True, index=True)
    api_key_id = Column(GUID(), ForeignKey("api_keys.id"), nullable=True, index=True)
    model_id = Column(String(100), nullable=False)
    date = Column(Date, nullable=False)
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    tokens_total = Column(Integer, default=0)
    cost_usd = Column(Numeric(10, 6), default=0)
    request_count = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("user_id", "api_key_id", "model_id", "date", name="uq_usage_daily"),
    )

    def __repr__(self) -> str:
        return f"<UsageStat(id={self.id}, date={self.date})>"
