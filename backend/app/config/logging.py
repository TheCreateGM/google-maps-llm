"""
Logging configuration for the application.

Provides structured logging with JSON formatting for production environments
and human-readable formatting for development.
"""
import logging
import logging.config
import sys
import json
from typing import Dict, Any, Optional
from datetime import datetime

from .settings import settings


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that outputs structured JSON logs.
    
    Includes additional context like request IDs, user information,
    and structured error details.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        # Base log entry
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception information if present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": self.formatException(record.exc_info) if record.exc_info else None
            }
        
        # Add extra fields from the log record
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in {
                'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
                'module', 'exc_info', 'exc_text', 'stack_info', 'lineno', 'funcName',
                'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
                'processName', 'process', 'getMessage'
            }:
                extra_fields[key] = value
        
        if extra_fields:
            log_entry["extra"] = extra_fields
        
        return json.dumps(log_entry, default=str)


class HumanReadableFormatter(logging.Formatter):
    """
    Human-readable formatter for development environments.
    
    Provides colored output and structured information display.
    """
    
    # Color codes for different log levels
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record for human readability."""
        # Add color if supported
        color = self.COLORS.get(record.levelname, '')
        reset = self.COLORS['RESET'] if color else ''
        
        # Base format
        formatted = f"{color}[{record.levelname}]{reset} {record.name}: {record.getMessage()}"
        
        # Add location information for errors
        if record.levelno >= logging.ERROR:
            formatted += f" ({record.module}.{record.funcName}:{record.lineno})"
        
        # Add exception information if present
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"
        
        # Add extra fields
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in {
                'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
                'module', 'exc_info', 'exc_text', 'stack_info', 'lineno', 'funcName',
                'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
                'processName', 'process', 'getMessage'
            } and not key.startswith('_'):
                extra_fields[key] = value
        
        if extra_fields:
            formatted += f" | Extra: {extra_fields}"
        
        return formatted


def setup_logging() -> None:
    """Configure application logging with structured output."""
    
    # Determine formatter based on environment
    if settings.environment == "production":
        formatter_class = StructuredFormatter
    else:
        formatter_class = HumanReadableFormatter
    
    # Create formatter
    formatter = formatter_class()
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Add handler to root logger
    root_logger.addHandler(console_handler)
    
    # Configure specific loggers
    configure_loggers()


def configure_loggers() -> None:
    """Configure specific application loggers."""
    
    log_level = getattr(logging, settings.log_level.upper())
    
    # Application logger
    app_logger = logging.getLogger("app")
    app_logger.setLevel(log_level)
    
    # API request logger
    api_logger = logging.getLogger("app.api")
    api_logger.setLevel(logging.INFO)
    
    # Google Maps API logger
    google_maps_logger = logging.getLogger("app.google_maps")
    google_maps_logger.setLevel(logging.INFO)
    
    # Location service logger
    location_service_logger = logging.getLogger("app.location_service")
    location_service_logger.setLevel(logging.INFO)
    
    # Cache service logger
    cache_logger = logging.getLogger("app.cache")
    cache_logger.setLevel(logging.INFO)
    
    # Error handling logger
    error_logger = logging.getLogger("app.errors")
    error_logger.setLevel(logging.WARNING)
    
    # FastAPI logger
    fastapi_logger = logging.getLogger("fastapi")
    fastapi_logger.setLevel(logging.INFO)
    
    # Uvicorn logger
    uvicorn_logger = logging.getLogger("uvicorn")
    uvicorn_logger.setLevel(logging.INFO)
    
    # HTTP client logger (for Google Maps API calls)
    httpx_logger = logging.getLogger("httpx")
    httpx_logger.setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance with the specified name."""
    return logging.getLogger(name)


def log_api_request(
    method: str,
    path: str,
    query_params: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None,
    user_id: Optional[str] = None,
    client_ip: Optional[str] = None
) -> None:
    """
    Log an API request with structured information.
    
    Args:
        method: HTTP method
        path: Request path
        query_params: Query parameters
        request_id: Unique request identifier
        user_id: User identifier if available
        client_ip: Client IP address
    """
    logger = get_logger("app.api")
    
    extra = {
        "event_type": "api_request",
        "http_method": method,
        "path": path,
        "query_params": query_params or {},
        "request_id": request_id,
        "user_id": user_id,
        "client_ip": client_ip
    }
    
    logger.info(f"API Request: {method} {path}", extra=extra)


