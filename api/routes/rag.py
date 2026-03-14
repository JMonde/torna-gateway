"""RAG (Retrieval-Augmented Generation) routes."""

from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid

from api.core.database import get_db
from api.core.exceptions import (
    AuthenticationException,
    NotFoundException,
    ValidationException,
)
from api.models.user import User
from api.models.document import Document
from api.models.embedding import Embedding
from api.models.model import Model
from api.schemas.rag import RAGQueryRequest, RAGQueryResponse, RAGSource
from api.services.auth import decode_token
from api.services.mock_inference import mock_inference_service
from api.services.mock_vector_db import mock_vector_db_service
from api.routes.chat import get_api_key_from_header, validate_model, calculate_cost
from api.routes.models import DEFAULT_MODELS

router = APIRouter(prefix="/api/v1/rag", tags=["RAG"])
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user."""
    try:
        payload = decode_token(credentials.credentials, token_type="access")
    except AuthenticationException:
        raise AuthenticationException(
            message="Invalid or expired token",
            status_code=401,
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise AuthenticationException(
            message="User not found",
            status_code=404,
        )
    
    return user


@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(
    query_data: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Query with RAG context."""
    # Generate query embedding
    query_embedding = mock_vector_db_service.generate_mock_embedding(query_data.query)
    
    # Build metadata filter
    filter_metadata = {"user_id": str(current_user.id)}
    if query_data.document_ids:
        filter_metadata["document_id"] = query_data.document_ids
    
    # Search for relevant documents
    results = await mock_vector_db_service.search(
        query_embedding=query_embedding,
        top_k=query_data.top_k,
        filter_metadata=filter_metadata if not query_data.document_ids else None,
    )
    
    if not results:
        # No documents found, return regular response
        response = await mock_inference_service.chat_completion(
            messages=[{"role": "user", "content": query_data.query}],
            model=query_data.model,
            temperature=query_data.temperature,
            max_tokens=query_data.max_tokens,
        )
        
        return RAGQueryResponse(
            answer=response["choices"][0]["message"]["content"],
            sources=[],
            model=query_data.model,
            usage=response["usage"],
        )
    
    # Build context from retrieved documents
    context_parts = []
    sources = []
    
    for doc_id, score, content, metadata in results:
        context_parts.append(f"[Source: {metadata.get('filename', 'Unknown')}]\n{content}")
        sources.append(RAGSource(
            document_id=doc_id,
            filename=metadata.get('filename', 'Unknown'),
            content=content[:500],  # Truncate for response
            score=score,
        ))
    
    context = "\n\n".join(context_parts)
    
    # Build RAG prompt
    system_prompt = """You are a helpful AI assistant. Use the following context to answer the question. 
If the answer cannot be found in the context, say so clearly.

Context:
"""
    
    user_message = f"{system_prompt}{context}\n\nQuestion: {query_data.query}\n\nAnswer:"
    
    # Generate response with context
    response = await mock_inference_service.chat_completion(
        messages=[{"role": "user", "content": user_message}],
        model=query_data.model,
        temperature=query_data.temperature,
        max_tokens=query_data.max_tokens,
    )
    
    return RAGQueryResponse(
        answer=response["choices"][0]["message"]["content"],
        sources=sources,
        model=query_data.model,
        usage=response["usage"],
    )
