"""
Unit tests for configuration loading, validation, and environment variable parsing.

This module tests the Settings class from src.config, ensuring that:
- Configuration loads correctly from environment variables
- Default values are applied when environment variables are not set
- Validation rules are enforced for all configuration fields
- Database URLs are constructed correctly
- Invalid configurations raise appropriate errors
"""

import os
from typing import Any, Dict, Generator
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from src.config import Settings, get_settings


@pytest.fixture
def clean_env() -> Generator[None, None, None]:
    """
    Fixture to ensure clean environment for each test.
    
    Saves current environment variables, clears them for the test,
    and restores them after the test completes.
    """
    original_env = os.environ.copy()
    
    # Clear all environment variables that might affect Settings
    env_vars_to_clear = [
        "ENVIRONMENT",
        "APP_NAME",
        "API_VERSION",
        "DEBUG",
        "DATABASE_URL",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "DB_ECHO",
        "DB_POOL_SIZE",
        "DB_MAX_OVERFLOW",
        "SECRET_KEY",
        "ALGORITHM",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "CORS_ORIGINS",
        "CORS_ALLOW_CREDENTIALS",
        "CORS_ALLOW_METHODS",
        "CORS_ALLOW_HEADERS",
    ]
    
    for var in env_vars_to_clear:
        os.environ.pop(var, None)
    
    yield
    
    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def valid_env_vars() -> Dict[str, str]:
    """Fixture providing a complete set of valid environment variables."""
    return {
        "ENVIRONMENT": "production",
        "APP_NAME": "Test Expense Splitter",
        "API_VERSION": "v2",
        "DEBUG": "false",
        "DB_HOST": "testdb.example.com",
        "DB_PORT": "5432",
        "DB_NAME": "test_expenses",
        "DB_USER": "test_user",
        "DB_PASSWORD": "test_password_123",
        "DB_ECHO": "false",
        "DB_POOL_SIZE": "10",
        "DB_MAX_OVERFLOW": "20",
        "SECRET_KEY": "test_secret_key_at_least_32_characters_long_for_security",
        "ALGORITHM": "HS256",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "60",
        "CORS_ORIGINS": "http://localhost:3000,https://example.com",
        "CORS_ALLOW_CREDENTIALS": "true",
        "CORS_ALLOW_METHODS": "GET,POST,PUT,DELETE",
        "CORS_ALLOW_HEADERS": "Content-Type,Authorization",
    }


class TestSettingsDefaults:
    """Test default values when environment variables are not set."""
    
    def test_default_environment(self, clean_env: None) -> None:
        """Test that default environment is 'development'."""
        settings = Settings()
        assert settings.ENVIRONMENT == "development"
    
    def test_default_app_name(self, clean_env: None) -> None:
        """Test that default app name is set correctly."""
        settings = Settings()
        assert settings.APP_NAME == "Team Expense Splitter"
    
    def test_default_api_version(self, clean_env: None) -> None:
        """Test that default API version is 'v1'."""
        settings = Settings()
        assert settings.API_VERSION == "v1"
    
    def test_default_debug_mode(self, clean_env: None) -> None:
        """Test that debug mode defaults to True."""
        settings = Settings()
        assert settings.DEBUG is True
    
    def test_default_database_settings(self, clean_env: None) -> None:
        """Test that database settings have correct defaults."""
        settings = Settings()
        assert settings.DB_HOST == "localhost"
        assert settings.DB_PORT == 5432
        assert settings.DB_NAME == "west_side"
        assert settings.DB_USER == "postgres"
        assert settings.DB_PASSWORD == "postgres"
        assert settings.DB_ECHO is False
        assert settings.DB_POOL_SIZE == 5
        assert settings.DB_MAX_OVERFLOW == 10
    
    def test_default_security_settings(self, clean_env: None) -> None:
        """Test that security settings have correct defaults."""
        settings = Settings()
        assert settings.SECRET_KEY == "dev-secret-key-change-in-production"
        assert settings.ALGORITHM == "HS256"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 30
    
    def test_default_cors_settings(self, clean_env: None) -> None:
        """Test that CORS settings have correct defaults."""
        settings = Settings()
        assert settings.CORS_ORIGINS == ["http://localhost:3000"]
        assert settings.CORS_ALLOW_CREDENTIALS is True
        assert settings.CORS_ALLOW_METHODS == ["*"]
        assert settings.CORS_ALLOW_HEADERS == ["*"]


