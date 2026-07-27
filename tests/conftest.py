"""
Pytest configuration and shared fixtures for testing.

This module provides reusable fixtures for database setup, test client creation,
and common test data. Fixtures are scoped appropriately to balance test isolation
with performance.
"""

import os
from typing import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.config import Settings, get_settings
from src.database import get_db
from src.main import app
from src.models.base import Base


# Test database URL - use in-memory SQLite for fast, isolated tests
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """
    Provide test-specific settings.
    
    Override production settings with test configuration.
    Ensures tests run with predictable, isolated configuration.
    
    Returns:
        Settings: Test configuration instance
    """
    return Settings(
        DATABASE_URL=TEST_DATABASE_URL,
        ENVIRONMENT="test",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
        SECRET_KEY="test-secret-key-not-for-production",
    )


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    """
    Create a test database engine.
    
    Uses in-memory SQLite with special configuration for testing:
    - StaticPool to maintain single connection across threads
    - Foreign key enforcement enabled
    - Check same thread disabled for async compatibility
    
    Yields:
        Engine: SQLAlchemy engine for test database
    """
    test_engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,  # Set to True for SQL query debugging
    )
    
    # Enable foreign key constraints for SQLite
    @event.listens_for(test_engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    
    yield test_engine
    
    test_engine.dispose()


@pytest.fixture(scope="function")
def db_session(engine: Engine) -> Generator[Session, None, None]:
    """
    Create a fresh database session for each test.
    
    Creates all tables before the test and drops them after.
    Ensures complete test isolation with clean database state.
    Uses function scope for maximum isolation between tests.
    
    Args:
        engine: SQLAlchemy engine fixture
        
    Yields:
        Session: Database session for test use
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session factory
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # Drop all tables to ensure clean state
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session: Session, test_settings: Settings) -> Generator[TestClient, None, None]:
    """
    Create a test client with database dependency override.
    
    Provides a FastAPI TestClient configured to use the test database.
    Overrides the get_db dependency to inject test session.
    Overrides settings to use test configuration.
    
    Args:
        db_session: Test database session fixture
        test_settings: Test settings fixture
        
    Yields:
        TestClient: FastAPI test client for making requests
    """
    def override_get_db() -> Generator[Session, None, None]:
        """Override database dependency to use test session."""
        try:
            yield db_session
        finally:
            pass  # Session cleanup handled by db_session fixture
    
    def override_get_settings() -> Settings:
        """Override settings dependency to use test configuration."""
        return test_settings
    
    # Override dependencies
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Clear overrides after test
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def async_client(
    db_session: Session,
    test_settings: Settings,
) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an async test client for testing async endpoints.
    
    Provides an httpx AsyncClient for testing asynchronous FastAPI endpoints.
    Useful for testing WebSocket connections and async operations.
    
    Args:
        db_session: Test database session fixture
        test_settings: Test settings fixture
        
    Yields:
        AsyncClient: Async HTTP client for testing
    """
    def override_get_db() -> Generator[Session, None, None]:
        """Override database dependency to use test session."""
        try:
            yield db_session
        finally:
            pass
    
    def override_get_settings() -> Settings:
        """Override settings dependency to use test configuration."""
        return test_settings
    
    # Override dependencies
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    # Clear overrides after test
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def sample_group_data() -> dict:
    """
    Provide sample group data for testing.
    
    Returns:
        dict: Sample group creation payload
    """
    return {
        "name": "Test Group",
    }


@pytest.fixture(scope="function")
def sample_member_data() -> dict:
    """
    Provide sample member data for testing.
    
    Returns:
        dict: Sample member creation payload
    """
    return {
        "name": "Alice",
    }


@pytest.fixture(scope="function")
def sample_expense_data() -> dict:
    """
    Provide sample expense data for testing.
    
    Returns:
        dict: Sample expense creation payload
    """
    return {
        "description": "Team dinner",
        "amount": 120.00,
        "paid_by_id": 1,
        "participant_ids": [1, 2, 3],
    }


@pytest.fixture(scope="function")
def multiple_members_data() -> list[dict]:
    """
    Provide multiple member records for testing.
    
    Returns:
        list[dict]: List of member creation payloads
    """
    return [
        {"name": "Alice"},
        {"name": "Bob"},
        {"name": "Charlie"},
    ]


@pytest.fixture(scope="function")
def multiple_expenses_data() -> list[dict]:
    """
    Provide multiple expense records for testing settlement calculations.
    
    Returns:
        list[dict]: List of expense creation payloads
    """
    return [
        {
            "description": "Dinner",
            "amount": 120.00,
            "paid_by_id": 1,
            "participant_ids": [1, 2, 3],
        },
        {
            "description": "Drinks",
            "amount": 60.00,
            "paid_by_id": 2,
            "participant_ids": [1, 2, 3],
        },
        {
            "description": "Parking",
            "amount": 30.00,
            "paid_by_id": 3,
            "participant_ids": [1, 2, 3],
        },
    ]


@pytest.fixture(autouse=True)
def reset_environment():
    """
    Reset environment variables before each test.
    
    Ensures tests don't interfere with each other through environment state.
    Runs automatically before each test (autouse=True).
    """
    # Store original environment
    original_env = os.environ.copy()
    
    yield
    
    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture(scope="session")
def anyio_backend():
    """
    Configure async backend for pytest-asyncio.
    
    Returns:
        str: Backend name for async operations
    """
    return "asyncio"


# Pytest configuration
def pytest_configure(config):
    """
    Configure pytest with custom markers.
    
    Registers custom markers for test categorization and filtering.
    
    Args:
        config: Pytest configuration object
    """
    config.addinivalue_line(
        "markers",
        "unit: mark test as a unit test (fast, isolated)",
    )
    config.addinivalue_line(
        "markers",
        "integration: mark test as an integration test (slower, uses database)",
    )
    config.addinivalue_line(
        "markers",
        "slow: mark test as slow running",
    )
    config.addinivalue_line(
        "markers",
        "security: mark test as security-related",
    )