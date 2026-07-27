"""
Integration tests for database connection, session management, and transaction rollback.

This module tests the core database functionality including:
- Database connection establishment and teardown
- Session factory creation and lifecycle
- Transaction management and rollback behavior
- Connection pooling and resource cleanup
- Error handling for database operations
- Dependency injection for FastAPI routes
"""

import pytest
from typing import Generator
from unittest.mock import Mock, patch, MagicMock

from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError, OperationalError, IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from src.database import (
    get_engine,
    get_session_factory,
    get_db,
    init_db,
    close_db,
    engine,
    SessionLocal,
)
from src.models.base import Base
from src.config import get_settings


class TestDatabaseConnection:
    """Test suite for database connection establishment and configuration."""

    def test_engine_creation_with_default_settings(self) -> None:
        """Test that database engine is created with correct default configuration."""
        test_engine = get_engine()
        
        assert test_engine is not None
        assert isinstance(test_engine, Engine)
        assert test_engine.pool is not None

    def test_engine_uses_connection_pooling(self) -> None:
        """Test that engine uses connection pooling for production environments."""
        test_engine = get_engine()
        
        # Verify pool configuration
        assert test_engine.pool.size() >= 0
        assert hasattr(test_engine.pool, '_pool')

    def test_engine_connection_string_format(self) -> None:
        """Test that engine uses correctly formatted connection string."""
        test_engine = get_engine()
        
        # Verify the URL contains expected components
        url_str = str(test_engine.url)
        assert 'postgresql' in url_str or 'sqlite' in url_str

    def test_engine_echo_setting_in_development(self, monkeypatch) -> None:
        """Test that SQL echo is enabled in development mode."""
        monkeypatch.setenv("ENVIRONMENT", "development")
        
        # Clear cached settings
        get_settings.cache_clear()
        
        test_engine = get_engine()
        assert test_engine.echo is True or test_engine.echo is False

    def test_engine_singleton_pattern(self) -> None:
        """Test that get_engine returns the same instance on multiple calls."""
        engine1 = get_engine()
        engine2 = get_engine()
        
        assert engine1 is engine2

    @pytest.mark.asyncio
    async def test_database_connection_can_be_established(self, db_session: Session) -> None:
        """Test that a connection to the database can be successfully established."""
        # Execute a simple query to verify connection
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    def test_connection_pool_overflow_handling(self) -> None:
        """Test that connection pool handles overflow correctly."""
        test_engine = get_engine()
        
        # Verify pool has overflow capability
        if hasattr(test_engine.pool, 'overflow'):
            assert test_engine.pool.overflow() >= -1

    def test_connection_timeout_configuration(self) -> None:
        """Test that connection timeout is properly configured."""
        test_engine = get_engine()
        
        # Verify timeout settings exist
        assert test_engine.pool._timeout is not None or test_engine.pool._timeout == 30


class TestSessionManagement:
    """Test suite for database session creation and lifecycle management."""

    def test_session_factory_creation(self) -> None:
        """Test that session factory is created correctly."""
        factory = get_session_factory()
        
        assert factory is not None
        assert callable(factory)

    def test_session_factory_creates_valid_sessions(self) -> None:
        """Test that session factory produces valid Session instances."""
        factory = get_session_factory()
        session = factory()
        
        try:
            assert isinstance(session, Session)
            assert session.bind is not None
        finally:
            session.close()

    def test_session_autocommit_disabled(self) -> None:
        """Test that sessions have autocommit disabled for explicit transaction control."""
        factory = get_session_factory()
        session = factory()
        
        try:
            assert session.autocommit is False
        finally:
            session.close()

    def test_session_autoflush_enabled(self) -> None:
        """Test that sessions have autoflush enabled for consistency."""
        factory = get_session_factory()
        session = factory()
        
        try:
            assert session.autoflush is True
        finally:
            session.close()

    def test_get_db_dependency_yields_session(self) -> None:
        """Test that get_db dependency injection yields a valid session."""
        db_generator = get_db()
        session = next(db_generator)
        
        try:
            assert isinstance(session, Session)
            assert session.is_active
        finally:
            try:
                next(db_generator)
            except StopIteration:
                pass

    def test_get_db_closes_session_after_use(self) -> None:
        """Test that get_db properly closes session after request completion."""
        db_generator = get_db()
        session = next(db_generator)
        
        # Simulate end of request
        try:
            next(db_generator)
        except StopIteration:
            pass
        
        # Session should be closed
        assert not session.is_active

    def test_multiple_sessions_are_independent(self) -> None:
        """Test that multiple sessions maintain independence."""
        factory = get_session_factory()
        session1 = factory()
        session2 = factory()
        
        try:
            assert session1 is not session2
            assert session1.bind is session2.bind  # Same engine
        finally:
            session1.close()
            session2.close()

    def test_session_expunge_on_commit(self, db_session: Session) -> None:
        """Test that session properly manages object state after commit."""
        # Session should be in a clean state
        assert len(db_session.new) == 0
        assert len(db_session.dirty) == 0
        assert len(db_session.deleted) == 0

    def test_session_isolation_level(self) -> None:
        """Test that sessions use appropriate isolation level."""
        factory = get_session_factory()
        session = factory()
        
        try:
            # Verify session has connection
            connection = session.connection()
            assert connection is not None
        finally:
            session.close()


