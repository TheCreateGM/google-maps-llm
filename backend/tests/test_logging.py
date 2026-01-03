"""
Unit tests for enhanced logging configuration and structured logging.

Tests the logging setup, formatters, and structured logging functions
to ensure proper log formatting and context inclusion.
"""

import pytest
import json
import logging
from unittest.mock import patch, MagicMock
from io import StringIO

from app.config.logging import (
    StructuredFormatter,
    HumanReadableFormatter,
    setup_logging,
    configure_loggers,
    get_logger,
    log_api_request,
    log_api_response,
    log_google_maps_request,
    log_google_maps_response,
    log_cache_operation,
    log_error
)
from app.exceptions import GoogleMapsAuthError, LocationServiceError


class TestStructuredFormatter:
    """Test cases for StructuredFormatter class."""
    
    @pytest.fixture
    def formatter(self):
        """Create StructuredFormatter instance for testing."""
        return StructuredFormatter()
    
    def test_basic_log_formatting(self, formatter):
        """Test basic log record formatting."""
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test.logger"
        assert log_data["message"] == "Test message"
        assert log_data["module"] == "test_module"
        assert log_data["function"] == "test_function"
        assert log_data["line"] == 42
        assert "timestamp" in log_data
    
    def test_log_with_exception(self, formatter):
        """Test log formatting with exception information."""
        try:
            raise ValueError("Test exception")
        except ValueError:
            import sys
            exc_info = sys.exc_info()
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.ERROR,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Error occurred",
            args=(),
            exc_info=exc_info
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert "exception" in log_data
        assert log_data["exception"]["type"] == "ValueError"
        assert log_data["exception"]["message"] == "Test exception"
        assert log_data["exception"]["traceback"] is not None
    
    def test_log_with_extra_fields(self, formatter):
        """Test log formatting with extra fields."""
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        # Add extra fields
        record.request_id = "req-123"
        record.user_id = "user-456"
        record.custom_field = {"nested": "value"}
        
        result = formatter.format(record)
        log_data = json.loads(result)
        
        assert "extra" in log_data
        assert log_data["extra"]["request_id"] == "req-123"
        assert log_data["extra"]["user_id"] == "user-456"
        assert log_data["extra"]["custom_field"] == {"nested": "value"}


