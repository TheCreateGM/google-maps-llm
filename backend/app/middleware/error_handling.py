"""
Error handling middleware for FastAPI application.

This module provides comprehensive error handling middleware that catches
various types of exceptions and returns appropriate HTTP responses.
"""

import logging
import traceback
from typing import Dict, Any, Optional
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import ValidationError

from ..exceptions import (
    BaseAPIException,
    LocationServiceError,
    GoogleMapsAPIError,
    ValidationError,
    RateLimitError,
    SecurityError,
    ConfigurationError,
    CacheError,
    create_error_response,
    get_error_category
)
from ..config.logging import log_api_response, log_error

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for comprehensive error handling.
    
    This middleware catches various types of exceptions and converts them
    to appropriate HTTP responses with consistent error formatting.
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process the request and handle any exceptions that occur.
        
        Args:
            request: The incoming HTTP request
            call_next: The next middleware or route handler
            
        Returns:
            HTTP response, either from successful processing or error handling
        """
        try:
            # Process the request
            response = await call_next(request)
            return response
            
        except Exception as exc:
            # Log the exception with full traceback
            logger.error(
                f"Unhandled exception in {request.method} {request.url.path}: {exc}",
                exc_info=True
            )
            
            # Handle the exception and return appropriate response
            return await self._handle_exception(request, exc)
    
    async def _handle_exception(self, request: Request, exc: Exception) -> JSONResponse:
        """
        Handle different types of exceptions and return appropriate responses.
        
        Args:
            request: The HTTP request that caused the exception
            exc: The exception that was raised
            
        Returns:
            JSONResponse with error details
        """
        # Get client IP for logging
        client_ip = "unknown"
        if request.client:
            client_ip = request.client.host
        
        # Handle different exception types
        if isinstance(exc, HTTPException):
            return await self._handle_http_exception(request, exc, client_ip)
        elif isinstance(exc, StarletteHTTPException):
            return await self._handle_starlette_http_exception(request, exc, client_ip)
        elif isinstance(exc, RequestValidationError):
            return await self._handle_validation_error(request, exc, client_ip)
        elif isinstance(exc, ValidationError):
            return await self._handle_pydantic_validation_error(request, exc, client_ip)
        elif isinstance(exc, BaseAPIException):
            return await self._handle_base_api_exception(request, exc, client_ip)
        elif isinstance(exc, LocationServiceError):
            return await self._handle_location_service_error(request, exc, client_ip)
        elif isinstance(exc, GoogleMapsAPIError):
            return await self._handle_google_maps_error(request, exc, client_ip)
        else:
            return await self._handle_generic_exception(request, exc, client_ip)
    
    async def _handle_http_exception(
        self, 
        request: Request, 
        exc: HTTPException, 
        client_ip: str
    ) -> JSONResponse:
        """Handle FastAPI HTTPException."""
        logger.warning(
            f"HTTP exception from {client_ip} on {request.method} {request.url.path}: "
            f"{exc.status_code} - {exc.detail}"
        )
        
        # If detail is already a dict, use it directly
        if isinstance(exc.detail, dict):
            error_detail = exc.detail
        else:
            error_detail = {
                "error": str(exc.detail),
                "code": f"HTTP_{exc.status_code}",
                "path": str(request.url.path),
                "method": request.method
            }
        
        return JSONResponse(
            status_code=exc.status_code,
            content=error_detail
        )
    
    async def _handle_starlette_http_exception(
        self, 
        request: Request, 
        exc: StarletteHTTPException, 
        client_ip: str
    ) -> JSONResponse:
        """Handle Starlette HTTPException."""
        logger.warning(
            f"Starlette HTTP exception from {client_ip} on {request.method} {request.url.path}: "
            f"{exc.status_code} - {exc.detail}"
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": str(exc.detail),
                "code": f"HTTP_{exc.status_code}",
                "path": str(request.url.path),
                "method": request.method
            }
        )
    
    async def _handle_validation_error(
        self, 
        request: Request, 
        exc: RequestValidationError, 
        client_ip: str
    ) -> JSONResponse:
        """Handle FastAPI request validation errors."""
        logger.warning(
            f"Request validation error from {client_ip} on {request.method} {request.url.path}: "
            f"{exc.errors()}"
        )
        
        # Format validation errors for better readability
        formatted_errors = []
        for error in exc.errors():
            field_path = " -> ".join(str(loc) for loc in error["loc"])
            formatted_errors.append({
                "field": field_path,
                "message": error["msg"],
                "type": error["type"],
                "input": error.get("input")
            })
        
        return JSONResponse(
            status_code=422,
            content={
                "error": "Request validation failed",
                "code": "VALIDATION_ERROR",
                "details": formatted_errors,
                "path": str(request.url.path),
                "method": request.method
            }
        )
    
    async def _handle_pydantic_validation_error(
        self, 
        request: Request, 
        exc: ValidationError, 
        client_ip: str
    ) -> JSONResponse:
        """Handle Pydantic validation errors."""
        logger.warning(
            f"Pydantic validation error from {client_ip} on {request.method} {request.url.path}: "
            f"{exc.errors()}"
        )
        
        # Format validation errors
        formatted_errors = []
        for error in exc.errors():
            field_path = " -> ".join(str(loc) for loc in error["loc"])
            formatted_errors.append({
                "field": field_path,
                "message": error["msg"],
                "type": error["type"]
            })
        
        return JSONResponse(
            status_code=400,
            content={
                "error": "Data validation failed",
                "code": "PYDANTIC_VALIDATION_ERROR",
                "details": formatted_errors,
                "path": str(request.url.path),
                "method": request.method
            }
        )
    
    async def _handle_base_api_exception(
        self, 
        request: Request, 
        exc: BaseAPIException, 
        client_ip: str
    ) -> JSONResponse:
        """Handle BaseAPIException and its subclasses."""
        # Log the error with structured information
        error_context = {
            "client_ip": client_ip,
            "path": str(request.url.path),
            "method": request.method,
            "error_category": get_error_category(exc)
        }
        log_error(exc, context=error_context)
        
        # Create response content
        response_content = exc.to_dict()
        response_content.update({
            "path": str(request.url.path),
            "method": request.method
        })
        
        # Add service information for specific error types
        if isinstance(exc, GoogleMapsAPIError):
            response_content["service"] = "google_maps"
        elif isinstance(exc, LocationServiceError):
            response_content["service"] = "location_service"
        elif isinstance(exc, CacheError):
            response_content["service"] = "cache"
        
        # Log API response
        log_api_response(
            method=request.method,
            path=str(request.url.path),
            status_code=exc.status_code,
            response_time_ms=0,  # We don't have timing info here
            error_code=exc.error_code
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content=response_content
        )
    
    async def _handle_location_service_error(
        self, 
        request: Request, 
        exc: LocationServiceError, 
        client_ip: str
    ) -> JSONResponse:
        """Handle LocationServiceError exceptions (legacy method for compatibility)."""
        return await self._handle_base_api_exception(request, exc, client_ip)
    
    async def _handle_google_maps_error(
        self, 
        request: Request, 
        exc: GoogleMapsAPIError, 
        client_ip: str
    ) -> JSONResponse:
        """Handle GoogleMapsAPIError exceptions (legacy method for compatibility)."""
        return await self._handle_base_api_exception(request, exc, client_ip)
    
    async def _handle_generic_exception(
        self, 
        request: Request, 
        exc: Exception, 
        client_ip: str
    ) -> JSONResponse:
        """Handle generic exceptions."""
        logger.error(
            f"Unhandled exception from {client_ip} on {request.method} {request.url.path}: "
            f"{type(exc).__name__}: {exc}",
            exc_info=True
        )
        
        # In production, don't expose internal error details
        error_detail = {
            "error": "An internal server error occurred",
            "code": "INTERNAL_SERVER_ERROR",
            "path": str(request.url.path),
            "method": request.method
        }
        
        # In development, include more details
        try:
            from ..config.settings import settings
            if hasattr(settings, 'debug') and settings.debug:
                error_detail.update({
                    "exception_type": type(exc).__name__,
                    "exception_message": str(exc),
                    "traceback": traceback.format_exc().split('\n')
                })
        except Exception:
            # If we can't get settings, assume production
            pass
        
        return JSONResponse(
            status_code=500,
            content=error_detail
        )


def create_error_response(
    status_code: int,
    error_message: str,
    error_code: str,
    details: Optional[Dict[str, Any]] = None,
    path: Optional[str] = None,
    method: Optional[str] = None
) -> JSONResponse:
    """
    Create a standardized error response.
    
    Args:
        status_code: HTTP status code
        error_message: Human-readable error message
        error_code: Machine-readable error code
        details: Optional additional error details
        path: Optional request path
        method: Optional HTTP method
        
    Returns:
        JSONResponse with standardized error format
    """
    content = {
        "error": error_message,
        "code": error_code
    }
    
    if details:
        content["details"] = details
    
    if path:
        content["path"] = path
    
    if method:
        content["method"] = method
    
    return JSONResponse(
        status_code=status_code,
        content=content
    )


# Custom exception handlers for specific cases
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Custom handler for validation exceptions."""
    return create_error_response(
        status_code=422,
        error_message="Request validation failed",
        error_code="VALIDATION_ERROR",
        details=[{
            "field": " -> ".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        } for error in exc.errors()],
        path=str(request.url.path),
        method=request.method
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom handler for HTTP exceptions."""
    if isinstance(exc.detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail
        )
    
    return create_error_response(
        status_code=exc.status_code,
        error_message=str(exc.detail),
        error_code=f"HTTP_{exc.status_code}",
        path=str(request.url.path),
        method=request.method
    )