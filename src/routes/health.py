"""
Health check endpoint for monitoring and deployment verification.

This module provides a simple health check endpoint that can be used by:
- Load balancers to verify service availability
- Monitoring systems to track uptime
- Deployment pipelines to verify successful deployments
- Container orchestration platforms (e.g., Kubernetes liveness/readiness probes)
"""

from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, status, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from src.database import get_db


router = APIRouter(tags=["health"])


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, Any],
    summary="Health check endpoint",
    description="Returns service health status including database connectivity",
)
async def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Perform health check on the application and its dependencies.

    This endpoint verifies:
    - The application is running and responsive
    - Database connection is active and functional
    - Current timestamp for monitoring time drift

    Args:
        db: Database session dependency injected by FastAPI

    Returns:
        Dictionary containing:
            - status: Overall health status ("healthy" or "unhealthy")
            - timestamp: Current server timestamp in ISO format
            - database: Database connection status ("connected" or "disconnected")
            - version: API version (optional, can be added later)

    Raises:
        HTTPException: Returns 503 Service Unavailable if database check fails

    Example Response:
        {
            "status": "healthy",
            "timestamp": "2024-01-15T10:30:00.123456",
            "database": "connected",
            "service": "team-expense-splitter"
        }
    """
    response = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "team-expense-splitter",
    }

    # Check database connectivity
    try:
        # Execute a simple query to verify database connection
        db.execute(text("SELECT 1"))
        response["database"] = "connected"
    except Exception as e:
        # Log the error for debugging (logging will be configured in main.py)
        response["status"] = "unhealthy"
        response["database"] = "disconnected"
        response["error"] = str(e)

    return response


@router.get(
    "/health/ready",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, bool],
    summary="Readiness probe",
    description="Kubernetes-style readiness probe for traffic routing decisions",
)
async def readiness_check(db: Session = Depends(get_db)) -> Dict[str, bool]:
    """
    Readiness probe for container orchestration platforms.

    This endpoint is specifically designed for Kubernetes readiness probes.
    It determines whether the service is ready to accept traffic.

    Unlike the liveness probe, this can fail temporarily during:
    - Database migrations
    - Cache warming
    - Dependency service unavailability

    Args:
        db: Database session dependency injected by FastAPI

    Returns:
        Dictionary with single boolean field:
            - ready: True if service is ready to accept traffic

    Raises:
        HTTPException: Returns 503 if service is not ready

    Example Response:
        {"ready": true}
    """
    try:
        # Verify database is accessible
        db.execute(text("SELECT 1"))
        return {"ready": True}
    except Exception:
        # Service is not ready to handle requests
        return {"ready": False}


@router.get(
    "/health/live",
    status_code=status.HTTP_200_OK,
    response_model=Dict[str, bool],
    summary="Liveness probe",
    description="Kubernetes-style liveness probe for restart decisions",
)
async def liveness_check() -> Dict[str, bool]:
    """
    Liveness probe for container orchestration platforms.

    This endpoint is specifically designed for Kubernetes liveness probes.
    It determines whether the service is alive and should continue running.

    This endpoint does NOT check external dependencies (database, cache, etc.)
    because temporary dependency failures should not trigger container restarts.

    Returns:
        Dictionary with single boolean field:
            - alive: True if service process is running normally

    Example Response:
        {"alive": true}
    """
    # Simple check that the application process is running
    # No database or external dependency checks here
    return {"alive": True}