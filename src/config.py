"""
Centralized configuration management using environment variables with validation.

This module provides a type-safe configuration system using Pydantic settings.
All configuration values are loaded from environment variables with sensible
defaults and comprehensive validation.
"""

from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings are validated using Pydantic and can be accessed
    through the get_settings() function which provides caching.
    
    Example:
        >>> from src.config import get_settings
        >>> settings = get_settings()
        >>> print(settings.DATABASE_URL)
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )
    
    # Application Settings
    APP_NAME: str = Field(
        default="Team Expense Splitter",
        description="Application name displayed in API documentation"
    )
    
    APP_VERSION: str = Field(
        default="1.0.0",
        description="Application version"
    )
    
    ENVIRONMENT: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment"
    )
    
    DEBUG: bool = Field(
        default=False,
        description="Enable debug mode (should be False in production)"
    )
    
    # Server Settings
    HOST: str = Field(
        default="0.0.0.0",
        description="Server host address"
    )
    
    PORT: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Server port number"
    )
    
    RELOAD: bool = Field(
        default=False,
        description="Enable auto-reload on code changes (development only)"
    )
    
    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/expense_splitter",
        description="PostgreSQL database connection URL"
    )
    
    DATABASE_ECHO: bool = Field(
        default=False,
        description="Enable SQLAlchemy query logging"
    )
    
    DATABASE_POOL_SIZE: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Database connection pool size"
    )
    
    DATABASE_MAX_OVERFLOW: int = Field(
        default=10,
        ge=0,
        le=50,
        description="Maximum overflow connections beyond pool_size"
    )
    
    DATABASE_POOL_TIMEOUT: int = Field(
        default=30,
        ge=1,
        description="Timeout in seconds for getting a connection from the pool"
    )
    
    DATABASE_POOL_RECYCLE: int = Field(
        default=3600,
        ge=60,
        description="Recycle connections after this many seconds"
    )
    
    # Security Settings
    SECRET_KEY: str = Field(
        default="change-me-in-production-use-strong-random-key",
        min_length=32,
        description="Secret key for signing tokens and sessions"
    )
    
    ALLOWED_HOSTS: list[str] = Field(
        default=["*"],
        description="List of allowed host/domain names"
    )
    
    CORS_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="List of allowed CORS origins"
    )
    
    CORS_ALLOW_CREDENTIALS: bool = Field(
        default=True,
        description="Allow credentials in CORS requests"
    )
    
    CORS_ALLOW_METHODS: list[str] = Field(
        default=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        description="Allowed HTTP methods for CORS"
    )
    
    CORS_ALLOW_HEADERS: list[str] = Field(
        default=["*"],
        description="Allowed headers for CORS"
    )
    
    # API Settings
    API_V1_PREFIX: str = Field(
        default="/api/v1",
        description="API version 1 route prefix"
    )
    
    DOCS_URL: Optional[str] = Field(
        default="/docs",
        description="Swagger UI documentation URL (None to disable)"
    )
    
    REDOC_URL: Optional[str] = Field(
        default="/redoc",
        description="ReDoc documentation URL (None to disable)"
    )
    
    OPENAPI_URL: Optional[str] = Field(
        default="/openapi.json",
        description="OpenAPI schema URL (None to disable)"
    )
    
    # Logging Settings
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level"
    )
    
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format"
    )
    
    # Pagination Settings
    DEFAULT_PAGE_SIZE: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Default number of items per page"
    )
    
    MAX_PAGE_SIZE: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum allowed items per page"
    )
    
    # Testing Settings
    TESTING: bool = Field(
        default=False,
        description="Enable testing mode"
    )
    
    TEST_DATABASE_URL: Optional[str] = Field(
        default=None,
        description="Test database URL (overrides DATABASE_URL in tests)"
    )
    
    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment setting."""
        if v not in ["development", "staging", "production"]:
            raise ValueError(
                f"Invalid environment: {v}. "
                "Must be 'development', 'staging', or 'production'"
            )
        return v
    
    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        """Validate secret key in production."""
        environment = info.data.get("ENVIRONMENT", "development")
        if environment == "production" and v == "change-me-in-production-use-strong-random-key":
            raise ValueError(
                "SECRET_KEY must be changed in production environment. "
                "Generate a strong random key using: "
                "python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )
        return v
    
    @field_validator("DEBUG")
    @classmethod
    def validate_debug(cls, v: bool, info) -> bool:
        """Ensure DEBUG is False in production."""
        environment = info.data.get("ENVIRONMENT", "development")
        if environment == "production" and v is True:
            raise ValueError("DEBUG must be False in production environment")
        return v
    
    @field_validator("DATABASE_URL", "TEST_DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate database URL format."""
        if v is None:
            return v
        
        if not v.startswith(("postgresql://", "postgresql+psycopg2://")):
            raise ValueError(
                "DATABASE_URL must be a PostgreSQL connection string "
                "starting with 'postgresql://' or 'postgresql+psycopg2://'"
            )
        return v
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.ENVIRONMENT == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == "production"
    
    @property
    def is_testing(self) -> bool:
        """Check if running in testing mode."""
        return self.TESTING
    
    @property
    def database_url_sync(self) -> str:
        """Get synchronous database URL for SQLAlchemy."""
        if self.TESTING and self.TEST_DATABASE_URL:
            return self.TEST_DATABASE_URL
        return self.DATABASE_URL
    
    @property
    def database_url_async(self) -> str:
        """Get asynchronous database URL for async SQLAlchemy."""
        url = self.database_url_sync
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql+psycopg2://"):
            return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)
        return url
    
    def get_database_config(self) -> dict:
        """
        Get database configuration dictionary for SQLAlchemy engine.
        
        Returns:
            Dictionary with database engine configuration parameters
        """
        return {
            "url": self.database_url_sync,
            "echo": self.DATABASE_ECHO,
            "pool_size": self.DATABASE_POOL_SIZE,
            "max_overflow": self.DATABASE_MAX_OVERFLOW,
            "pool_timeout": self.DATABASE_POOL_TIMEOUT,
            "pool_recycle": self.DATABASE_POOL_RECYCLE,
            "pool_pre_ping": True,  # Verify connections before using
        }
    
    def get_cors_config(self) -> dict:
        """
        Get CORS configuration dictionary for FastAPI middleware.
        
        Returns:
            Dictionary with CORS middleware configuration
        """
        return {
            "allow_origins": self.CORS_ORIGINS,
            "allow_credentials": self.CORS_ALLOW_CREDENTIALS,
            "allow_methods": self.CORS_ALLOW_METHODS,
            "allow_headers": self.CORS_ALLOW_HEADERS,
        }


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    
    This function uses lru_cache to ensure settings are loaded only once
    and reused throughout the application lifecycle.
    
    Returns:
        Settings instance with validated configuration
        
    Example:
        >>> settings = get_settings()
        >>> print(settings.APP_NAME)
        Team Expense Splitter
    """
    return Settings()


# Convenience function for getting database URL
def get_database_url() -> str:
    """
    Get the database URL for the current environment.
    
    Returns:
        Database connection URL string
    """
    settings = get_settings()
    return settings.database_url_sync


# Convenience function for checking environment
def is_production() -> bool:
    """
    Check if application is running in production.
    
    Returns:
        True if ENVIRONMENT is 'production', False otherwise
    """
    return get_settings().is_production


def is_development() -> bool:
    """
    Check if application is running in development.
    
    Returns:
        True if ENVIRONMENT is 'development', False otherwise
    """
    return get_settings().is_development
```