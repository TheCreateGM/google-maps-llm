"""
Dependency injection for FastAPI application.
"""
from typing import Generator
from fastapi import Depends
import logging

from .config.settings import settings
from .config.logging import get_logger
from .services.location_service import LocationService, create_location_service


def get_settings():
    """Dependency to get application settings."""
    return settings


def get_logger_dependency(name: str = "app") -> Generator[logging.Logger, None, None]:
    """Dependency to get a logger instance."""
    logger = get_logger(name)
    try:
        yield logger
    finally:
        # Cleanup if needed
        pass


def get_location_service() -> LocationService:
    """Dependency to get a location service instance."""
    return create_location_service()


# Common dependencies
SettingsDep = Depends(get_settings)
LoggerDep = Depends(get_logger_dependency)
LocationServiceDep = Depends(get_location_service)