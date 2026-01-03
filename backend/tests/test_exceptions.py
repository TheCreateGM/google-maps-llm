"""
Unit tests for custom exception classes.

Tests all custom exceptions to ensure proper error handling,
response formatting, and error categorization.
"""

import pytest
from datetime import datetime
from typing import Dict, Any

from app.exceptions import (
    BaseAPIException,
    GoogleMapsAPIError,
    GoogleMapsAuthError,
    GoogleMapsRateLimitError,
    GoogleMapsServiceError,
    GoogleMapsQuotaExceededError,
    GoogleMapsInvalidRequestError,
    GoogleMapsTimeoutError,
    GoogleMapsConnectionError,
    LocationServiceError,
    LocationNotFoundError,
    InvalidLocationQueryError,
    CacheServiceError,
    LocationServiceTimeoutError,
    ValidationError,
    InvalidParameterError,
    MissingParameterError,
    CacheError,
    CacheConnectionError,
    CacheTimeoutError,
    ConfigurationError,
    MissingConfigurationError,
    InvalidConfigurationError,
    RateLimitError,
    SecurityError,
    InvalidInputError,
    AuthenticationError,
    AuthorizationError,
    create_error_response,
    is_client_error,
    is_server_error,
    get_error_category
)


class TestBaseAPIException:
    """Test cases for BaseAPIException class."""
    
    def test_base_exception_creation(self):
        """Test BaseAPIException creation with all parameters."""
        details = {"key": "value", "number": 123}
        exc = BaseAPIException("Test message", "TEST_ERROR", 400, details)
        
        assert exc.message == "Test message"
        assert exc.error_code == "TEST_ERROR"
        assert exc.status_code == 400
        assert exc.details == details
        assert isinstance(exc.timestamp, str)
        assert str(exc) == "Test message"
    
    def test_base_exception_defaults(self):
        """Test BaseAPIException with default values."""
        exc = BaseAPIException("Test message", "TEST_ERROR")
        
        assert exc.status_code == 500
        assert exc.details == {}
    
    def test_to_dict_method(self):
        """Test BaseAPIException to_dict method."""
        details = {"context": "test"}
        exc = BaseAPIException("Test message", "TEST_ERROR", 400, details)
        
        result = exc.to_dict()
        
        assert result["error"] == "Test message"
        assert result["code"] == "TEST_ERROR"
        assert result["details"] == details
        assert "timestamp" in result
    
    def test_to_dict_without_details(self):
        """Test to_dict method without details."""
        exc = BaseAPIException("Test message", "TEST_ERROR")
        
        result = exc.to_dict()
        
        assert "details" not in result
        assert result["error"] == "Test message"
        assert result["code"] == "TEST_ERROR"


