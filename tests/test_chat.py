"""Tests for chat completion endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import uuid
import json

from api.main import app
from api.core.database import Base, get_db
from api.models.user import User
from api.models.api_key import APIKey
from api.services.auth import get_password_hash, hash_api_key

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def test_db(test_engine):
    """Create test database session."""
    async_session = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client(test_db):
    """Create test HTTP client with db override."""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user_with_api_key(test_db):
    """Create a test user with API key."""
    user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        password_hash=get_password_hash("testpassword123"),
    )
    test_db.add(user)

    raw_api_key = "sk-test123456789"
    api_key = APIKey(
        user_id=user.id,
        key_hash=hash_api_key(raw_api_key),
        key_prefix="sk-test123",
        name="Test API Key",
    )
    test_db.add(api_key)

    await test_db.commit()
    await test_db.refresh(user)

    return user, raw_api_key


@pytest.mark.asyncio
async def test_chat_completion_non_streaming(client: AsyncClient, test_user_with_api_key):
    """Test non-streaming chat completion."""
    user, api_key = test_user_with_api_key

    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "mistral-7b",
            "messages": [
                {"role": "user", "content": "Hello, how are you?"}
            ],
            "stream": False,
        },
        headers={"X-API-Key": api_key},
    )

    assert response.status_code == 200
    data = response.json()
    assert "choices" in data
    assert len(data["choices"]) > 0
    assert "message" in data["choices"][0]
    assert "usage" in data


@pytest.mark.asyncio
async def test_chat_completion_streaming(client: AsyncClient, test_user_with_api_key):
    """Test streaming chat completion."""
    user, api_key = test_user_with_api_key
    
    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "mistral-7b",
            "messages": [
                {"role": "user", "content": "Hello"}
            ],
            "stream": True,
        },
        headers={"X-API-Key": api_key},
    )
    
    assert response.status_code == 200
    # Content-type may include charset=utf-8
    assert "text/event-stream" in response.headers["content-type"]
    
    # Read streaming response
    content = response.text
    lines = content.strip().split("\n")
    
    # Should have multiple SSE events
    assert len(lines) > 1
    
    # Check SSE format
    for line in lines:
        if line.strip():
            assert line.startswith("data: ")


@pytest.mark.asyncio
async def test_chat_completion_invalid_api_key(client: AsyncClient):
    """Test chat completion with invalid API key."""
    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "mistral-7b",
            "messages": [{"role": "user", "content": "Hello"}],
        },
        headers={"X-API-Key": "sk-invalid"},
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_completion_no_api_key(client: AsyncClient):
    """Test chat completion without API key."""
    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "mistral-7b",
            "messages": [{"role": "user", "content": "Hello"}],
        },
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_chat_completion_with_temperature(client: AsyncClient, test_user_with_api_key):
    """Test chat completion with temperature parameter."""
    user, api_key = test_user_with_api_key
    
    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "mistral-7b",
            "messages": [{"role": "user", "content": "Hello"}],
            "temperature": 0.8,
            "max_tokens": 100,
        },
        headers={"X-API-Key": api_key},
    )
    
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_models(client: AsyncClient, test_user_with_api_key):
    """Test listing available models."""
    user, api_key = test_user_with_api_key
    
    response = await client.get(
        "/v1/models",
        headers={"X-API-Key": api_key},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)
    assert len(data["data"]) > 0