class TestSettingsEnvironmentVariables:
    """Test loading configuration from environment variables."""
    
    def test_load_all_environment_variables(
        self, clean_env: None, valid_env_vars: Dict[str, str]
    ) -> None:
        """Test that all environment variables are loaded correctly."""
        with patch.dict(os.environ, valid_env_vars):
            settings = Settings()
            
            assert settings.ENVIRONMENT == "production"
            assert settings.APP_NAME == "Test Expense Splitter"
            assert settings.API_VERSION == "v2"
            assert settings.DEBUG is False
            assert settings.DB_HOST == "testdb.example.com"
            assert settings.DB_PORT == 5432
            assert settings.DB_NAME == "test_expenses"
            assert settings.DB_USER == "test_user"
            assert settings.DB_PASSWORD == "test_password_123"
            assert settings.DB_ECHO is False
            assert settings.DB_POOL_SIZE == 10
            assert settings.DB_MAX_OVERFLOW == 20
            assert settings.SECRET_KEY == "test_secret_key_at_least_32_characters_long_for_security"
            assert settings.ALGORITHM == "HS256"
            assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60
    
    def test_boolean_environment_variables(self, clean_env: None) -> None:
        """Test that boolean environment variables are parsed correctly."""
        test_cases = [
            ("true", True),
            ("True", True),
            ("TRUE", True),
            ("1", True),
            ("yes", True),
            ("false", False),
            ("False", False),
            ("FALSE", False),
            ("0", False),
            ("no", False),
        ]
        
        for env_value, expected in test_cases:
            with patch.dict(os.environ, {"DEBUG": env_value}):
                settings = Settings()
                assert settings.DEBUG is expected, f"Failed for DEBUG={env_value}"
    
    def test_integer_environment_variables(self, clean_env: None) -> None:
        """Test that integer environment variables are parsed correctly."""
        with patch.dict(os.environ, {
            "DB_PORT": "3306",
            "DB_POOL_SIZE": "15",
            "DB_MAX_OVERFLOW": "25",
            "ACCESS_TOKEN_EXPIRE_MINUTES": "120",
        }):
            settings = Settings()
            assert settings.DB_PORT == 3306
            assert settings.DB_POOL_SIZE == 15
            assert settings.DB_MAX_OVERFLOW == 25
            assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 120
    
    def test_list_environment_variables(self, clean_env: None) -> None:
        """Test that comma-separated list environment variables are parsed correctly."""
        with patch.dict(os.environ, {
            "CORS_ORIGINS": "http://localhost:3000,https://example.com,https://app.example.com",
            "CORS_ALLOW_METHODS": "GET,POST,PUT,DELETE,PATCH",
            "CORS_ALLOW_HEADERS": "Content-Type,Authorization,X-Custom-Header",
        }):
            settings = Settings()
            assert settings.CORS_ORIGINS == [
                "http://localhost:3000",
                "https://example.com",
                "https://app.example.com",
            ]
            assert settings.CORS_ALLOW_METHODS == ["GET", "POST", "PUT", "DELETE", "PATCH"]
            assert settings.CORS_ALLOW_HEADERS == ["Content-Type", "Authorization", "X-Custom-Header"]


