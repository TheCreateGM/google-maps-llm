"""
FastAPI application main module with configuration and middleware setup.
"""
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.openapi.utils import get_openapi
import time
import logging

from .config.settings import settings
from .config.logging import setup_logging, get_logger
from .middleware.error_handling import ErrorHandlingMiddleware, validation_exception_handler, http_exception_handler
from .routes.location import router as location_router
from fastapi.exceptions import RequestValidationError

# Setup logging
setup_logging()
logger = get_logger("app.main")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    app = FastAPI(
        title="LLM Maps Integration API",
        description="""
        ## Backend API for integrating Google Maps with LLM queries
        
        This API enables Large Language Models (LLMs) to search for locations and places using Google Maps APIs.
        It provides a simple interface for location-based queries and returns structured data with embedded maps.
        
        ### Key Features
        
        * **Location Search**: Find places using natural language queries
        * **Google Maps Integration**: Leverages Google Places API and Geocoding API
        * **Embedded Maps**: Returns HTML for interactive map display
        * **Caching**: Intelligent caching to reduce API calls and improve performance
        * **Error Handling**: Comprehensive error handling with meaningful messages
        
        ### Authentication
        
        This API uses Google Maps API keys for external service authentication.
        Ensure your API key has access to:
        - Google Places API
        - Google Geocoding API  
        - Google Maps Embed API
        
        ### Rate Limiting
        
        The API implements caching and rate limiting to manage Google Maps API usage efficiently.
        Identical queries within the cache TTL period will return cached results.
        
        ### Usage Example
        
        ```python
        import httpx
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/api/find-location",
                json={
                    "query": "coffee shops",
                    "location": "Eiffel Tower, Paris",
                    "max_results": 5
                }
            )
            data = response.json()
        ```
        """,
        version="1.0.0",
        debug=settings.debug,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        contact={
            "name": "LLM Maps Integration API",
            "url": "https://github.com/your-repo/llm-maps-integration",
        },
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT",
        },
        openapi_tags=[
            {
                "name": "location",
                "description": "Location search and mapping operations using Google Maps APIs"
            },
            {
                "name": "health",
                "description": "Service health monitoring and status endpoints"
            },
            {
                "name": "system",
                "description": "System information and API metadata endpoints"
            }
        ]
    )
    
    # Add middleware
    setup_middleware(app)
    
    # Add exception handlers
    setup_exception_handlers(app)
    
    # Add routes
    setup_routes(app)
    
    # Add event handlers
    setup_event_handlers(app)
    
    # Set custom OpenAPI schema
    app.openapi = lambda: custom_openapi(app)
    
    logger.info("FastAPI application created successfully")
    return app


def setup_middleware(app: FastAPI) -> None:
    """Configure application middleware."""
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Trusted host middleware
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure appropriately for production
    )
    
    # Error handling middleware (should be added last)
    app.add_middleware(ErrorHandlingMiddleware)
    
    # Request logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.time()
        
        # Log request
        logger.info(
            f"Request: {request.method} {request.url.path} "
            f"from {request.client.host if request.client else 'unknown'}"
        )
        
        # Process request
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        logger.info(
            f"Response: {response.status_code} "
            f"processed in {process_time:.4f}s"
        )
        
        # Add process time header
        response.headers["X-Process-Time"] = str(process_time)
        
        return response


def setup_exception_handlers(app: FastAPI) -> None:
    """Configure custom exception handlers."""
    
    # Add custom exception handlers
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)


def setup_routes(app: FastAPI) -> None:
    """Configure application routes."""
    
    # Include location routes
    app.include_router(location_router)
    
    # Basic health check endpoint (simpler version)
    @app.get(
        "/health",
        tags=["health"],
        summary="Basic health check",
        description="Simple health check endpoint that returns basic service status",
        responses={
            200: {
                "description": "Service is running",
                "content": {
                    "application/json": {
                        "example": {
                            "status": "healthy",
                            "service": "llm-maps-integration-api",
                            "version": "1.0.0"
                        }
                    }
                }
            }
        }
    )
    async def health_check():
        """
        Basic health check endpoint.
        
        Returns a simple status response indicating the service is running.
        For detailed health information including dependency status, use `/api/health`.
        """
        return {
            "status": "healthy",
            "service": "llm-maps-integration-api",
            "version": "1.0.0"
        }
    
    # Root endpoint
    @app.get(
        "/",
        tags=["system"],
        summary="API information",
        description="Root endpoint providing API metadata and available endpoints",
        responses={
            200: {
                "description": "API information and available endpoints",
                "content": {
                    "application/json": {
                        "example": {
                            "message": "LLM Maps Integration API",
                            "version": "1.0.0",
                            "docs": "/docs",
                            "health": "/health",
                            "api_endpoints": {
                                "find_location": "/api/find-location",
                                "health_detailed": "/api/health"
                            }
                        }
                    }
                }
            }
        }
    )
    async def root():
        """
        Root endpoint with API information.
        
        Provides basic information about the API including:
        - Service name and version
        - Available documentation endpoints
        - Main API endpoints
        
        This endpoint is useful for API discovery and health monitoring.
        """
        return {
            "message": "LLM Maps Integration API",
            "version": "1.0.0",
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "health": "/health",
            "api_endpoints": {
                "find_location": "/api/find-location",
                "health_detailed": "/api/health"
            },
            "description": "Backend API for integrating Google Maps with LLM queries"
        }


def custom_openapi(app: FastAPI):
    """Generate custom OpenAPI schema with enhanced documentation."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
        servers=[
            {
                "url": f"http://{settings.api_host}:{settings.api_port}",
                "description": "Local development server"
            },
            {
                "url": "http://localhost:8000",
                "description": "Default local server"
            }
        ]
    )
    
    # Add custom schema information
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    
    # Add security schemes (for future authentication)
    openapi_schema["components"]["securitySchemes"] = {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "API key for authentication (future implementation)"
        }
    }
    
    # Add custom examples for common error responses
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    if "examples" not in openapi_schema["components"]:
        openapi_schema["components"]["examples"] = {}
    
    openapi_schema["components"]["examples"].update({
        "ValidationError": {
            "summary": "Validation Error Example",
            "value": {
                "error": "Validation failed",
                "code": "VALIDATION_ERROR",
                "details": [
                    {
                        "field": "query",
                        "message": "Query must be at least 2 characters long"
                    }
                ]
            }
        },
        "RateLimitError": {
            "summary": "Rate Limit Error Example", 
            "value": {
                "error": "API rate limit exceeded",
                "code": "RATE_LIMIT",
                "retry_after": 60,
                "message": "Please wait before making another request"
            }
        },
        "ExternalServiceError": {
            "summary": "External Service Error Example",
            "value": {
                "error": "Google Maps API unavailable",
                "code": "EXTERNAL_SERVICE_ERROR",
                "message": "The external service is temporarily unavailable"
            }
        }
    })
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


def setup_event_handlers(app: FastAPI) -> None:
    """Configure application event handlers."""
    
    @app.on_event("startup")
    async def startup_event():
        """Application startup event handler."""
        logger.info("Starting LLM Maps Integration API")
        logger.info(f"Debug mode: {settings.debug}")
        logger.info(f"API will run on {settings.api_host}:{settings.api_port}")
        logger.info("OpenAPI documentation available at /docs")
        logger.info("ReDoc documentation available at /redoc")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Application shutdown event handler."""
        logger.info("Shutting down LLM Maps Integration API")


# Create the application instance
app = create_app()