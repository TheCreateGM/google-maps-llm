"""
Location API routes.

This module contains the FastAPI routes for location search operations.
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import JSONResponse

from ..models.location import LocationRequest, LocationResponse
from ..services.location_service import LocationService, LocationServiceError, create_location_service
from ..dependencies import get_location_service

logger = logging.getLogger(__name__)

# Create router for location endpoints
router = APIRouter(
    prefix="/api", 
    tags=["location"],
    responses={
        400: {
            "description": "Bad Request - Invalid input parameters",
            "content": {
                "application/json": {
                    "example": {
                        "error": "Invalid request parameters",
                        "code": "INVALID_REQUEST",
                        "details": ["Query must be at least 2 characters long"]
                    }
                }
            }
        },
        429: {
            "description": "Too Many Requests - Rate limit exceeded",
            "content": {
                "application/json": {
                    "example": {
                        "error": "API rate limit exceeded",
                        "code": "RATE_LIMIT",
                        "retry_after": 60
                    }
                }
            }
        },
        502: {
            "description": "Bad Gateway - External service error",
            "content": {
                "application/json": {
                    "example": {
                        "error": "Google Maps API unavailable",
                        "code": "EXTERNAL_SERVICE_ERROR"
                    }
                }
            }
        }
    }
)


@router.post(
    "/find-location",
    response_model=LocationResponse,
    summary="Find locations and places",
    description="""
    Search for places using Google Maps APIs and return results with embedded map.
    
    This endpoint accepts natural language queries for finding locations and places.
    It uses Google Places API and Geocoding API to find relevant results and returns
    them with an embedded Google Map for visualization.
    
    **Features:**
    - Natural language location queries
    - Google Maps integration with Places and Geocoding APIs
    - Embedded map HTML generation
    - Intelligent caching to reduce API calls
    - Comprehensive error handling
    
    **Query Examples:**
    - "coffee shops near Eiffel Tower"
    - "restaurants in Tokyo"
    - "gas stations near me"
    - "hotels in downtown San Francisco"
    
    **Location Examples:**
    - "Eiffel Tower, Paris"
    - "Times Square, New York"
    - "Tokyo, Japan"
    - "near me" (requires client location)
    """,
    responses={
        200: {
            "description": "Successful location search with places and embedded map",
            "content": {
                "application/json": {
                    "example": {
                        "places": [
                            {
                                "name": "Café de Flore",
                                "address": "172 Boulevard Saint-Germain, 75006 Paris, France",
                                "coordinates": {
                                    "latitude": 48.8566,
                                    "longitude": 2.3522
                                },
                                "rating": 4.2,
                                "price_level": 2,
                                "place_id": "ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
                                "types": ["cafe", "restaurant", "food"]
                            },
                            {
                                "name": "Les Deux Magots",
                                "address": "6 Place Saint-Germain des Prés, 75006 Paris, France",
                                "coordinates": {
                                    "latitude": 48.8534,
                                    "longitude": 2.3330
                                },
                                "rating": 4.0,
                                "price_level": 3,
                                "place_id": "ChIJd7ZhZhZu5kcRVvLXlG2_ABC",
                                "types": ["cafe", "restaurant"]
                            }
                        ],
                        "map_embed_html": "<iframe width='600' height='450' frameborder='0' style='border:0' src='https://www.google.com/maps/embed/v1/search?key=YOUR_API_KEY&q=coffee+shops+near+Eiffel+Tower+Paris' allowfullscreen></iframe>",
                        "center_coordinates": {
                            "latitude": 48.8566,
                            "longitude": 2.3522
                        },
                        "query_metadata": {
                            "search_query": "coffee shops",
                            "search_location": "Eiffel Tower, Paris",
                            "results_count": 2,
                            "search_timestamp": "2024-01-15T10:30:00Z",
                            "cache_hit": False,
                            "api_calls_made": 2
                        }
                    }
                }
            }
        }
    }
)
async def find_location(
    request: LocationRequest,
    location_service: LocationService = Depends(get_location_service),
    http_request: Request = None
) -> LocationResponse:
    """
    Find locations based on search query and location context.
    
    This endpoint searches for places using Google Maps APIs and returns
    results with an embedded map showing the found locations.
    
    Args:
        request: Location search request with query and location
        location_service: Injected location service dependency
        http_request: FastAPI request object for logging
        
    Returns:
        LocationResponse with places and embedded map
        
    Raises:
        HTTPException: For various error conditions
    """
    client_ip = "unknown"
    if http_request and http_request.client:
        client_ip = http_request.client.host
    
    logger.info(
        f"Location search request from {client_ip}: "
        f"query='{request.query}', location='{request.location}', "
        f"max_results={request.max_results}"
    )
    
    try:
        # Perform the location search
        response = await location_service.search_places(
            query=request.query,
            location=request.location,
            max_results=request.max_results
        )
        
        logger.info(
            f"Location search successful: found {len(response.places)} places "
            f"for query '{request.query}' near '{request.location}'"
        )
        
        return response
        
    except LocationServiceError as e:
        logger.error(
            f"Location service error for query '{request.query}': "
            f"{e.error_code} - {e.message}"
        )
        
        # Map service errors to appropriate HTTP status codes
        raise HTTPException(
            status_code=e.status_code,
            detail={
                "error": e.message,
                "code": e.error_code,
                "query": request.query,
                "location": request.location
            }
        )
        
    except Exception as e:
        logger.error(
            f"Unexpected error during location search: {e}",
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail={
                "error": "An unexpected error occurred",
                "code": "INTERNAL_SERVER_ERROR"
            }
        )


@router.get(
    "/health",
    tags=["health"],
    summary="Detailed health check",
    description="""
    Comprehensive health check endpoint for the location API service.
    
    This endpoint performs detailed health checks including:
    - Overall service status
    - Google Maps API connectivity and authentication
    - Cache service functionality
    - Dependency availability
    
    **Health Status Values:**
    - `healthy`: All systems operational
    - `degraded`: Some non-critical issues detected
    - `unhealthy`: Critical systems unavailable
    
    **Dependency Checks:**
    - **Google Maps API**: Tests authentication and basic API functionality
    - **Cache Service**: Verifies cache read/write operations
    
    This endpoint is useful for:
    - Load balancer health checks
    - Monitoring system integration
    - Debugging service issues
    - Dependency status verification
    """,
    responses={
        200: {
            "description": "Service is healthy or degraded but functional",
            "content": {
                "application/json": {
                    "examples": {
                        "healthy": {
                            "summary": "All systems healthy",
                            "value": {
                                "status": "healthy",
                                "service": "location-api",
                                "version": "1.0.0",
                                "dependencies": {
                                    "google_maps": "available",
                                    "cache": "available"
                                },
                                "timestamp": "2024-01-15T10:30:00Z"
                            }
                        },
                        "degraded": {
                            "summary": "Some issues detected",
                            "value": {
                                "status": "degraded",
                                "service": "location-api",
                                "version": "1.0.0",
                                "dependencies": {
                                    "google_maps": "available",
                                    "cache": "degraded"
                                },
                                "errors": ["Cache service responding slowly"],
                                "timestamp": "2024-01-15T10:30:00Z"
                            }
                        }
                    }
                }
            }
        },
        503: {
            "description": "Service is unhealthy - critical systems unavailable",
            "content": {
                "application/json": {
                    "example": {
                        "status": "unhealthy",
                        "service": "location-api",
                        "version": "1.0.0",
                        "dependencies": {
                            "google_maps": "unavailable",
                            "cache": "available"
                        },
                        "errors": [
                            "Google Maps API key invalid or expired",
                            "Google Maps API quota exceeded"
                        ],
                        "timestamp": "2024-01-15T10:30:00Z"
                    }
                }
            }
        }
    }
)
async def health_check_detailed(
    location_service: LocationService = Depends(get_location_service)
) -> Dict[str, Any]:
    """
    Detailed health check endpoint for the location API.
    
    This endpoint performs comprehensive health checks including:
    - Service availability
    - Google Maps API connectivity
    - Cache service status
    
    Args:
        location_service: Injected location service dependency
        
    Returns:
        Health status information
        
    Raises:
        HTTPException: If service is unhealthy
    """
    logger.debug("Performing detailed health check")
    
    health_status = {
        "status": "healthy",
        "service": "location-api",
        "version": "1.0.0",
        "dependencies": {},
        "timestamp": None
    }
    
    errors = []
    
    try:
        # Check Google Maps API connectivity
        # We'll do a simple geocoding test to verify API key works
        try:
            # Test with a well-known location
            test_response = await location_service.google_maps_client.geocode("New York City")
            if test_response.results:
                health_status["dependencies"]["google_maps"] = "available"
            else:
                health_status["dependencies"]["google_maps"] = "degraded"
                errors.append("Google Maps API returned no results for test query")
        except Exception as e:
            health_status["dependencies"]["google_maps"] = "unavailable"
            errors.append(f"Google Maps API error: {str(e)}")
        
        # Check cache service
        try:
            # Test cache operations
            test_key = "health_check_test"
            location_service.cache_service.set(test_key, {"test": True}, 1)
            cached_value = location_service.cache_service.get(test_key)
            
            if cached_value and cached_value.get("test"):
                health_status["dependencies"]["cache"] = "available"
            else:
                health_status["dependencies"]["cache"] = "degraded"
                errors.append("Cache service not responding correctly")
                
        except Exception as e:
            health_status["dependencies"]["cache"] = "unavailable"
            errors.append(f"Cache service error: {str(e)}")
        
        # Determine overall health status
        if errors:
            health_status["status"] = "degraded" if any(
                dep == "available" for dep in health_status["dependencies"].values()
            ) else "unhealthy"
            health_status["errors"] = errors
        
        # Add timestamp
        from datetime import datetime
        health_status["timestamp"] = datetime.now().isoformat()
        
        # Return appropriate status code
        if health_status["status"] == "unhealthy":
            logger.warning(f"Health check failed: {errors}")
            raise HTTPException(
                status_code=503,
                detail=health_status
            )
        elif health_status["status"] == "degraded":
            logger.warning(f"Health check degraded: {errors}")
        
        logger.debug("Health check completed successfully")
        return health_status
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Health check failed with unexpected error: {e}", exc_info=True)
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "service": "location-api",
                "version": "1.0.0",
                "error": "Health check failed",
                "details": str(e)
            }
        )