"""Embedding model for vector search."""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from api.core.database import Base
from api.core.db_types import GUID


class Embedding(Base):
    """Embedding model for vector search (RAG)."""

    __tablename__ = "embeddings"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    document_id = Column(GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    # For SQLite mock, we store embeddings as JSON strings
    # For PostgreSQL with pgvector, this would be: embedding = Column(Vector(1536))
    embedding = Column(String, nullable=True)  # JSON string for mock mode
    token_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_document_chunk"),
    )

    # Relationships
    document = relationship("Document", back_populates="embeddings")

    def __repr__(self) -> str:
        return f"<Embedding(id={self.id}, document_id={self.document_id})>"