class TestGoogleMapsExceptions:
    """Test cases for Google Maps API exception classes."""
    
    def test_google_maps_api_error(self):
        """Test GoogleMapsAPIError base class."""
        details = {"endpoint": "places/search"}
        exc = GoogleMapsAPIError("API error", 500, "GOOGLE_MAPS_ERROR", details)
        
        assert exc.message == "API error"
        assert exc.status_code == 500
        assert exc.error_code == "GOOGLE_MAPS_ERROR"
        assert exc.details == details
    
    def test_google_maps_auth_error_default(self):
        """Test GoogleMapsAuthError with default message."""
        exc = GoogleMapsAuthError()
        
        assert "Invalid or missing" in exc.message
        assert exc.status_code == 401
        assert exc.error_code == "GOOGLE_MAPS_AUTH_ERROR"
    
    def test_google_maps_auth_error_custom(self):
        """Test GoogleMapsAuthError with custom message."""
        details = {"api_key": "***masked***"}
        exc = GoogleMapsAuthError("Custom auth error", details)
        
        assert exc.message == "Custom auth error"
        assert exc.details == details
    
    def test_google_maps_rate_limit_error(self):
        """Test GoogleMapsRateLimitError."""
        exc = GoogleMapsRateLimitError()
        
        assert "rate limit exceeded" in exc.message
        assert exc.status_code == 429
        assert exc.error_code == "GOOGLE_MAPS_RATE_LIMIT"
    
    def test_google_maps_service_error(self):
        """Test GoogleMapsServiceError."""
        exc = GoogleMapsServiceError()
        
        assert "service unavailable" in exc.message
        assert exc.status_code == 502
        assert exc.error_code == "GOOGLE_MAPS_SERVICE_ERROR"
    
    def test_google_maps_quota_exceeded_error(self):
        """Test GoogleMapsQuotaExceededError."""
        exc = GoogleMapsQuotaExceededError()
        
        assert "quota exceeded" in exc.message
        assert exc.status_code == 429
        assert exc.error_code == "GOOGLE_MAPS_QUOTA_EXCEEDED"
    
    def test_google_maps_invalid_request_error(self):
        """Test GoogleMapsInvalidRequestError."""
        exc = GoogleMapsInvalidRequestError()
        
        assert "Invalid request" in exc.message
        assert exc.status_code == 400
        assert exc.error_code == "GOOGLE_MAPS_INVALID_REQUEST"
    
    def test_google_maps_timeout_error(self):
        """Test GoogleMapsTimeoutError."""
        exc = GoogleMapsTimeoutError()
        
        assert "timed out" in exc.message
        assert exc.status_code == 504
        assert exc.error_code == "GOOGLE_MAPS_TIMEOUT"
    
    def test_google_maps_connection_error(self):
        """Test GoogleMapsConnectionError."""
        exc = GoogleMapsConnectionError()
        
        assert "Failed to connect" in exc.message
        assert exc.status_code == 502
        assert exc.error_code == "GOOGLE_MAPS_CONNECTION_ERROR"


class TestLocationServiceExceptions:
    """Test cases for location service exception classes."""
    
    def test_location_service_error(self):
        """Test LocationServiceError base class."""
        details = {"query": "coffee", "location": "Paris"}
        exc = LocationServiceError("Service error", "LOCATION_ERROR", 500, details)
        
        assert exc.message == "Service error"
        assert exc.error_code == "LOCATION_ERROR"
        assert exc.status_code == 500
        assert exc.details == details
    
    def test_location_not_found_error(self):
        """Test LocationNotFoundError."""
        exc = LocationNotFoundError()
        
        assert "Location not found" in exc.message
        assert exc.status_code == 404
        assert exc.error_code == "LOCATION_NOT_FOUND"
    
    def test_invalid_location_query_error(self):
        """Test InvalidLocationQueryError."""
        details = {"invalid_query": ""}
        exc = InvalidLocationQueryError("Empty query", details)
        
        assert exc.message == "Empty query"
        assert exc.status_code == 400
        assert exc.error_code == "INVALID_LOCATION_QUERY"
        assert exc.details == details
    
    def test_cache_service_error(self):
        """Test CacheServiceError."""
        exc = CacheServiceError()
        
        assert "Cache service error" in exc.message
        assert exc.status_code == 500
        assert exc.error_code == "CACHE_SERVICE_ERROR"
    
    def test_location_service_timeout_error(self):
        """Test LocationServiceTimeoutError."""
        exc = LocationServiceTimeoutError()
        
        assert "timed out" in exc.message
        assert exc.status_code == 504
        assert exc.error_code == "LOCATION_SERVICE_TIMEOUT"


class TestValidationExceptions:
    """Test cases for validation exception classes."""
    
    def test_validation_error(self):
        """Test ValidationError base class."""
        details = {"field": "query", "value": ""}
        exc = ValidationError("Validation failed", details)
        
        assert exc.message == "Validation failed"
        assert exc.status_code == 422
        assert exc.error_code == "VALIDATION_ERROR"
        assert exc.details == details
    
    def test_invalid_parameter_error(self):
        """Test InvalidParameterError."""
        exc = InvalidParameterError("max_results", 100)
        
        assert "Invalid value for parameter 'max_results': 100" in exc.message
        assert exc.details["parameter"] == "max_results"
        assert exc.details["invalid_value"] == "100"
    
    def test_invalid_parameter_error_custom_message(self):
        """Test InvalidParameterError with custom message."""
        details = {"context": "test"}
        exc = InvalidParameterError("param", "value", "Custom message", details)
        
        assert exc.message == "Custom message"
        assert exc.details["parameter"] == "param"
        assert exc.details["context"] == "test"
    
    def test_missing_parameter_error(self):
        """Test MissingParameterError."""
        exc = MissingParameterError("required_field")
        
        assert "Missing required parameter: required_field" in exc.message
        assert exc.details["missing_parameter"] == "required_field"


