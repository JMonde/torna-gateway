"""Chat completion routes (OpenAI-compatible)."""

import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from api.core.database import get_db
from api.core.exceptions import (
    AuthenticationException,
    NotFoundException,
    ValidationException,
    InferenceException,
)
from api.models.api_key import APIKey
from api.models.chat_completion import ChatCompletion, Message
from api.models.model import Model
from api.schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionChunk,
    ChatMessage,
    UsageInfo,
)
from api.services.mock_inference import mock_inference_service
from api.services.rate_limiter import check_api_key_rate_limit

router = APIRouter(tags=["Chat Completions"])


async def get_api_key_from_header(
    x_api_key: str | None = Header(None, alias="X-API-Key"),
    authorization: str | None = Header(None, alias="Authorization"),
    db: AsyncSession = Depends(get_db),
) -> APIKey:
    """Get API key from request headers."""
    from api.services.auth import hash_api_key, verify_api_key
    
    if not x_api_key and not authorization:
        raise AuthenticationException(
            message="API key required. Provide X-API-Key header or Authorization: Bearer token",
            status_code=401,
        )
    
    # Try X-API-Key header first
    if x_api_key:
        key_hash = hash_api_key(x_api_key)
        result = await db.execute(select(APIKey).where(APIKey.key_hash == key_hash))
        api_key = result.scalar_one_or_none()
        
        if api_key:
            return api_key
    
    # Try Authorization Bearer token
    if authorization and authorization.startswith("Bearer "):
        # For Bearer tokens, we'd normally decode JWT, but for API key auth
        # we check if it's an API key
        token = authorization[7:]
        if token.startswith("sk-"):
            key_hash = hash_api_key(token)
            result = await db.execute(select(APIKey).where(APIKey.key_hash == key_hash))
            api_key = result.scalar_one_or_none()
            
            if api_key:
                return api_key
    
    raise AuthenticationException(
        message="Invalid API key",
        status_code=401,
    )


async def validate_model(model_id: str, db: AsyncSession) -> Model:
    """Validate that a model exists and is active."""
    result = await db.execute(
        select(Model).where(Model.model_id == model_id, Model.is_active == True)
    )
    model = result.scalar_one_or_none()
    
    if not model:
        # Return a default mock model for development
        return Model(
            id=uuid.uuid4(),
            model_id=model_id,
            display_name=model_id,
            provider="mock",
            model_type="chat",
            context_length=8192,
            input_cost_per_1k_tokens=Decimal("0.0005"),
            output_cost_per_1k_tokens=Decimal("0.0015"),
            is_active=True,
            is_default=False,
            capabilities={"streaming": True},
        )
    
    return model


def calculate_cost(input_tokens: int, output_tokens: int, model: Model) -> Decimal:
    """Calculate cost based on token usage and model pricing."""
    input_cost = Decimal(str(input_tokens)) / 1000 * (model.input_cost_per_1k_tokens or Decimal("0"))
    output_cost = Decimal(str(output_tokens)) / 1000 * (model.output_cost_per_1k_tokens or Decimal("0"))
    return input_cost + output_cost


@router.post("/v1/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    api_key: APIKey = Depends(get_api_key_from_header),
    db: AsyncSession = Depends(get_db),
):
    """Create a chat completion (OpenAI-compatible)."""
    # Check rate limit
    await check_api_key_rate_limit(db, api_key)
    
    # Check permissions
    if not api_key.permissions.get("chat", True):
        raise ValidationException(
            message="API key does not have chat permission",
            status_code=403,
        )
    
    # Validate model
    model = await validate_model(request.model, db)
    
    # Create completion record
    completion = ChatCompletion(
        user_id=api_key.user_id,
        api_key_id=api_key.id,
        model_id=request.model,
        request=request.model_dump(),
        status="processing",
    )
    db.add(completion)
    await db.commit()
    await db.refresh(completion)
    
    try:
        if request.stream:
            # Return streaming response
            return StreamingResponse(
                stream_chat_completion(completion, request, model, api_key, db),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
            )
        else:
            # Non-streaming response
            response = await mock_inference_service.chat_completion(
                messages=[m.model_dump() for m in request.messages],
                model=request.model,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
            
            # Update completion record
            input_tokens = response["usage"]["prompt_tokens"]
            output_tokens = response["usage"]["completion_tokens"]
            
            completion.response = response
            completion.status = "completed"
            completion.tokens_input = input_tokens
            completion.tokens_output = output_tokens
            completion.tokens_total = input_tokens + output_tokens
            completion.cost_usd = calculate_cost(input_tokens, output_tokens, model)
            completion.latency_ms = response.get("_mock_latency_ms", 0)
            completion.completed_at = datetime.now(timezone.utc)
            
            # Save messages
            for msg in request.messages:
                db.add(Message(
                    completion_id=completion.id,
                    role=msg.role,
                    content=msg.content or "",
                    token_count=0,
                ))
            
            db.add(Message(
                completion_id=completion.id,
                role="assistant",
                content=response["choices"][0]["message"]["content"],
                token_count=output_tokens,
            ))
            
            await db.commit()
            
            # Update API key last used
            api_key.last_used_at = datetime.now(timezone.utc)
            await db.commit()
            
            return ChatCompletionResponse(**response)
            
    except Exception as e:
        completion.status = "failed"
        completion.response = {"error": str(e)}
        await db.commit()
        raise InferenceException(message=str(e))


async def stream_chat_completion(
    completion: ChatCompletion,
    request: ChatCompletionRequest,
    model: Model,
    api_key: APIKey,
    db: AsyncSession,
) -> AsyncGenerator[str, None]:
    """Stream chat completion response."""
    try:
        full_content = ""
        total_tokens = 0
        
        async for chunk in mock_inference_service.chat_completion_stream(
            messages=[m.model_dump() for m in request.messages],
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        ):
            # Accumulate content
            if chunk["choices"][0]["delta"].get("content"):
                full_content += chunk["choices"][0]["delta"]["content"]
            
            # Stream the chunk
            yield f"data: {json.dumps(chunk)}\n\n"
            
            # Extract token count from final chunk
            if chunk.get("usage"):
                total_tokens = chunk["usage"]["total_tokens"]
        
        # Final newline
        yield "data: [DONE]\n\n"
        
        # Update completion record
        completion.response = {"content": full_content}
        completion.status = "completed"
        completion.tokens_total = total_tokens
        completion.cost_usd = calculate_cost(total_tokens // 2, total_tokens // 2, model)
        completion.completed_at = datetime.now(timezone.utc)
        
        # Update API key last used
        api_key.last_used_at = datetime.now(timezone.utc)
        
        await db.commit()
        
    except Exception as e:
        completion.status = "failed"
        completion.response = {"error": str(e)}
        await db.commit()
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


@router.get("/v1/chat/completions/{completion_id}")
async def get_chat_completion(
    completion_id: str,
    api_key: APIKey = Depends(get_api_key_from_header),
    db: AsyncSession = Depends(get_db),
):
    """Get a chat completion by ID."""
    result = await db.execute(
        select(ChatCompletion).where(
            ChatCompletion.id == completion_id,
            ChatCompletion.api_key_id == api_key.id,
        )
    )
    completion = result.scalar_one_or_none()
    
    if not completion:
        raise NotFoundException(
            message="Chat completion not found",
            status_code=404,
        )
    
    return completion.response
