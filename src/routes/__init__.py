"""
Route initialization and registration module.

This module serves as the central registry for all API route blueprints.
It imports and exposes all route modules for registration with the FastAPI application.
"""

from typing import List
from fastapi import APIRouter

from src.routes.health import router as health_router


def get_routers() -> List[APIRouter]:
    """
    Get all API routers to be registered with the FastAPI application.
    
    This function collects all route blueprints and returns them as a list
    for registration in the main application. Each router is configured with
    appropriate prefixes and tags in their respective modules.
    
    Returns:
        List[APIRouter]: List of all API routers to be registered
        
    Example:
        >>> from src.routes import get_routers
        >>> routers = get_routers()
        >>> for router in routers:
        ...     app.include_router(router)
    """
    routers = [
        health_router,
        # Additional routers will be added here as they are created:
        # groups_router,
        # members_router,
        # expenses_router,
        # settlements_router,
    ]
    
    return routers


def register_routes(app) -> None:
    """
    Register all API routes with the FastAPI application.
    
    This is a convenience function that automatically includes all routers
    in the application. It should be called during application initialization.
    
    Args:
        app: FastAPI application instance
        
    Example:
        >>> from fastapi import FastAPI
        >>> from src.routes import register_routes
        >>> app = FastAPI()
        >>> register_routes(app)
    """
    for router in get_routers():
        app.include_router(router)


# Export commonly used items for convenience
__all__ = [
    "get_routers",
    "register_routes",
    "health_router",
]
```