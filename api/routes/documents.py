"""Document management routes for RAG."""

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import aiofiles

from api.core.database import get_db
from api.core.config import settings
from api.core.exceptions import (
    AuthenticationException,
    NotFoundException,
    ValidationException,
)
from api.models.user import User
from api.models.document import Document
from api.models.embedding import Embedding
from api.schemas.document import DocumentResponse, DocumentCreate, DocumentList
from api.services.auth import decode_token
from api.services.mock_vector_db import mock_vector_db_service

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])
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


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document for RAG."""
    # Validate file
    if not file.filename:
        raise ValidationException(message="No filename provided")
    
    # Check file size
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise ValidationException(
            message=f"File size exceeds maximum of {settings.MAX_UPLOAD_SIZE} bytes",
        )
    
    # Create upload directory if not exists
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Save file
    file_id = str(uuid.uuid4())
    file_ext = Path(file.filename).suffix
    file_path = upload_dir / f"{file_id}{file_ext}"
    
    async with aiofiles.open(file_path, "wb") as out_file:
        await out_file.write(content)
    
    # Create document record
    document = Document(
        user_id=current_user.id,
        filename=file.filename,
        file_path=str(file_path),
        file_size=len(content),
        mime_type=file.content_type or "application/octet-stream",
        status="processing",
        metadata={"original_filename": file.filename},
    )
    
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    # Process document (extract text and create embeddings)
    try:
        # For mock mode, use filename as content
        document.content = f"Document content for {file.filename}. This is mock content for demonstration purposes."
        document.status = "ready"
        
        # Create mock embedding
        embedding = mock_vector_db_service.generate_mock_embedding(document.content)
        embedding_str = ",".join(str(x) for x in embedding)
        
        db_embedding = Embedding(
            document_id=document.id,
            chunk_index=0,
            content=document.content,
            embedding=embedding_str,
            token_count=len(document.content) // 4,
        )
        db.add(db_embedding)
        
        # Add to vector DB
        await mock_vector_db_service.add_document(
            doc_id=str(document.id),
            embedding=embedding,
            content=document.content,
            metadata={"filename": file.filename, "user_id": str(current_user.id)},
        )
        
        await db.commit()
        
    except Exception as e:
        document.status = "error"
        document.metadata = {**(document.metadata or {}), "error": str(e)}
        await db.commit()
    
    return document


@router.get("", response_model=DocumentList)
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all documents for the current user."""
    result = await db.execute(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()
    
    return DocumentList(
        object="list",
        data=[DocumentResponse.model_validate(d) for d in documents],
        total=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific document."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise NotFoundException(
            message="Document not found",
            status_code=404,
        )
    
    return DocumentResponse.model_validate(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a document."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise NotFoundException(
            message="Document not found",
            status_code=404,
        )
    
    # Delete from vector DB
    await mock_vector_db_service.delete_document(str(document.id))
    
    # Delete file if exists
    if document.file_path and os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # Delete from database
    await db.delete(document)
    await db.commit()
    
    return None
