"""
Database connection management, session factory, and dependency injection.

This module provides:
- SQLAlchemy engine and session factory configuration
- Database connection lifecycle management
- FastAPI dependency injection for database sessions
- Connection pooling and transaction management
"""

from typing import AsyncGenerator, Generator

from sqlalchemy import create_engine, event, pool
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import settings


# Synchronous database engine
engine: Engine = create_engine(
    settings.DATABASE_URL,
    poolclass=pool.QueuePool,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_pre_ping=True,  # Verify connections before using them
    pool_recycle=3600,  # Recycle connections after 1 hour
    echo=settings.DB_ECHO,  # Log SQL statements in debug mode
    future=True,  # Use SQLAlchemy 2.0 style
)

# Synchronous session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,
    future=True,
)


# Async database engine (for async operations if needed)
async_engine = create_async_engine(
    settings.ASYNC_DATABASE_URL,
    poolclass=pool.AsyncAdaptedQueuePool,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.DB_ECHO,
    future=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    """
    Enable foreign key constraints for SQLite connections.
    
    This event listener is triggered when a new database connection is established.
    For SQLite databases, foreign key constraints are disabled by default and must
    be explicitly enabled.
    
    Args:
        dbapi_conn: The DBAPI connection object
        connection_record: The connection record object
    """
    if settings.DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency injection function for FastAPI routes to get database sessions.
    
    This function creates a new SQLAlchemy session for each request and ensures
    proper cleanup after the request is completed. It handles transaction rollback
    on errors and always closes the session.
    
    Yields:
        Session: SQLAlchemy database session
        
    Example:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        # Rollback on any database error
        db.rollback()
        raise
    finally:
        # Always close the session
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Async dependency injection function for FastAPI async routes.
    
    This function creates a new async SQLAlchemy session for each request and
    ensures proper cleanup. Use this for async route handlers.
    
    Yields:
        AsyncSession: Async SQLAlchemy database session
        
    Example:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_async_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except SQLAlchemyError:
            # Rollback on any database error
            await session.rollback()
            raise
        finally:
            # Always close the session
            await session.close()


def init_db() -> None:
    """
    Initialize the database by creating all tables.
    
    This function should be called during application startup or by the
    database initialization script. It creates all tables defined in the
    SQLAlchemy models.
    
    Note:
        In production, use Alembic migrations instead of this function.
        This is primarily for development and testing environments.
        
    Raises:
        SQLAlchemyError: If table creation fails
    """
    from src.models.base import Base
    
    try:
        Base.metadata.create_all(bind=engine)
    except SQLAlchemyError as e:
        raise RuntimeError(f"Failed to initialize database: {str(e)}") from e


async def init_async_db() -> None:
    """
    Initialize the database asynchronously by creating all tables.
    
    Async version of init_db() for use in async contexts.
    
    Raises:
        SQLAlchemyError: If table creation fails
    """
    from src.models.base import Base
    
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except SQLAlchemyError as e:
        raise RuntimeError(f"Failed to initialize database: {str(e)}") from e


def drop_db() -> None:
    """
    Drop all database tables.
    
    WARNING: This function will delete all data in the database.
    Use only in development and testing environments.
    
    Raises:
        SQLAlchemyError: If table deletion fails
    """
    from src.models.base import Base
    
    try:
        Base.metadata.drop_all(bind=engine)
    except SQLAlchemyError as e:
        raise RuntimeError(f"Failed to drop database tables: {str(e)}") from e


async def drop_async_db() -> None:
    """
    Drop all database tables asynchronously.
    
    WARNING: This function will delete all data in the database.
    Use only in development and testing environments.
    
    Raises:
        SQLAlchemyError: If table deletion fails
    """
    from src.models.base import Base
    
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    except SQLAlchemyError as e:
        raise RuntimeError(f"Failed to drop database tables: {str(e)}") from e


def check_db_connection() -> bool:
    """
    Check if database connection is healthy.
    
    This function attempts to execute a simple query to verify that the
    database connection is working properly. Useful for health checks.
    
    Returns:
        bool: True if connection is healthy, False otherwise
    """
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except SQLAlchemyError:
        return False


async def check_async_db_connection() -> bool:
    """
    Check if async database connection is healthy.
    
    Async version of check_db_connection() for use in async health checks.
    
    Returns:
        bool: True if connection is healthy, False otherwise
    """
    try:
        async with async_engine.connect() as conn:
            await conn.execute("SELECT 1")
        return True
    except SQLAlchemyError:
        return False


def close_db_connections() -> None:
    """
    Close all database connections and dispose of the connection pool.
    
    This function should be called during application shutdown to ensure
    all database connections are properly closed and resources are released.
    """
    engine.dispose()
    async_engine.sync_engine.dispose()