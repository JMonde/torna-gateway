"""Embedding schemas (OpenAI-compatible)."""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Union


class EmbeddingRequest(BaseModel):
    """Embedding request schema."""

    model: str
    input: Union[str, List[str]]
    encoding_format: Optional[Literal["float", "base64"]] = "float"
    user: Optional[str] = None


class EmbeddingData(BaseModel):
    """Embedding data schema."""

    object: str = "embedding"
    index: int
    embedding: List[float]


class UsageInfo(BaseModel):
    """Token usage schema."""

    prompt_tokens: int
    total_tokens: int


class EmbeddingResponse(BaseModel):
    """Embedding response schema."""

    object: str = "list"
    data: List[EmbeddingData]
    model: str
    usage: UsageInfo
