"""Chat completion schemas (OpenAI-compatible)."""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union, Literal


class ChatMessage(BaseModel):
    """Chat message schema."""

    role: Literal["system", "user", "assistant", "function"]
    content: Optional[str] = None
    name: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None


class ChatCompletionRequest(BaseModel):
    """Chat completion request schema."""

    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = Field(default=0.7, ge=0, le=2)
    top_p: Optional[float] = Field(default=1.0, ge=0, le=1)
    max_tokens: Optional[int] = Field(default=1024, ge=1, le=32768)
    stream: Optional[bool] = False
    stop: Optional[Union[str, List[str]]] = None
    presence_penalty: Optional[float] = Field(default=0, ge=-2, le=2)
    frequency_penalty: Optional[float] = Field(default=0, ge=-2, le=2)
    user: Optional[str] = None


class UsageInfo(BaseModel):
    """Token usage schema."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionChoice(BaseModel):
    """Chat completion choice schema."""

    index: int
    message: ChatMessage
    finish_reason: Optional[str]


class ChatCompletionResponse(BaseModel):
    """Chat completion response schema."""

    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: UsageInfo


class ChatMessageDelta(BaseModel):
    """Chat message delta for streaming."""

    role: Optional[str] = None
    content: Optional[str] = None


class ChatCompletionChunkChoice(BaseModel):
    """Chat completion chunk choice schema."""

    index: int
    delta: ChatMessageDelta
    finish_reason: Optional[str]


class ChatCompletionChunk(BaseModel):
    """Chat completion chunk schema for streaming."""

    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: List[ChatCompletionChunkChoice]
    usage: Optional[UsageInfo] = None
