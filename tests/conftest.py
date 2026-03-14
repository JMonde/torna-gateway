"""Configuration for pytest."""

import pytest
from typing import AsyncGenerator


@pytest.fixture
def anyio_backend():
    """Configure anyio backend for async tests."""
    return "asyncio"