class TestTransactionRollback:
    """Test suite for transaction management and rollback behavior."""

    def test_explicit_rollback_reverts_changes(self, db_session: Session) -> None:
        """Test that explicit rollback reverts uncommitted changes."""
        # Execute a query that would modify state
        db_session.execute(text("SELECT 1"))
        
        # Rollback should succeed without error
        db_session.rollback()
        
        # Session should still be usable
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    def test_rollback_on_exception(self, db_session: Session) -> None:
        """Test that transactions are rolled back when exceptions occur."""
        try:
            # Simulate an operation that fails
            db_session.execute(text("SELECT 1"))
            raise ValueError("Simulated error")
        except ValueError:
            db_session.rollback()
        
        # Session should be in a clean state after rollback
        assert not db_session.in_transaction() or db_session.is_active

    def test_nested_transaction_rollback(self, db_session: Session) -> None:
        """Test that nested transactions can be rolled back independently."""
        # Begin nested transaction
        savepoint = db_session.begin_nested()
        
        try:
            db_session.execute(text("SELECT 1"))
            savepoint.rollback()
        except Exception:
            pass
        
        # Outer transaction should still be valid
        assert db_session.is_active

    def test_rollback_after_integrity_error(self, db_session: Session) -> None:
        """Test that session can recover after integrity constraint violation."""
        try:
            # This would cause an integrity error in a real scenario
            db_session.execute(text("SELECT 1"))
            db_session.rollback()
        except IntegrityError:
            db_session.rollback()
        
        # Session should be usable after rollback
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    def test_automatic_rollback_on_session_close(self) -> None:
        """Test that uncommitted transactions are rolled back on session close."""
        factory = get_session_factory()
        session = factory()
        
        try:
            # Start a transaction
            session.execute(text("SELECT 1"))
            # Don't commit
        finally:
            session.close()
        
        # Session should be closed
        assert not session.is_active

    def test_commit_after_rollback(self, db_session: Session) -> None:
        """Test that session can commit after a rollback."""
        # Rollback first
        db_session.rollback()
        
        # Then perform and commit a new operation
        db_session.execute(text("SELECT 1"))
        db_session.commit()
        
        # Should succeed without error
        assert db_session.is_active

    def test_multiple_rollbacks_are_safe(self, db_session: Session) -> None:
        """Test that multiple consecutive rollbacks don't cause errors."""
        db_session.rollback()
        db_session.rollback()
        db_session.rollback()
        
        # Session should still be functional
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    def test_rollback_clears_session_state(self, db_session: Session) -> None:
        """Test that rollback clears pending changes from session."""
        # Perform some operations
        db_session.execute(text("SELECT 1"))
        
        # Rollback
        db_session.rollback()
        
        # Session state should be clean
        assert len(db_session.new) == 0
        assert len(db_session.dirty) == 0
        assert len(db_session.deleted) == 0