class TestCacheExceptions:
    """Test cases for cache exception classes."""
    
    def test_cache_error(self):
        """Test CacheError base class."""
        exc = CacheError("Cache failed")
        
        assert exc.message == "Cache failed"
        assert exc.status_code == 500
        assert exc.error_code == "CACHE_ERROR"
    
    def test_cache_connection_error(self):
        """Test CacheConnectionError."""
        exc = CacheConnectionError()
        
        assert "Failed to connect to cache" in exc.message
        assert exc.error_code == "CACHE_CONNECTION_ERROR"
    
    def test_cache_timeout_error(self):
        """Test CacheTimeoutError."""
        exc = CacheTimeoutError()
        
        assert "timed out" in exc.message
        assert exc.error_code == "CACHE_TIMEOUT_ERROR"


class TestConfigurationExceptions:
    """Test cases for configuration exception classes."""
    
    def test_configuration_error(self):
        """Test ConfigurationError base class."""
        exc = ConfigurationError("Config error")
        
        assert exc.message == "Config error"
        assert exc.status_code == 500
        assert exc.error_code == "CONFIGURATION_ERROR"
    
    def test_missing_configuration_error(self):
        """Test MissingConfigurationError."""
        exc = MissingConfigurationError("API_KEY")
        
        assert "Missing required configuration: API_KEY" in exc.message
        assert exc.details["missing_config"] == "API_KEY"
    
    def test_invalid_configuration_error(self):
        """Test InvalidConfigurationError."""
        exc = InvalidConfigurationError("timeout", -1, "Must be positive")
        
        assert "Invalid configuration for 'timeout': -1 (Must be positive)" in exc.message
        assert exc.details["config_key"] == "timeout"
        assert exc.details["invalid_value"] == "-1"
        assert exc.details["reason"] == "Must be positive"


class TestSecurityExceptions:
    """Test cases for security exception classes."""
    
    def test_security_error(self):
        """Test SecurityError base class."""
        exc = SecurityError("Security violation")
        
        assert exc.message == "Security violation"
        assert exc.status_code == 403
        assert exc.error_code == "SECURITY_ERROR"
    
    def test_invalid_input_error(self):
        """Test InvalidInputError."""
        exc = InvalidInputError()
        
        assert "Invalid or potentially malicious input" in exc.message
        assert exc.error_code == "INVALID_INPUT"
    
    def test_authentication_error(self):
        """Test AuthenticationError."""
        exc = AuthenticationError()
        
        assert "Authentication failed" in exc.message
        assert exc.error_code == "AUTHENTICATION_ERROR"
    
    def test_authorization_error(self):
        """Test AuthorizationError."""
        exc = AuthorizationError()
        
        assert "Authorization failed" in exc.message
        assert exc.error_code == "AUTHORIZATION_ERROR"


class TestRateLimitError:
    """Test cases for RateLimitError class."""
    
    def test_rate_limit_error_default(self):
        """Test RateLimitError with default values."""
        exc = RateLimitError()
        
        assert "Rate limit exceeded" in exc.message
        assert exc.status_code == 429
        assert exc.error_code == "RATE_LIMIT_EXCEEDED"
        assert exc.retry_after is None
    
    def test_rate_limit_error_with_retry_after(self):
        """Test RateLimitError with retry_after."""
        exc = RateLimitError("Custom message", retry_after=60)
        
        assert exc.message == "Custom message"
        assert exc.retry_after == 60
        assert exc.details["retry_after"] == 60


