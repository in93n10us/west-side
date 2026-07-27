"""
FastAPI application entry point with app initialization and configuration.

This module creates and configures the FastAPI application instance,
registers routers, sets up middleware, and configures exception handlers.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from src.config import get_settings
from src.database import engine, init_db
from src.exceptions import AppException, DatabaseException, ValidationException
from src.routes import health

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager for startup and shutdown events.
    
    Handles database initialization on startup and cleanup on shutdown.
    
    Args:
        app: FastAPI application instance
        
    Yields:
        None during application runtime
    """
    # Startup: Initialize database tables
    try:
        await init_db()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Failed to initialize database: {e}")
        raise
    
    yield
    
    # Shutdown: Cleanup resources
    await engine.dispose()
    print("Database connections closed")


def create_application() -> FastAPI:
    """
    Factory function to create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description="Team Expense Splitter API - Track shared expenses and calculate settlements",
        version="1.0.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )
    
    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Register routers
    register_routers(app)
    
    return app


def register_routers(app: FastAPI) -> None:
    """
    Register all API routers with the application.
    
    Args:
        app: FastAPI application instance
    """
    app.include_router(
        health.router,
        prefix="/api/v1",
        tags=["health"]
    )
    
    # Additional routers will be registered here as they are created
    # Example:
    # app.include_router(
    #     groups.router,
    #     prefix="/api/v1/groups",
    #     tags=["groups"]
    # )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register custom exception handlers for the application.
    
    Args:
        app: FastAPI application instance
    """
    
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        """
        Handle custom application exceptions.
        
        Args:
            request: The incoming request
            exc: The application exception
            
        Returns:
            JSON response with error details
        """
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )
    
    @app.exception_handler(ValidationException)
    async def validation_exception_handler(
        request: Request, exc: ValidationException
    ) -> JSONResponse:
        """
        Handle validation exceptions.
        
        Args:
            request: The incoming request
            exc: The validation exception
            
        Returns:
            JSON response with validation error details
        """
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "VALIDATION_ERROR",
                "message": exc.message,
                "details": exc.details,
            },
        )
    
    @app.exception_handler(DatabaseException)
    async def database_exception_handler(
        request: Request, exc: DatabaseException
    ) -> JSONResponse:
        """
        Handle database exceptions.
        
        Args:
            request: The incoming request
            exc: The database exception
            
        Returns:
            JSON response with database error details
        """
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "DATABASE_ERROR",
                "message": exc.message if settings.DEBUG else "An internal error occurred",
                "details": exc.details if settings.DEBUG else None,
            },
        )
    
    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """
        Handle FastAPI request validation errors.
        
        Args:
            request: The incoming request
            exc: The request validation error
            
        Returns:
            JSON response with validation error details
        """
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "REQUEST_VALIDATION_ERROR",
                "message": "Invalid request data",
                "details": exc.errors(),
            },
        )
    
    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(
        request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        """
        Handle SQLAlchemy database errors.
        
        Args:
            request: The incoming request
            exc: The SQLAlchemy error
            
        Returns:
            JSON response with error details
        """
        error_message = str(exc) if settings.DEBUG else "A database error occurred"
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "DATABASE_ERROR",
                "message": error_message,
                "details": None,
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Handle unexpected exceptions.
        
        Args:
            request: The incoming request
            exc: The exception
            
        Returns:
            JSON response with error details
        """
        error_message = str(exc) if settings.DEBUG else "An unexpected error occurred"
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": error_message,
                "details": None,
            },
        )


# Create the application instance
app = create_application()


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    """
    Root endpoint providing basic API information.
    
    Returns:
        Dictionary with API name and version
    """
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if settings.DEBUG else "warning",
    )