class TestSettingsValidation:
    """Test validation rules for configuration values."""
    
    def test_invalid_environment_value(self, clean_env: None) -> None:
        """Test that invalid environment value raises ValidationError."""
        with patch.dict(os.environ, {"ENVIRONMENT": "invalid"}):
            with pytest.raises(ValidationError) as exc_info:
                Settings()
            
            errors = exc_info.value.errors()
            assert any("ENVIRONMENT" in str(error) for error in errors)
    
    def test_valid_environment_values(self, clean_env: None) -> None:
        """Test that all valid environment values are accepted."""
        valid_environments = ["development", "staging", "production"]
        
        for env in valid_environments:
            with patch.dict(os.environ, {"ENVIRONMENT": env}):
                settings = Settings()
                assert settings.ENVIRONMENT == env
    
    def test_invalid_db_port(self, clean_env: None) -> None:
        """Test that invalid database port raises ValidationError."""
        invalid_ports = ["-1", "0", "65536", "99999", "abc"]
        
        for port in invalid_ports:
            with patch.dict(os.environ, {"DB_PORT": port}):
                with pytest.raises(ValidationError):
                    Settings()
    
    def test_valid_db_port_range(self, clean_env: None) -> None:
        """Test that valid database ports are accepted."""
        valid_ports = ["1", "5432", "3306", "65535"]
        
        for port in valid_ports:
            with patch.dict(os.environ, {"DB_PORT": port}):
                settings = Settings()
                assert settings.DB_PORT == int(port)
    
    def test_invalid_pool_size(self, clean_env: None) -> None:
        """Test that invalid pool size raises ValidationError."""
        with patch.dict(os.environ, {"DB_POOL_SIZE": "0"}):
            with pytest.raises(ValidationError):
                Settings()
    
    def test_invalid_max_overflow(self, clean_env: None) -> None:
        """Test that invalid max overflow raises ValidationError."""
        with patch.dict(os.environ, {"DB_MAX_OVERFLOW": "-1"}):
            with pytest.raises(ValidationError):
                Settings()
    
    def test_invalid_token_expire_minutes(self, clean_env: None) -> None:
        """Test that invalid token expiration raises ValidationError."""
        with patch.dict(os.environ, {"ACCESS_TOKEN_EXPIRE_MINUTES": "0"}):
            with pytest.raises(ValidationError):
                Settings()
    
    def test_empty_secret_key_in_production(self, clean_env: None) -> None:
        """Test that empty secret key in production raises ValidationError."""
        with patch.dict(os.environ, {
            "ENVIRONMENT": "production",
            "SECRET_KEY": "",
        }):
            with pytest.raises(ValidationError):
                Settings()
    
    def test_short_secret_key_in_production(self, clean_env: None) -> None:
        """Test that short secret key in production raises ValidationError."""
        with patch.dict(os.environ, {
            "ENVIRONMENT": "production",
            "SECRET_KEY": "short",
        }):
            with pytest.raises(ValidationError):
                Settings()


class TestDatabaseURL:
    """Test database URL construction."""
    
    def test_database_url_construction(self, clean_env: None) -> None:
        """Test that database URL is constructed correctly from components."""
        with patch.dict(os.environ, {
            "DB_USER": "myuser",
            "DB_PASSWORD": "mypassword",
            "DB_HOST": "db.example.com",
            "DB_PORT": "5432",
            "DB_NAME": "mydb",
        }):
            settings = Settings()
            expected_url = "postgresql://myuser:mypassword@db.example.com:5432/mydb"
            assert str(settings.DATABASE_URL) == expected_url
    
    def test_database_url_with_special_characters(self, clean_env: None) -> None:
        """Test database URL construction with special characters in password."""
        with patch.dict(os.environ, {
            "DB_USER": "user",
            "DB_PASSWORD": "p@ssw0rd!#$",
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_NAME": "testdb",
        }):
            settings = Settings()
            # Password should be URL-encoded
            assert "user" in str(settings.DATABASE_URL)
            assert "localhost" in str(settings.DATABASE_URL)
            assert "testdb" in str(settings.DATABASE_URL)
    
    def test_database_url_override(self, clean_env: None) -> None:
        """Test that DATABASE_URL environment variable overrides individual components."""
        custom_url = "postgresql://custom:pass@custom.host:1234/customdb"
        with patch.dict(os.environ, {
            "DATABASE_URL": custom_url,
            "DB_USER": "ignored",
            "DB_PASSWORD": "ignored",
            "DB_HOST": "ignored",
            "DB_PORT": "9999",
            "DB_NAME": "ignored",
        }):
            settings = Settings()
            assert str(settings.DATABASE_URL) == custom_url


class TestGetSettingsCaching:
    """Test the get_settings function and its caching behavior."""
    
    def test_get_settings_returns_settings_instance(self, clean_env: None) -> None:
        """Test that get_settings returns a Settings instance."""
        settings = get_settings()
        assert isinstance(settings, Settings)
    
    def test_get_settings_caches_result(self, clean_env: None) -> None:
        """Test that get_settings caches and returns the same instance."""
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2
    
    def test_get_settings_cache_clear(self, clean_env: None) -> None:
        """Test that clearing the cache creates a new instance."""
        settings1 = get_settings()
        
        # Clear the cache
        get_settings.cache_clear()
        
        settings2 = get_settings()
        assert settings1 is not settings2


class TestSettingsModelConfig:
    """Test Settings model configuration."""
    
    def test_case_sensitive_environment_variables(self, clean_env: None) -> None:
        """Test that environment variables are case-sensitive."""
        with patch.dict(os.environ, {"environment": "production"}):
            settings = Settings()
            # Should use default since 'environment' (lowercase) is not recognized
            assert settings.ENVIRONMENT == "development"
    
    def test_env_file_configuration(self, clean_env: None) -> None:
        """Test that Settings is configured to read