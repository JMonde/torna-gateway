"""Tests for API key management."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import uuid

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
    """Create test HTTP client."""
    async def override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
async def authenticated_client(test_db):
    """Create authenticated test client with db override."""
    # Create user
    user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        password_hash=get_password_hash("testpassword123"),
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    # Override get_db for the app
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    # Login to get tokens
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login_response = await ac.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "testpassword123"},
        )
        
        # Check if login was successful
        if login_response.status_code != 200:
            app.dependency_overrides.clear()
            raise Exception(f"Login failed: {login_response.status_code} - {login_response.text}")
        
        tokens = login_response.json()
        ac.headers["Authorization"] = f"Bearer {tokens['access_token']}"
        yield ac
    
    # Cleanup
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_api_keys(authenticated_client: AsyncClient):
    """Test listing API keys."""
    response = await authenticated_client.get("/api/v1/api-keys")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_create_api_key(authenticated_client: AsyncClient):
    """Test creating a new API key."""
    response = await authenticated_client.post(
        "/api/v1/api-keys",
        json={
            "name": "Test Key",
            "rate_limit_per_minute": 100,
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert "key_prefix" in data
    assert data["name"] == "Test Key"


@pytest.mark.asyncio
async def test_revoke_api_key(authenticated_client: AsyncClient, test_db):
    """Test revoking an API key."""
    # First create a key
    create_response = await authenticated_client.post(
        "/api/v1/api-keys",
        json={"name": "To Revoke"},
    )
    key_id = create_response.json()["id"]
    
    # Revoke it
    response = await authenticated_client.delete(f"/api/v1/api-keys/{key_id}")
    
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_api_key_unauthorized(client: AsyncClient):
    """Test API key endpoints without authentication."""
    response = await client.get("/api/v1/api-keys")

    # HTTPBearer returns 403 when no credentials are provided
    assert response.status_code in [401, 403]