class TestUtilityFunctions:
    """Test cases for utility functions."""
    
    def test_create_error_response_full(self):
        """Test create_error_response with all options."""
        details = {"field": "value"}
        exc = BaseAPIException("Test error", "TEST_ERROR", 400, details)
        
        response = create_error_response(exc, include_details=True, include_timestamp=True)
        
        assert response["error"] == "Test error"
        assert response["code"] == "TEST_ERROR"
        assert response["details"] == details
        assert "timestamp" in response
    
    def test_create_error_response_minimal(self):
        """Test create_error_response with minimal options."""
        exc = BaseAPIException("Test error", "TEST_ERROR", 400, {"detail": "value"})
        
        response = create_error_response(exc, include_details=False, include_timestamp=False)
        
        assert response["error"] == "Test error"
        assert response["code"] == "TEST_ERROR"
        assert "details" not in response
        assert "timestamp" not in response
    
    def test_is_client_error(self):
        """Test is_client_error function."""
        client_error = BaseAPIException("Client error", "CLIENT_ERROR", 400)
        server_error = BaseAPIException("Server error", "SERVER_ERROR", 500)
        
        assert is_client_error(client_error) is True
        assert is_client_error(server_error) is False
    
    def test_is_server_error(self):
        """Test is_server_error function."""
        client_error = BaseAPIException("Client error", "CLIENT_ERROR", 400)
        server_error = BaseAPIException("Server error", "SERVER_ERROR", 500)
        
        assert is_server_error(client_error) is False
        assert is_server_error(server_error) is True
    
    def test_get_error_category(self):
        """Test get_error_category function."""
        google_error = GoogleMapsAuthError()
        location_error = LocationNotFoundError()
        validation_error = ValidationError()
        cache_error = CacheError("Cache failed")
        config_error = ConfigurationError("Config failed")
        rate_limit_error = RateLimitError()
        security_error = SecurityError("Security failed")
        unknown_error = BaseAPIException("Unknown", "UNKNOWN", 500)
        
        assert get_error_category(google_error) == "google_maps"
        assert get_error_category(location_error) == "location_service"
        assert get_error_category(validation_error) == "validation"
        assert get_error_category(cache_error) == "cache"
        assert get_error_category(config_error) == "configuration"
        assert get_error_category(rate_limit_error) == "rate_limit"
        assert get_error_category(security_error) == "security"
        assert get_error_category(unknown_error) == "unknown"


class TestExceptionInheritance:
    """Test cases for exception inheritance hierarchy."""
    
    def test_google_maps_exceptions_inherit_from_base(self):
        """Test that Google Maps exceptions inherit from BaseAPIException."""
        exc = GoogleMapsAuthError()
        
        assert isinstance(exc, BaseAPIException)
        assert isinstance(exc, GoogleMapsAPIError)
    
    def test_location_service_exceptions_inherit_from_base(self):
        """Test that location service exceptions inherit from BaseAPIException."""
        exc = LocationNotFoundError()
        
        assert isinstance(exc, BaseAPIException)
        assert isinstance(exc, LocationServiceError)
    
    def test_validation_exceptions_inherit_from_base(self):
        """Test that validation exceptions inherit from BaseAPIException."""
        exc = InvalidParameterError("param", "value")
        
        assert isinstance(exc, BaseAPIException)
        assert isinstance(exc, ValidationError)
    
    def test_cache_exceptions_inherit_from_base(self):
        """Test that cache exceptions inherit from BaseAPIException."""
        exc = CacheConnectionError()
        
        assert isinstance(exc, BaseAPIException)
        assert isinstance(exc, CacheError)
    
    def test_security_exceptions_inherit_from_base(self):
        """Test that security exceptions inherit from BaseAPIException."""
        exc = AuthenticationError()
        
        assert isinstance(exc, BaseAPIException)
        assert isinstance(exc, SecurityError)


class TestExceptionSerialization:
    """Test cases for exception serialization and JSON compatibility."""
    
    def test_exception_with_complex_details(self):
        """Test exception with complex details structure."""
        details = {
            "nested": {"key": "value"},
            "list": [1, 2, 3],
            "timestamp": datetime.utcnow().isoformat(),
            "boolean": True,
            "null_value": None
        }
        
        exc = BaseAPIException("Complex error", "COMPLEX_ERROR", 500, details)
        result = exc.to_dict()
        
        assert result["details"] == details
        assert isinstance(result["details"]["nested"], dict)
        assert isinstance(result["details"]["list"], list)
    
    def test_exception_string_representation(self):
        """Test string representation of exceptions."""
        exc = GoogleMapsAuthError("Custom auth message")
        
        assert str(exc) == "Custom auth message"
        assert repr(exc).startswith("GoogleMapsAuthError")