def log_api_response(
    method: str,
    path: str,
    status_code: int,
    response_time_ms: float,
    request_id: Optional[str] = None,
    error_code: Optional[str] = None
) -> None:
    """
    Log an API response with structured information.
    
    Args:
        method: HTTP method
        path: Request path
        status_code: HTTP status code
        response_time_ms: Response time in milliseconds
        request_id: Unique request identifier
        error_code: Error code if response was an error
    """
    logger = get_logger("app.api")
    
    extra = {
        "event_type": "api_response",
        "http_method": method,
        "path": path,
        "status_code": status_code,
        "response_time_ms": response_time_ms,
        "request_id": request_id,
        "error_code": error_code
    }
    
    if status_code >= 400:
        logger.warning(f"API Response: {method} {path} - {status_code} ({response_time_ms:.2f}ms)", extra=extra)
    else:
        logger.info(f"API Response: {method} {path} - {status_code} ({response_time_ms:.2f}ms)", extra=extra)


def log_google_maps_request(
    endpoint: str,
    params: Dict[str, Any],
    request_id: Optional[str] = None
) -> None:
    """
    Log a Google Maps API request.
    
    Args:
        endpoint: API endpoint being called
        params: Request parameters (API key will be masked)
        request_id: Request identifier for correlation
    """
    logger = get_logger("app.google_maps")
    
    # Mask sensitive parameters
    safe_params = params.copy()
    if "key" in safe_params:
        safe_params["key"] = "***MASKED***"
    
    extra = {
        "event_type": "google_maps_request",
        "endpoint": endpoint,
        "params": safe_params,
        "request_id": request_id
    }
    
    logger.info(f"Google Maps API Request: {endpoint}", extra=extra)


def log_google_maps_response(
    endpoint: str,
    status_code: int,
    response_time_ms: float,
    results_count: Optional[int] = None,
    api_status: Optional[str] = None,
    request_id: Optional[str] = None,
    error_message: Optional[str] = None
) -> None:
    """
    Log a Google Maps API response.
    
    Args:
        endpoint: API endpoint that was called
        status_code: HTTP status code
        response_time_ms: Response time in milliseconds
        results_count: Number of results returned
        api_status: Google Maps API status (OK, ZERO_RESULTS, etc.)
        request_id: Request identifier for correlation
        error_message: Error message if request failed
    """
    logger = get_logger("app.google_maps")
    
    extra = {
        "event_type": "google_maps_response",
        "endpoint": endpoint,
        "status_code": status_code,
        "response_time_ms": response_time_ms,
        "results_count": results_count,
        "api_status": api_status,
        "request_id": request_id,
        "error_message": error_message
    }
    
    if status_code >= 400 or error_message:
        logger.error(f"Google Maps API Error: {endpoint} - {status_code} ({response_time_ms:.2f}ms)", extra=extra)
    elif api_status and api_status != "OK":
        logger.warning(f"Google Maps API Warning: {endpoint} - {api_status} ({response_time_ms:.2f}ms)", extra=extra)
    else:
        logger.info(f"Google Maps API Success: {endpoint} - {results_count} results ({response_time_ms:.2f}ms)", extra=extra)


def log_cache_operation(
    operation: str,
    cache_key: str,
    hit: Optional[bool] = None,
    ttl: Optional[int] = None,
    request_id: Optional[str] = None
) -> None:
    """
    Log a cache operation.
    
    Args:
        operation: Cache operation (get, set, delete, etc.)
        cache_key: Cache key being operated on
        hit: Whether operation was a cache hit (for get operations)
        ttl: TTL value (for set operations)
        request_id: Request identifier for correlation
    """
    logger = get_logger("app.cache")
    
    extra = {
        "event_type": "cache_operation",
        "operation": operation,
        "cache_key": cache_key,
        "cache_hit": hit,
        "ttl": ttl,
        "request_id": request_id
    }
    
    if hit is not None:
        result = "HIT" if hit else "MISS"
        logger.debug(f"Cache {operation.upper()}: {result} for key '{cache_key}'", extra=extra)
    else:
        logger.debug(f"Cache {operation.upper()}: key '{cache_key}'", extra=extra)


def log_error(
    error: Exception,
    context: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> None:
    """
    Log an error with structured information.
    
    Args:
        error: The exception that occurred
        context: Additional context information
        request_id: Request identifier for correlation
        user_id: User identifier if available
    """
    logger = get_logger("app.errors")
    
    extra = {
        "event_type": "error",
        "error_type": type(error).__name__,
        "error_message": str(error),
        "context": context or {},
        "request_id": request_id,
        "user_id": user_id
    }
    
    # Add exception-specific details
    if hasattr(error, 'error_code'):
        extra["error_code"] = error.error_code
    if hasattr(error, 'status_code'):
        extra["status_code"] = error.status_code
    if hasattr(error, 'details'):
        extra["error_details"] = error.details
    
    logger.error(f"Error occurred: {type(error).__name__}: {error}", extra=extra, exc_info=True)