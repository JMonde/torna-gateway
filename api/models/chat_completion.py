"""Chat completion models."""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, JSON, Numeric, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from api.core.database import Base
from api.core.db_types import GUID


class ChatCompletion(Base):
    """Chat completion records."""

    __tablename__ = "chat_completions"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey("users.id"), nullable=True, index=True)
    api_key_id = Column(GUID(), ForeignKey("api_keys.id"), nullable=True, index=True)
    model_id = Column(String(100), nullable=False)
    request = Column(JSON, nullable=False)
    response = Column(JSON, nullable=True)
    status = Column(String(50), default="pending")
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    tokens_total = Column(Integer, default=0)
    cost_usd = Column(Numeric(10, 6), default=0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    messages = relationship("Message", back_populates="completion", cascade="all, delete-orphan")
    user = relationship("User")
    api_key = relationship("APIKey")

    def __repr__(self) -> str:
        return f"<ChatCompletion(id={self.id}, model={self.model_id})>"


class Message(Base):
    """Chat messages."""

    __tablename__ = "messages"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    completion_id = Column(GUID(), ForeignKey("chat_completions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    completion = relationship("ChatCompletion", back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, role={self.role})>"
