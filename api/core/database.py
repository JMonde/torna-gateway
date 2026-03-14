"""Database session management."""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
import os

from api.core.config import settings


class Base(DeclarativeBase):
    """Base class for all database models."""

    pass


# Create engine based on settings
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database sessions."""
    db = async_session_maker()
    try:
        yield db
    finally:
        await db.close()


async def init_db() -> None:
    """Initialize database tables."""
    # Import all models to ensure they're registered with Base
    from api.models import user, api_key, model, chat_completion, document, embedding, usage, provider  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()
