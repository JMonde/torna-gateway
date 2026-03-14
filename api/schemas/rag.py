"""RAG schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class RAGQueryRequest(BaseModel):
    """RAG query request schema."""

    query: str
    model: str
    document_ids: Optional[List[str]] = None
    top_k: int = Field(default=5, ge=1, le=20)
    temperature: Optional[float] = Field(default=0.7, ge=0, le=2)
    max_tokens: Optional[int] = Field(default=1024, ge=1)


class RAGSource(BaseModel):
    """RAG source schema."""

    document_id: str
    filename: str
    content: str
    score: float


class RAGQueryResponse(BaseModel):
    """RAG query response schema."""

    answer: str
    sources: List[RAGSource]
    model: str
    usage: dict  # UsageInfo
