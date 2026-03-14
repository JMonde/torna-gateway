"""Seed script for populating initial data."""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone, date
from decimal import Decimal
import uuid

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from api.core.database import Base
from api.core.config import settings
from api.models.user import User
from api.models.api_key import APIKey
from api.models.model import Model
from api.models.provider import ProviderPricing
from api.services.auth import get_password_hash, hash_api_key, generate_api_key


async def seed_data():
    """Seed the database with initial data."""
    print("🌱 Starting database seeding...")
    
    # Create engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
    )
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
        # Check if already seeded
        from sqlalchemy import select
        result = await session.execute(select(User))
        if result.scalars().first():
            print("⚠️  Database already has data. Skipping seed.")
            return
        
        print("📝 Creating admin user...")
        
        # Create admin user
        admin_user = User(
            id=uuid.uuid4(),
            email="admin@torna.dev",
            password_hash=get_password_hash("admin123456"),
            full_name="Admin User",
            role="admin",
        )
        session.add(admin_user)
        await session.flush()
        
        # Create default API key for admin
        raw_key, key_prefix = generate_api_key()
        admin_api_key = APIKey(
            user_id=admin_user.id,
            key_hash=hash_api_key(raw_key),
            key_prefix=key_prefix,
            name="Admin Default Key",
            rate_limit_per_minute=1000,
            rate_limit_per_day=100000,
        )
        session.add(admin_api_key)
        
        print(f"✅ Admin user created: admin@torna.dev / admin123456")
        print(f"🔑 Admin API Key: {raw_key} (save this!)")
        
        # Create demo user
        demo_user = User(
            id=uuid.uuid4(),
            email="demo@torna.dev",
            password_hash=get_password_hash("demo123456"),
            full_name="Demo User",
            role="user",
        )
        session.add(demo_user)
        await session.flush()
        
        # Create default API key for demo user
        raw_key, key_prefix = generate_api_key()
        demo_api_key = APIKey(
            user_id=demo_user.id,
            key_hash=hash_api_key(raw_key),
            key_prefix=key_prefix,
            name="Demo Default Key",
        )
        session.add(demo_api_key)
        
        print(f"✅ Demo user created: demo@torna.dev / demo123456")
        print(f"🔑 Demo API Key: {raw_key} (save this!)")
        
        # Create models
        print("📦 Creating model registry...")
        
        models = [
            Model(
                id=uuid.uuid4(),
                model_id="mistral-7b",
                display_name="Mistral 7B Instruct",
                provider="mock",
                model_type="chat",
                context_length=8192,
                input_cost_per_1k_tokens=Decimal("0.0005"),
                output_cost_per_1k_tokens=Decimal("0.0015"),
                is_active=True,
                is_default=True,
                capabilities={"streaming": True, "function_calling": False, "vision": False},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="llama-13b",
                display_name="Llama 2 13B Chat",
                provider="mock",
                model_type="chat",
                context_length=4096,
                input_cost_per_1k_tokens=Decimal("0.0008"),
                output_cost_per_1k_tokens=Decimal("0.0016"),
                is_active=True,
                is_default=False,
                capabilities={"streaming": True, "function_calling": False, "vision": False},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="mixtral-8x7b",
                display_name="Mixtral 8x7B Instruct",
                provider="mock",
                model_type="chat",
                context_length=32768,
                input_cost_per_1k_tokens=Decimal("0.001"),
                output_cost_per_1k_tokens=Decimal("0.003"),
                is_active=True,
                is_default=False,
                capabilities={"streaming": True, "function_calling": True, "vision": False},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="gpt-3.5-turbo",
                display_name="GPT-3.5 Turbo",
                provider="openai",
                model_type="chat",
                context_length=16385,
                input_cost_per_1k_tokens=Decimal("0.0015"),
                output_cost_per_1k_tokens=Decimal("0.002"),
                is_active=True,
                is_default=False,
                capabilities={"streaming": True, "function_calling": True, "vision": False},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="gpt-4",
                display_name="GPT-4 Turbo",
                provider="openai",
                model_type="chat",
                context_length=128000,
                input_cost_per_1k_tokens=Decimal("0.01"),
                output_cost_per_1k_tokens=Decimal("0.03"),
                is_active=True,
                is_default=False,
                capabilities={"streaming": True, "function_calling": True, "vision": True},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="claude-3-haiku",
                display_name="Claude 3 Haiku",
                provider="anthropic",
                model_type="chat",
                context_length=200000,
                input_cost_per_1k_tokens=Decimal("0.00025"),
                output_cost_per_1k_tokens=Decimal("0.00125"),
                is_active=True,
                is_default=False,
                capabilities={"streaming": True, "function_calling": True, "vision": True},
            ),
            Model(
                id=uuid.uuid4(),
                model_id="text-embedding-ada-002",
                display_name="Text Embedding Ada-002",
                provider="openai",
                model_type="embedding",
                context_length=8191,
                input_cost_per_1k_tokens=Decimal("0.0001"),
                output_cost_per_1k_tokens=None,
                is_active=True,
                is_default=True,
                capabilities={"streaming": False, "function_calling": False, "vision": False},
            ),
        ]
        
        for model in models:
            session.add(model)
        
        # Create provider pricing
        print("💰 Creating provider pricing...")
        
        pricing_data = [
            {
                "provider_name": "openai",
                "model_pattern": "gpt-4",
                "input_cost_per_1k": Decimal("0.01"),
                "output_cost_per_1k": Decimal("0.03"),
                "currency": "USD",
            },
            {
                "provider_name": "openai",
                "model_pattern": "gpt-3.5-turbo",
                "input_cost_per_1k": Decimal("0.0015"),
                "output_cost_per_1k": Decimal("0.002"),
                "currency": "USD",
            },
            {
                "provider_name": "openai",
                "model_pattern": "text-embedding-ada-002",
                "input_cost_per_1k": Decimal("0.0001"),
                "output_cost_per_1k": Decimal("0"),
                "currency": "USD",
            },
            {
                "provider_name": "anthropic",
                "model_pattern": "claude-3-opus",
                "input_cost_per_1k": Decimal("0.015"),
                "output_cost_per_1k": Decimal("0.075"),
                "currency": "USD",
            },
            {
                "provider_name": "anthropic",
                "model_pattern": "claude-3-sonnet",
                "input_cost_per_1k": Decimal("0.003"),
                "output_cost_per_1k": Decimal("0.015"),
                "currency": "USD",
            },
            {
                "provider_name": "anthropic",
                "model_pattern": "claude-3-haiku",
                "input_cost_per_1k": Decimal("0.00025"),
                "output_cost_per_1k": Decimal("0.00125"),
                "currency": "USD",
            },
            {
                "provider_name": "mock",
                "model_pattern": "mistral-7b",
                "input_cost_per_1k": Decimal("0.0005"),
                "output_cost_per_1k": Decimal("0.0015"),
                "currency": "USD",
            },
        ]
        
        for p in pricing_data:
            pricing = ProviderPricing(
                id=uuid.uuid4(),
                **p,
                is_active=True,
                effective_from=date.today(),
            )
            session.add(pricing)
        
        # Commit all changes
        await session.commit()
        
        print("\n✅ Database seeding completed successfully!")
        print("\n📊 Summary:")
        print(f"   - 2 users created (admin, demo)")
        print(f"   - 7 models registered")
        print(f"   - 7 provider pricing entries created")
        print("\n🌐 You can now start the application:")
        print("   docker-compose up -d")
        print("\n📖 Or run tests:")
        print("   pytest")


if __name__ == "__main__":
    asyncio.run(seed_data())
