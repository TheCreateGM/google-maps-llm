"""
Custom exception classes for the LLM Maps Integration API.

This module defines all custom exceptions used throughout the application,
providing consistent error handling and response formatting.
"""

from typing import Dict, Any, Optional
from datetime import datetime


class BaseAPIException(Exception):
    """
    Base exception class for all API-related errors.
    
    Provides consistent error structure with message, error code,
    HTTP status code, and optional additional details.
    """
    
    def __init__(
        self, 
        message: str, 
        error_code: str, 
        status_code: int = 500, 
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        self.timestamp = datetime.utcnow().isoformat()
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for JSON serialization."""
        result = {
            "error": self.message,
            "code": self.error_code,
            "timestamp": self.timestamp
        }
        
        if self.details:
            result["details"] = self.details
        
        return result


# Google Maps API Exceptions
class GoogleMapsAPIError(BaseAPIException):
    """Base exception for Google Maps API errors."""
    
    def __init__(self, message: str, status_code: int, error_code: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, status_code, details)


class GoogleMapsAuthError(GoogleMapsAPIError):
    """Exception for Google Maps API authentication errors."""
    
    def __init__(self, message: str = "Invalid or missing Google Maps API key", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 401, "GOOGLE_MAPS_AUTH_ERROR", details)


class GoogleMapsRateLimitError(GoogleMapsAPIError):
    """Exception for Google Maps API rate limit errors."""
    
    def __init__(self, message: str = "Google Maps API rate limit exceeded", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 429, "GOOGLE_MAPS_RATE_LIMIT", details)


class GoogleMapsServiceError(GoogleMapsAPIError):
    """Exception for Google Maps API service unavailability."""
    
    def __init__(self, message: str = "Google Maps API service unavailable", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 502, "GOOGLE_MAPS_SERVICE_ERROR", details)


class GoogleMapsQuotaExceededError(GoogleMapsAPIError):
    """Exception for Google Maps API quota exceeded errors."""
    
    def __init__(self, message: str = "Google Maps API quota exceeded", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 429, "GOOGLE_MAPS_QUOTA_EXCEEDED", details)


class GoogleMapsInvalidRequestError(GoogleMapsAPIError):
    """Exception for Google Maps API invalid request errors."""
    
    def __init__(self, message: str = "Invalid request to Google Maps API", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 400, "GOOGLE_MAPS_INVALID_REQUEST", details)


class GoogleMapsTimeoutError(GoogleMapsAPIError):
    """Exception for Google Maps API timeout errors."""
    
    def __init__(self, message: str = "Google Maps API request timed out", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 504, "GOOGLE_MAPS_TIMEOUT", details)


class GoogleMapsConnectionError(GoogleMapsAPIError):
    """Exception for Google Maps API connection errors."""
    
    def __init__(self, message: str = "Failed to connect to Google Maps API", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 502, "GOOGLE_MAPS_CONNECTION_ERROR", details)


# Location Service Exceptions
class LocationServiceError(BaseAPIException):
    """Base exception for location service errors."""
    
    def __init__(self, message: str, error_code: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, status_code, details)


class LocationNotFoundError(LocationServiceError):
    """Exception for when a location cannot be found or geocoded."""
    
    def __init__(self, message: str = "Location not found", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "LOCATION_NOT_FOUND", 404, details)


class InvalidLocationQueryError(LocationServiceError):
    """Exception for invalid location queries."""
    
    def __init__(self, message: str = "Invalid location query", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "INVALID_LOCATION_QUERY", 400, details)


class CacheServiceError(LocationServiceError):
    """Exception for cache service errors."""
    
    def __init__(self, message: str = "Cache service error", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CACHE_SERVICE_ERROR", 500, details)


class LocationServiceTimeoutError(LocationServiceError):
    """Exception for location service timeout errors."""
    
    def __init__(self, message: str = "Location service request timed out", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "LOCATION_SERVICE_TIMEOUT", 504, details)


# Validation Exceptions
class ValidationError(BaseAPIException):
    """Exception for request validation errors."""
    
    def __init__(self, message: str = "Request validation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR", 422, details)


class InvalidParameterError(ValidationError):
    """Exception for invalid parameter values."""
    
    def __init__(self, parameter: str, value: Any, message: str = None, details: Optional[Dict[str, Any]] = None):
        if not message:
            message = f"Invalid value for parameter '{parameter}': {value}"
        
        error_details = details or {}
        error_details.update({
            "parameter": parameter,
            "invalid_value": str(value)
        })
        
        super().__init__(message, error_details)


class MissingParameterError(ValidationError):
    """Exception for missing required parameters."""
    
    def __init__(self, parameter: str, details: Optional[Dict[str, Any]] = None):
        message = f"Missing required parameter: {parameter}"
        
        error_details = details or {}
        error_details.update({
            "missing_parameter": parameter
        })
        
        super().__init__(message, error_details)


# Cache Exceptions
class CacheError(BaseAPIException):
    """Base exception for cache-related errors."""
    
    def __init__(self, message: str, error_code: str = "CACHE_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, 500, details)


class CacheConnectionError(CacheError):
    """Exception for cache connection errors."""
    
    def __init__(self, message: str = "Failed to connect to cache service", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CACHE_CONNECTION_ERROR", details)


class CacheTimeoutError(CacheError):
    """Exception for cache operation timeouts."""
    
    def __init__(self, message: str = "Cache operation timed out", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CACHE_TIMEOUT_ERROR", details)


# Configuration Exceptions
class ConfigurationError(BaseAPIException):
    """Exception for configuration-related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CONFIGURATION_ERROR", 500, details)


class MissingConfigurationError(ConfigurationError):
    """Exception for missing configuration values."""
    
    def __init__(self, config_key: str, details: Optional[Dict[str, Any]] = None):
        message = f"Missing required configuration: {config_key}"
        
        error_details = details or {}
        error_details.update({
            "missing_config": config_key
        })
        
        super().__init__(message, error_details)


class InvalidConfigurationError(ConfigurationError):
    """Exception for invalid configuration values."""
    
    def __init__(self, config_key: str, value: Any, reason: str = None, details: Optional[Dict[str, Any]] = None):
        message = f"Invalid configuration for '{config_key}': {value}"
        if reason:
            message += f" ({reason})"
        
        error_details = details or {}
        error_details.update({
            "config_key": config_key,
            "invalid_value": str(value),
            "reason": reason
        })
        
        super().__init__(message, error_details)


# Rate Limiting Exceptions
class RateLimitError(BaseAPIException):
    """Exception for rate limiting errors."""
    
    def __init__(
        self, 
        message: str = "Rate limit exceeded", 
        retry_after: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if retry_after:
            error_details["retry_after"] = retry_after
        
        super().__init__(message, "RATE_LIMIT_EXCEEDED", 429, error_details)
        self.retry_after = retry_after


# Security Exceptions
class SecurityError(BaseAPIException):
    """Base exception for security-related errors."""
    
    def __init__(self, message: str, error_code: str = "SECURITY_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_code, 403, details)


class InvalidInputError(SecurityError):
    """Exception for potentially malicious input."""
    
    def __init__(self, message: str = "Invalid or potentially malicious input detected", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "INVALID_INPUT", details)


class AuthenticationError(SecurityError):
    """Exception for authentication failures."""
    
    def __init__(self, message: str = "Authentication failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "AUTHENTICATION_ERROR", details)


class AuthorizationError(SecurityError):
    """Exception for authorization failures."""
    
    def __init__(self, message: str = "Authorization failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "AUTHORIZATION_ERROR", details)


# Utility functions for exception handling
def create_error_response(
    exception: BaseAPIException,
    include_details: bool = True,
    include_timestamp: bool = True
) -> Dict[str, Any]:
    """
    Create a standardized error response from an exception.
    
    Args:
        exception: The exception to convert
        include_details: Whether to include exception details
        include_timestamp: Whether to include timestamp
        
    Returns:
        Dictionary suitable for JSON response
    """
    response = {
        "error": exception.message,
        "code": exception.error_code
    }
    
    if include_details and exception.details:
        response["details"] = exception.details
    
    if include_timestamp:
        response["timestamp"] = exception.timestamp
    
    return response


def is_client_error(exception: BaseAPIException) -> bool:
    """Check if an exception represents a client error (4xx status)."""
    return 400 <= exception.status_code < 500


def is_server_error(exception: BaseAPIException) -> bool:
    """Check if an exception represents a server error (5xx status)."""
    return exception.status_code >= 500


def get_error_category(exception: BaseAPIException) -> str:
    """Get the category of an error based on its type."""
    if isinstance(exception, GoogleMapsAPIError):
        return "google_maps"
    elif isinstance(exception, LocationServiceError):
        return "location_service"
    elif isinstance(exception, ValidationError):
        return "validation"
    elif isinstance(exception, CacheError):
        return "cache"
    elif isinstance(exception, ConfigurationError):
        return "configuration"
    elif isinstance(exception, RateLimitError):
        return "rate_limit"
    elif isinstance(exception, SecurityError):
        return "security"
    else:
        return "unknown"