class TestHumanReadableFormatter:
    """Test cases for HumanReadableFormatter class."""
    
    @pytest.fixture
    def formatter(self):
        """Create HumanReadableFormatter instance for testing."""
        return HumanReadableFormatter()
    
    def test_basic_log_formatting(self, formatter):
        """Test basic log record formatting."""
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        result = formatter.format(record)
        
        assert "[INFO]" in result
        assert "test.logger" in result
        assert "Test message" in result
    
    def test_error_log_with_location(self, formatter):
        """Test error log formatting includes location information."""
        record = logging.LogRecord(
            name="test.logger",
            level=logging.ERROR,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Error message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        result = formatter.format(record)
        
        assert "[ERROR]" in result
        assert "test_module.test_function:42" in result
    
    def test_log_with_extra_fields(self, formatter):
        """Test log formatting with extra fields."""
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.module = "test_module"
        record.funcName = "test_function"
        record.request_id = "req-123"
        record.custom_data = "test"
        
        result = formatter.format(record)
        
        assert "Extra:" in result
        assert "request_id" in result
        assert "custom_data" in result


class TestLoggingSetup:
    """Test cases for logging setup and configuration."""
    
    @patch('app.config.logging.settings')
    def test_setup_logging_production(self, mock_settings):
        """Test logging setup for production environment."""
        mock_settings.environment = "production"
        mock_settings.log_level = "INFO"
        
        with patch('app.config.logging.configure_loggers') as mock_configure:
            setup_logging()
            mock_configure.assert_called_once()
    
    @patch('app.config.logging.settings')
    def test_setup_logging_development(self, mock_settings):
        """Test logging setup for development environment."""
        mock_settings.environment = "development"
        mock_settings.log_level = "DEBUG"
        
        with patch('app.config.logging.configure_loggers') as mock_configure:
            setup_logging()
            mock_configure.assert_called_once()
    
    @patch('app.config.logging.settings')
    def test_configure_loggers(self, mock_settings):
        """Test logger configuration."""
        mock_settings.log_level = "INFO"
        
        configure_loggers()
        
        # Verify specific loggers are configured
        app_logger = logging.getLogger("app")
        api_logger = logging.getLogger("app.api")
        google_maps_logger = logging.getLogger("app.google_maps")
        
        assert app_logger.level == logging.INFO
        assert api_logger.level == logging.INFO
        assert google_maps_logger.level == logging.INFO
    
    def test_get_logger(self):
        """Test get_logger function."""
        logger = get_logger("test.logger")
        
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test.logger"


class TestStructuredLoggingFunctions:
    """Test cases for structured logging functions."""
    
    def test_log_api_request(self):
        """Test log_api_request function."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_api_request(
                method="POST",
                path="/api/find-location",
                query_params={"q": "coffee"},
                request_id="req-123",
                user_id="user-456",
                client_ip="192.168.1.1"
            )
            
            mock_get_logger.assert_called_with("app.api")
            mock_logger.info.assert_called_once()
            
            # Check the extra data passed to logger
            args, kwargs = mock_logger.info.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "api_request"
            assert extra["http_method"] == "POST"
            assert extra["path"] == "/api/find-location"
            assert extra["query_params"] == {"q": "coffee"}
            assert extra["request_id"] == "req-123"
            assert extra["user_id"] == "user-456"
            assert extra["client_ip"] == "192.168.1.1"
    
    def test_log_api_response_success(self):
        """Test log_api_response function for successful response."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_api_response(
                method="POST",
                path="/api/find-location",
                status_code=200,
                response_time_ms=150.5,
                request_id="req-123"
            )
            
            mock_logger.info.assert_called_once()
            
            args, kwargs = mock_logger.info.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "api_response"
            assert extra["status_code"] == 200
            assert extra["response_time_ms"] == 150.5
    
    def test_log_api_response_error(self):
        """Test log_api_response function for error response."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_api_response(
                method="POST",
                path="/api/find-location",
                status_code=400,
                response_time_ms=50.0,
                error_code="VALIDATION_ERROR"
            )
            
            mock_logger.warning.assert_called_once()
            
            args, kwargs = mock_logger.warning.call_args
            extra = kwargs["extra"]
            assert extra["status_code"] == 400
            assert extra["error_code"] == "VALIDATION_ERROR"
    
    def test_log_google_maps_request(self):
        """Test log_google_maps_request function."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            params = {
                "query": "coffee shops",
                "location": "Paris",
                "key": "secret_api_key"
            }
            
            log_google_maps_request(
                endpoint="place/textsearch/json",
                params=params,
                request_id="req-123"
            )
            
            mock_logger.info.assert_called_once()
            
            args, kwargs = mock_logger.info.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "google_maps_request"
            assert extra["endpoint"] == "place/textsearch/json"
            assert extra["params"]["key"] == "***MASKED***"  # API key should be masked
            assert extra["params"]["query"] == "coffee shops"
            assert extra["request_id"] == "req-123"
    
    def test_log_google_maps_response_success(self):
        """Test log_google_maps_response function for successful response."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_google_maps_response(
                endpoint="place/textsearch/json",
                status_code=200,
                response_time_ms=250.0,
                results_count=5,
                api_status="OK",
                request_id="req-123"
            )
            
            mock_logger.info.assert_called_once()
            
            args, kwargs = mock_logger.info.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "google_maps_response"
            assert extra["status_code"] == 200
            assert extra["results_count"] == 5
            assert extra["api_status"] == "OK"
    
    def test_log_google_maps_response_error(self):
        """Test log_google_maps_response function for error response."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_google_maps_response(
                endpoint="place/textsearch/json",
                status_code=403,
                response_time_ms=100.0,
                error_message="API key invalid"
            )
            
            mock_logger.error.assert_called_once()
            
            args, kwargs = mock_logger.error.call_args
            extra = kwargs["extra"]
            assert extra["status_code"] == 403
            assert extra["error_message"] == "API key invalid"
    
    def test_log_google_maps_response_warning(self):
        """Test log_google_maps_response function for warning response."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_google_maps_response(
                endpoint="place/textsearch/json",
                status_code=200,
                response_time_ms=150.0,
                api_status="ZERO_RESULTS"
            )
            
            mock_logger.warning.assert_called_once()
            
            args, kwargs = mock_logger.warning.call_args
            extra = kwargs["extra"]
            assert extra["api_status"] == "ZERO_RESULTS"
    
    def test_log_cache_operation_get_hit(self):
        """Test log_cache_operation function for cache hit."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_cache_operation(
                operation="get",
                cache_key="test_key",
                hit=True,
                request_id="req-123"
            )
            
            mock_logger.debug.assert_called_once()
            
            args, kwargs = mock_logger.debug.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "cache_operation"
            assert extra["operation"] == "get"
            assert extra["cache_key"] == "test_key"
            assert extra["cache_hit"] is True
            assert "HIT" in args[0]
    
    def test_log_cache_operation_get_miss(self):
        """Test log_cache_operation function for cache miss."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_cache_operation(
                operation="get",
                cache_key="test_key",
                hit=False
            )
            
            args, kwargs = mock_logger.debug.call_args
            assert "MISS" in args[0]
    
    def test_log_cache_operation_set(self):
        """Test log_cache_operation function for cache set."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            log_cache_operation(
                operation="set",
                cache_key="test_key",
                ttl=300
            )
            
            args, kwargs = mock_logger.debug.call_args
            extra = kwargs["extra"]
            assert extra["operation"] == "set"
            assert extra["ttl"] == 300
            assert extra["cache_hit"] is None
    
    def test_log_error_with_custom_exception(self):
        """Test log_error function with custom exception."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            exception = GoogleMapsAuthError("Invalid API key")
            context = {"endpoint": "places/search"}
            
            log_error(
                error=exception,
                context=context,
                request_id="req-123",
                user_id="user-456"
            )
            
            mock_logger.error.assert_called_once()
            
            args, kwargs = mock_logger.error.call_args
            extra = kwargs["extra"]
            assert extra["event_type"] == "error"
            assert extra["error_type"] == "GoogleMapsAuthError"
            assert extra["error_message"] == "Invalid API key"
            assert extra["error_code"] == "GOOGLE_MAPS_AUTH_ERROR"
            assert extra["status_code"] == 401
            assert extra["context"] == context
            assert extra["request_id"] == "req-123"
            assert extra["user_id"] == "user-456"
            assert kwargs["exc_info"] is True
    
    def test_log_error_with_generic_exception(self):
        """Test log_error function with generic exception."""
        with patch('app.config.logging.get_logger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            
            exception = ValueError("Generic error")
            
            log_error(error=exception)
            
            args, kwargs = mock_logger.error.call_args
            extra = kwargs["extra"]
            assert extra["error_type"] == "ValueError"
            assert extra["error_message"] == "Generic error"
            assert "error_code" not in extra  # Generic exceptions don't have error codes
            assert "status_code" not in extra


class TestLoggingIntegration:
    """Integration tests for logging functionality."""
    
    def test_structured_logging_with_real_logger(self):
        """Test structured logging with actual logger instance."""
        # Create a string buffer to capture log output
        log_buffer = StringIO()
        handler = logging.StreamHandler(log_buffer)
        handler.setFormatter(StructuredFormatter())
        
        # Create and configure logger
        logger = logging.getLogger("test.integration")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        
        # Log a message with extra data
        logger.info("Test message", extra={
            "request_id": "req-123",
            "user_id": "user-456",
            "custom_data": {"nested": "value"}
        })
        
        # Parse the logged output
        log_output = log_buffer.getvalue().strip()
        log_data = json.loads(log_output)
        
        assert log_data["message"] == "Test message"
        assert log_data["level"] == "INFO"
        assert log_data["extra"]["request_id"] == "req-123"
        assert log_data["extra"]["custom_data"]["nested"] == "value"
    
    def test_human_readable_logging_with_real_logger(self):
        """Test human-readable logging with actual logger instance."""
        # Create a string buffer to capture log output
        log_buffer = StringIO()
        handler = logging.StreamHandler(log_buffer)
        handler.setFormatter(HumanReadableFormatter())
        
        # Create and configure logger
        logger = logging.getLogger("test.integration.human")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        
        # Log a message
        logger.info("Human readable test message")
        
        # Check the logged output
        log_output = log_buffer.getvalue().strip()
        
        assert "[INFO]" in log_output
        assert "test.integration.human" in log_output
        assert "Human readable test message" in log_output
    
    def test_logging_with_exception_context(self):
        """Test logging with exception context."""
        log_buffer = StringIO()
        handler = logging.StreamHandler(log_buffer)
        handler.setFormatter(StructuredFormatter())
        
        logger = logging.getLogger("test.exception")
        logger.setLevel(logging.ERROR)
        logger.addHandler(handler)
        
        try:
            raise LocationServiceError("Service failed", "SERVICE_ERROR", 500)
        except LocationServiceError as e:
            logger.error("Exception occurred", exc_info=True, extra={
                "error_code": e.error_code,
                "status_code": e.status_code
            })
        
        log_output = log_buffer.getvalue().strip()
        log_data = json.loads(log_output)
        
        assert log_data["message"] == "Exception occurred"
        assert log_data["level"] == "ERROR"
        assert log_data["exception"]["type"] == "LocationServiceError"
        assert log_data["exception"]["message"] == "Service failed"
        assert log_data["extra"]["error_code"] == "SERVICE_ERROR"
        assert log_data["extra"]["status_code"] == 500