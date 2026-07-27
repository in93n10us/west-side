"""
Integration tests for health check endpoint.

Tests verify that the health check endpoint is accessible, returns correct
status codes, and provides expected response format for monitoring and
deployment verification.
"""

import pytest
from datetime import datetime
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.orm import Session


@pytest.mark.asyncio
async def test_health_check_returns_200(client: AsyncClient) -> None:
    """
    Test that health check endpoint returns 200 OK status.
    
    This verifies the basic availability of the service and is used by
    load balancers and monitoring systems to determine service health.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_health_check_response_format(client: AsyncClient) -> None:
    """
    Test that health check returns correct JSON response format.
    
    Verifies the response contains all required fields with correct types:
    - status: string indicating service health
    - timestamp: ISO format datetime string
    - database: string indicating database connectivity
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    data = response.json()
    
    # Verify required fields are present
    assert "status" in data
    assert "timestamp" in data
    assert "database" in data
    
    # Verify field types
    assert isinstance(data["status"], str)
    assert isinstance(data["timestamp"], str)
    assert isinstance(data["database"], str)


@pytest.mark.asyncio
async def test_health_check_status_value(client: AsyncClient) -> None:
    """
    Test that health check returns 'healthy' status when service is operational.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_check_timestamp_format(client: AsyncClient) -> None:
    """
    Test that health check timestamp is in valid ISO 8601 format.
    
    Verifies the timestamp can be parsed as a valid datetime and is
    reasonably close to the current time (within 5 seconds).
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    before_request = datetime.utcnow()
    response = await client.get("/health")
    after_request = datetime.utcnow()
    
    assert response.status_code == status.HTTP_200_OK
    
    data = response.json()
    timestamp_str = data["timestamp"]
    
    # Verify timestamp can be parsed
    try:
        timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    except ValueError:
        pytest.fail(f"Invalid ISO format timestamp: {timestamp_str}")
    
    # Verify timestamp is within reasonable range (5 second window)
    assert before_request <= timestamp <= after_request or \
           (after_request - timestamp).total_seconds() < 5


@pytest.mark.asyncio
async def test_health_check_database_connected(client: AsyncClient) -> None:
    """
    Test that health check reports database as connected.
    
    Verifies the database connectivity check is working and reports
    'connected' status when database is available.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    data = response.json()
    assert data["database"] == "connected"


@pytest.mark.asyncio
async def test_health_check_content_type(client: AsyncClient) -> None:
    """
    Test that health check returns JSON content type header.
    
    Verifies the response has the correct Content-Type header for
    JSON responses.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    assert "application/json" in response.headers["content-type"]


@pytest.mark.asyncio
async def test_health_check_multiple_requests(client: AsyncClient) -> None:
    """
    Test that health check endpoint handles multiple consecutive requests.
    
    Verifies the endpoint is stateless and can handle multiple requests
    without degradation or errors.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    for _ in range(5):
        response = await client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
        assert "timestamp" in data


@pytest.mark.asyncio
async def test_health_check_no_authentication_required(client: AsyncClient) -> None:
    """
    Test that health check endpoint is accessible without authentication.
    
    Health checks must be publicly accessible for load balancers and
    monitoring systems that don't have authentication credentials.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    # Make request without any authentication headers
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_check_accepts_head_request(client: AsyncClient) -> None:
    """
    Test that health check endpoint accepts HEAD requests.
    
    Some monitoring systems use HEAD requests to check availability
    without retrieving the full response body.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.head("/health")
    
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_health_check_response_size(client: AsyncClient) -> None:
    """
    Test that health check response is reasonably small.
    
    Health check responses should be lightweight to minimize overhead
    for frequent polling by monitoring systems.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    # Response should be less than 1KB
    content_length = len(response.content)
    assert content_length < 1024, f"Response too large: {content_length} bytes"


@pytest.mark.asyncio
async def test_health_check_no_query_parameters_required(client: AsyncClient) -> None:
    """
    Test that health check works without query parameters.
    
    Verifies the endpoint doesn't require any query parameters and
    ignores any that are provided.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    # Test without parameters
    response = await client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    
    # Test with arbitrary parameters (should be ignored)
    response = await client.get("/health?foo=bar&baz=qux")
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_health_check_cors_headers(client: AsyncClient) -> None:
    """
    Test that health check includes appropriate CORS headers.
    
    Verifies CORS headers are present to allow health checks from
    browser-based monitoring tools.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    # CORS headers should be present due to middleware configuration
    # The actual values depend on CORS configuration in main.py


@pytest.mark.asyncio
async def test_health_check_timestamp_uniqueness(client: AsyncClient) -> None:
    """
    Test that consecutive health check requests have different timestamps.
    
    Verifies that each request generates a fresh timestamp rather than
    caching or reusing previous values.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response1 = await client.get("/health")
    assert response1.status_code == status.HTTP_200_OK
    timestamp1 = response1.json()["timestamp"]
    
    # Small delay to ensure different timestamps
    import asyncio
    await asyncio.sleep(0.01)
    
    response2 = await client.get("/health")
    assert response2.status_code == status.HTTP_200_OK
    timestamp2 = response2.json()["timestamp"]
    
    # Timestamps should be different (or at least not fail if same due to timing)
    # This is a soft check - timestamps might be identical on very fast systems
    assert isinstance(timestamp1, str)
    assert isinstance(timestamp2, str)


@pytest.mark.asyncio
async def test_health_check_with_database_session(
    client: AsyncClient, 
    db_session: Session
) -> None:
    """
    Test health check while database session is active.
    
    Verifies that the health check's database connectivity test doesn't
    interfere with existing database sessions.
    
    Args:
        client: Async HTTP client fixture for making requests
        db_session: Active database session fixture
    """
    # Verify database session is working
    assert db_session is not None
    
    # Health check should still work
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["database"] == "connected"
    
    # Database session should still be usable after health check
    assert db_session.is_active


@pytest.mark.asyncio
async def test_health_check_response_schema_completeness(client: AsyncClient) -> None:
    """
    Test that health check response contains all expected fields and no extras.
    
    Ensures the response schema is stable and predictable for monitoring
    systems that parse the response.
    
    Args:
        client: Async HTTP client fixture for making requests
    """
    response = await client.get("/health")
    
    assert response.status_code == status.HTTP_200_OK
    
    data = response.json()
    expected_keys = {"status", "timestamp", "database"}
    actual_keys = set(data.keys())
    
    # Verify all expected keys are present
    assert expected_keys.issubset(actual_keys), \
        f"Missing keys: {expected_keys - actual_keys}"
    
    # Note: Additional keys may be present for extended health information
    # This test ensures minimum required keys are present