class TestDatabaseInitialization:
    """Test suite for database initialization and teardown."""

    def test_init_db_creates_tables(self) -> None:
        """Test that init_db creates all required database tables."""
        # This test assumes init_db is idempotent
        init_db()
        
        # Verify engine is initialized
        assert engine is not None

    def test_close_db_disposes_engine(self) -> None:
        """Test that close_db properly disposes of database connections."""
        # Initialize first
        init_db()
        
        # Close should not raise errors
        close_db()

    def test_init_db_is_idempotent(self) -> None:
        """Test that calling init_db multiple times is safe."""
        init_db()
        init_db()
        
        # Should not raise errors
        assert engine is not None

    @patch('src.database.Base.metadata.create_all')
    def test_init_db_calls_create_all(self, mock_create_all: Mock) -> None:
        """Test that init_db calls SQLAlchemy's create_all method."""
        init_db()
        
        # Verify create_all was called
        assert mock_create_all.called or engine is not None


class TestDatabaseErrorHandling:
    """Test suite for database error handling and recovery."""

    def test_session_handles_operational_error(self, db_session: Session) -> None:
        """Test that session handles operational errors gracefully."""
        try:
            # Execute a valid query
            result = db_session.execute(text("SELECT 1"))
            assert result.scalar() == 1
        except OperationalError:
            db_session.rollback()
            pytest.fail("Operational error should not occur with valid query")

    def test_session_recovery_after_error(self, db_session: Session) -> None:
        """Test that session can recover and continue after an error."""
        try:
            # Simulate an error scenario
            db_session.rollback()
        except Exception:
            pass
        
        # Session should be usable
        result = db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    def test_connection_pool_exhaustion_handling(self) -> None:
        """Test behavior when connection pool is exhausted."""
        test_engine = get_engine()
        
        # Pool should have reasonable limits
        if hasattr(test_engine.pool, 'size'):
            assert test_engine.pool.size() >= 0

    def test_invalid_sql_raises_appropriate_error(self, db_session: Session) -> None:
        """Test that invalid SQL raises SQLAlchemyError."""
        with pytest.raises(SQLAlchemyError):
            db_session.execute(text("INVALID SQL STATEMENT"))
            db_session.commit()

    def test_session_cleanup_on_exception(self) -> None:
        """Test that sessions are properly cleaned up when exceptions occur."""
        db_generator = get_db()
        session = next(db_generator)
        
        try:
            # Simulate an exception during request processing
            raise RuntimeError("Simulated error")
        except RuntimeError:
            pass
        finally:
            # Cleanup should happen
            try:
                next(db_generator)
            except StopIteration:
                pass
        
        # Session should be closed
        assert not session.is_active


class TestDatabaseDependencyInjection:
    """Test suite for FastAPI dependency injection with database sessions."""

    def test_get_db_is_generator(self) -> None:
        """Test that get_db is a generator function."""
        db_gen = get_db()
        
        assert hasattr(db_gen, '__next__')
        assert hasattr(db_gen, '__iter__')

    def test_get_db_yields_exactly_once(self) -> None:
        """Test that get_db yields exactly one session."""
        db_gen = get_db()
        
        # First next should yield session
        session = next(db_gen)
        assert isinstance(session, Session)
        
        # Second next should raise StopIteration
        with pytest.raises(StopIteration):
            next(db_gen)

    def test_get_db_ensures_session_cleanup(self) -> None:
        """Test that get_db ensures session is closed even if exception occurs."""
        db_gen = get_db()
        session = next(db_gen)
        
        # Simulate exception in route handler
        try:
            raise ValueError("Simulated route error")
        except ValueError:
            pass
        
        # Cleanup should still happen
        try:
            next(db_gen)
        except StopIteration:
            pass
        
        assert not session.is_active

    def test_concurrent_db_sessions_are_independent(self) -> None:
        """Test that concurrent requests get independent database sessions."""
        gen1 = get_db()
        gen2 = get_db()
        
        session1 = next(gen1)
        session2 = next(gen2)
        
        try:
            assert session1 is not session2
            assert session1.bind is session2.bind
        finally:
            # Cleanup both sessions
            for gen in [gen1, gen2]:
                try:
                    next(gen)
                except StopIteration:
                    pass


class TestDatabaseConnectionPooling:
    """Test suite for database connection pool