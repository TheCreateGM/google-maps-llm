"""
Location search service layer.

This module provides the LocationService class that orchestrates Google Maps API calls
and caching to provide a unified interface for location search operations.
"""

import logging
import time
from typing import List, Optional, Dict, Any
from urllib.parse import quote

from ..models.location import (
    LocationRequest,
    LocationResponse,
    Place,
    Coordinates
)
from ..models.google_maps import GooglePlace, GeocodingResult
from .google_maps_client import GoogleMapsClient
from .cache_service import CacheService, get_cache_service
from .map_embedding_service import MapEmbeddingService, create_map_embedding_service
from ..config.settings import settings
from ..config.logging import log_cache_operation, log_error
from ..exceptions import (
    GoogleMapsAPIError,
    LocationServiceError,
    LocationNotFoundError,
    InvalidLocationQueryError,
    CacheServiceError,
    LocationServiceTimeoutError
)


logger = logging.getLogger(__name__)


class LocationServiceError(Exception):
    """Base exception for location service errors."""
    
    def __init__(self, message: str, error_code: str, status_code: int = 500, details: dict = None):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class LocationNotFoundError(LocationServiceError):
    """Exception for when a location cannot be found or geocoded."""
    
    def __init__(self, message: str = "Location not found", details: dict = None):
        super().__init__(message, "LOCATION_NOT_FOUND", 404, details)


class InvalidLocationQueryError(LocationServiceError):
    """Exception for invalid location queries."""
    
    def __init__(self, message: str = "Invalid location query", details: dict = None):
        super().__init__(message, "INVALID_LOCATION_QUERY", 400, details)


class CacheServiceError(LocationServiceError):
    """Exception for cache service errors."""
    
    def __init__(self, message: str = "Cache service error", details: dict = None):
        super().__init__(message, "CACHE_SERVICE_ERROR", 500, details)


class LocationServiceTimeoutError(LocationServiceError):
    """Exception for location service timeout errors."""
    
    def __init__(self, message: str = "Location service request timed out", details: dict = None):
        super().__init__(message, "LOCATION_SERVICE_TIMEOUT", 504, details)


class LocationService:
    """
    Service layer for location search operations.
    
    Orchestrates Google Maps API calls and caching to provide a unified
    interface for finding places and generating map embeds.
    """
    
    def __init__(
        self, 
        google_maps_client: Optional[GoogleMapsClient] = None,
        cache_service: Optional[CacheService] = None,
        map_embedding_service: Optional[MapEmbeddingService] = None,
        cache_ttl: int = 300
    ):
        """
        Initialize the location service.
        
        Args:
            google_maps_client: Google Maps API client instance
            cache_service: Cache service instance
            map_embedding_service: Map embedding service instance
            cache_ttl: Cache time-to-live in seconds (default: 300)
        """
        self.google_maps_client = google_maps_client or GoogleMapsClient()
        self.cache_service = cache_service or get_cache_service()
        self.map_embedding_service = map_embedding_service or create_map_embedding_service()
        self.cache_ttl = cache_ttl
    
    async def search_places(
        self, 
        query: str, 
        location: str, 
        max_results: int = 5
    ) -> LocationResponse:
        """
        Search for places combining Places API search with geocoding.
        
        This method first geocodes the location to get coordinates, then searches
        for places near those coordinates. Results are cached to reduce API calls.
        
        Args:
            query: What to search for (e.g., 'coffee shops', 'restaurants')
            location: Where to search (e.g., 'Eiffel Tower', 'Tokyo')
            max_results: Maximum number of results to return
            
        Returns:
            LocationResponse with places and map embed HTML
            
        Raises:
            LocationServiceError: For various service errors
        """
        search_start_time = time.time()
        logger.info(f"Searching places: query='{query}', location='{location}', max_results={max_results}")
        
        # Validate input parameters
        if not query or not query.strip():
            raise InvalidLocationQueryError("Query parameter cannot be empty", {
                "query": query,
                "location": location
            })
        
        if not location or not location.strip():
            raise InvalidLocationQueryError("Location parameter cannot be empty", {
                "query": query,
                "location": location
            })
        
        try:
            # Use cache to avoid redundant API calls
            cached_result = await self._run_async_in_cache(
                query, location, max_results
            )
            
            # Convert cached result to LocationResponse
            response = self._build_location_response(cached_result, query, location)
            
            search_duration_ms = (time.time() - search_start_time) * 1000
            logger.info(f"Place search completed in {search_duration_ms:.2f}ms: {len(response.places)} results")
            
            return response
            
        except GoogleMapsAPIError as e:
            search_duration_ms = (time.time() - search_start_time) * 1000
            error_context = {
                "query": query,
                "location": location,
                "max_results": max_results,
                "search_duration_ms": search_duration_ms,
                "google_maps_error": e.error_code
            }
            log_error(e, context=error_context)
            
            raise LocationServiceError(
                f"Failed to search places: {e.message}",
                e.error_code,
                e.status_code,
                error_context
            )
        except Exception as e:
            search_duration_ms = (time.time() - search_start_time) * 1000
            error_context = {
                "query": query,
                "location": location,
                "max_results": max_results,
                "search_duration_ms": search_duration_ms
            }
            log_error(e, context=error_context)
            
            raise LocationServiceError(
                "An unexpected error occurred during place search",
                "LOCATION_SERVICE_ERROR",
                500,
                error_context
            )
    
    async def _perform_search(self, query: str, location: str, max_results: int) -> Dict[str, Any]:
        """
        Perform the actual search operation (not cached).
        
        Args:
            query: Search query
            location: Location context
            max_results: Maximum results to return
            
        Returns:
            Dictionary with search results and metadata
        """
        search_start_time = time.time()
        
        try:
            # Step 1: Geocode the location to get coordinates
            logger.debug(f"Geocoding location: {location}")
            geocoding_response = await self.google_maps_client.geocode(location)
            
            if not geocoding_response.results:
                logger.warning(f"No geocoding results found for location: {location}")
                raise LocationNotFoundError(f"Location '{location}' could not be found", {
                    "location": location,
                    "geocoding_status": geocoding_response.status
                })
            
            # Use the first geocoding result
            geocoding_result = geocoding_response.results[0]
            center_coords = geocoding_result.geometry.location
            
            logger.debug(f"Geocoded location to: {center_coords}")
            
            # Step 2: Search for places near the geocoded location
            logger.debug(f"Searching places near coordinates: {center_coords}")
            places_response = await self.google_maps_client.places_search(
                query=query,
                location=f"{center_coords['lat']},{center_coords['lng']}",
                max_results=max_results
            )
            
            # Convert Google Places to our Place model
            places = []
            for google_place in places_response.results:
                try:
                    place = self._convert_google_place_to_place(google_place)
                    places.append(place)
                except Exception as e:
                    logger.warning(f"Failed to convert Google Place to Place model: {e}")
                    # Continue with other places instead of failing completely
                    continue
            
            search_duration_ms = (time.time() - search_start_time) * 1000
            logger.info(f"Found {len(places)} places for query '{query}' near '{location}' in {search_duration_ms:.2f}ms")
            
            return {
                "places": [place.model_dump() for place in places],
                "center_coordinates": {
                    "latitude": center_coords["lat"],
                    "longitude": center_coords["lng"]
                },
                "geocoding_result": geocoding_result.model_dump(),
                "search_metadata": {
                    "query": query,
                    "location": location,
                    "results_count": len(places),
                    "geocoded_address": geocoding_result.formatted_address,
                    "search_duration_ms": search_duration_ms
                }
            }
            
        except LocationNotFoundError:
            # Re-raise location not found errors
            raise
        except GoogleMapsAPIError as e:
            # Re-raise Google Maps API errors with additional context
            error_details = e.details.copy() if e.details else {}
            error_details.update({
                "query": query,
                "location": location,
                "max_results": max_results,
                "search_duration_ms": (time.time() - search_start_time) * 1000
            })
            
            # Create new exception with enhanced details
            new_exception = type(e)(e.message, error_details)
            raise new_exception
        except Exception as e:
            search_duration_ms = (time.time() - search_start_time) * 1000
            error_details = {
                "query": query,
                "location": location,
                "max_results": max_results,
                "search_duration_ms": search_duration_ms,
                "error_type": type(e).__name__
            }
            log_error(e, context=error_details)
            
            raise LocationServiceError(
                f"Unexpected error during search operation: {str(e)}",
                "LOCATION_SERVICE_ERROR",
                500,
                error_details
            )
    
    def _convert_google_place_to_place(self, google_place: GooglePlace) -> Place:
        """
        Convert a GooglePlace to our Place model.
        
        Args:
            google_place: Google Place from API response
            
        Returns:
            Place model instance
        """
        coords = google_place.geometry.location
        
        return Place(
            name=google_place.name,
            address=google_place.formatted_address or google_place.vicinity or "Address not available",
            coordinates=Coordinates(
                latitude=coords["lat"],
                longitude=coords["lng"]
            ),
            rating=google_place.rating,
            price_level=google_place.price_level,
            place_id=google_place.place_id,
            types=google_place.types
        )
    
    def _build_location_response(
        self, 
        search_result: Dict[str, Any], 
        query: str, 
        location: str
    ) -> LocationResponse:
        """
        Build a LocationResponse from search results.
        
        Args:
            search_result: Dictionary with search results
            query: Original search query
            location: Original location query
            
        Returns:
            LocationResponse instance
        """
        # Handle case where no results were found
        if not search_result.get("places") or not search_result.get("center_coordinates"):
            return LocationResponse(
                places=[],
                map_embed_html=self._generate_empty_map_embed(),
                center_coordinates=Coordinates(latitude=0.0, longitude=0.0),
                query_metadata={
                    "search_query": query,
                    "search_location": location,
                    "results_count": 0,
                    "error": search_result.get("error", "No results found")
                }
            )
        
        # Convert place dictionaries back to Place objects
        places = [Place(**place_dict) for place_dict in search_result["places"]]
        
        # Get center coordinates
        center_coords = search_result["center_coordinates"]
        center = Coordinates(
            latitude=center_coords["latitude"],
            longitude=center_coords["longitude"]
        )
        
        # Generate map embed HTML
        map_embed_html = self.generate_map_embed(places, center)
        
        # Build query metadata
        search_metadata = search_result.get("search_metadata", {})
        query_metadata = {
            "search_query": query,
            "search_location": location,
            "results_count": len(places),
            "geocoded_address": search_metadata.get("geocoded_address"),
            "search_timestamp": search_metadata.get("search_timestamp")
        }
        
        return LocationResponse(
            places=places,
            map_embed_html=map_embed_html,
            center_coordinates=center,
            query_metadata=query_metadata
        )
    
    def generate_map_embed(self, places: List[Place], center: Coordinates) -> str:
        """
        Generate HTML for embedded Google Maps with place markers.
        
        Args:
            places: List of places to show on the map
            center: Center coordinates for the map
            
        Returns:
            HTML string for embedded Google Map
        """
        if not places:
            return self._generate_empty_map_embed()
        
        # Build markers parameter for multiple places
        markers = []
        for place in places:
            # URL encode the place name for the marker label
            encoded_name = quote(place.name[:50])  # Limit length for URL
            marker = f"{place.coordinates.latitude},{place.coordinates.longitude}"
            markers.append(marker)
        
        # Join markers with pipe separator
        markers_param = "|".join(markers)
        
        # Determine appropriate zoom level based on number of places
        zoom_level = self._calculate_zoom_level(places, center)
        
        # Build the embed URL
        embed_url = (
            f"https://www.google.com/maps/embed/v1/place"
            f"?key={settings.google_maps_api_key}"
            f"&q={quote(f'{center.latitude},{center.longitude}')}"
            f"&zoom={zoom_level}"
        )
        
        # If we have specific places, use the first one as the main location
        if places:
            main_place = places[0]
            embed_url = (
                f"https://www.google.com/maps/embed/v1/place"
                f"?key={settings.google_maps_api_key}"
                f"&q={quote(main_place.name)}"
                f"&center={center.latitude},{center.longitude}"
                f"&zoom={zoom_level}"
            )
        
        # Generate the iframe HTML
        iframe_html = f"""
        <div class="map-container" style="width: 100%; height: 400px; border-radius: 8px; overflow: hidden;">
            <iframe
                width="100%"
                height="400"
                frameborder="0"
                style="border:0"
                referrerpolicy="no-referrer-when-downgrade"
                src="{embed_url}"
                allowfullscreen>
            </iframe>
        </div>
        """.strip()
        
        return iframe_html
    
    def _generate_empty_map_embed(self) -> str:
        """
        Generate HTML for an empty map when no results are found.
        
        Returns:
            HTML string for empty map message
        """
        return """
        <div class="map-container" style="width: 100%; height: 400px; border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center; background-color: #f5f5f5; border: 1px solid #ddd;">
            <div style="text-align: center; color: #666;">
                <p style="margin: 0; font-size: 16px;">No locations found</p>
                <p style="margin: 5px 0 0 0; font-size: 14px;">Try a different search query or location</p>
            </div>
        </div>
        """.strip()
    
    def _calculate_zoom_level(self, places: List[Place], center: Coordinates) -> int:
        """
        Calculate appropriate zoom level based on the spread of places.
        
        Args:
            places: List of places
            center: Center coordinates
            
        Returns:
            Zoom level (1-20)
        """
        if not places:
            return 10  # Default zoom level
        
        if len(places) == 1:
            return 15  # Close zoom for single place
        
        # Calculate the bounding box of all places
        min_lat = min(place.coordinates.latitude for place in places)
        max_lat = max(place.coordinates.latitude for place in places)
        min_lng = min(place.coordinates.longitude for place in places)
        max_lng = max(place.coordinates.longitude for place in places)
        
        # Calculate the span
        lat_span = max_lat - min_lat
        lng_span = max_lng - min_lng
        max_span = max(lat_span, lng_span)
        
        # Determine zoom level based on span
        if max_span > 10:
            return 5   # Very wide area
        elif max_span > 5:
            return 7   # Wide area
        elif max_span > 1:
            return 10  # Medium area
        elif max_span > 0.1:
            return 12  # Small area
        elif max_span > 0.01:
            return 14  # Very small area
        else:
            return 15  # Tight cluster
    
    async def _run_async_in_cache(self, query: str, location: str, max_results: int) -> Dict[str, Any]:
        """
        Helper to run async operations with cache.
        
        Handles cache lookup and storage for search operations.
        
        Args:
            query: Search query
            location: Location context
            max_results: Maximum results to return
            
        Returns:
            Search results from cache or fresh API call
        """
        # Generate cache key
        try:
            cache_key = self.cache_service._generate_cache_key(
                query, location, max_results=max_results
            )
        except Exception as e:
            logger.warning(f"Failed to generate cache key: {e}")
            # If cache key generation fails, proceed without caching
            return await self._perform_search(query, location, max_results)
        
        # Try to get from cache first
        try:
            cached_result = self.cache_service.get(cache_key)
            if cached_result is not None:
                log_cache_operation("get", cache_key, hit=True)
                logger.debug(f"Cache hit for query: {query}, location: {location}")
                return cached_result
            else:
                log_cache_operation("get", cache_key, hit=False)
                logger.debug(f"Cache miss for query: {query}, location: {location}")
        except Exception as e:
            logger.warning(f"Cache get operation failed: {e}")
            log_error(e, context={"operation": "cache_get", "cache_key": cache_key})
            # Continue without cache if cache operation fails
        
        # Cache miss or cache error - perform the search
        try:
            result = await self._perform_search(query, location, max_results)
        except Exception as e:
            # Don't cache errors, just re-raise
            raise
        
        # Store in cache
        try:
            self.cache_service.set(cache_key, result, self.cache_ttl)
            log_cache_operation("set", cache_key, ttl=self.cache_ttl)
            logger.debug(f"Cached search result for query: {query}, location: {location}")
        except Exception as e:
            logger.warning(f"Cache set operation failed: {e}")
            log_error(e, context={"operation": "cache_set", "cache_key": cache_key})
            # Continue even if caching fails - we have the result
        
        return result
    
    async def close(self):
        """Close the Google Maps client connection."""
        if self.google_maps_client:
            await self.google_maps_client.close()


# Convenience function for creating service instances
def create_location_service(
    google_maps_client: Optional[GoogleMapsClient] = None,
    cache_service: Optional[CacheService] = None,
    cache_ttl: int = 300
) -> LocationService:
    """
    Create a new LocationService instance.
    
    Args:
        google_maps_client: Optional Google Maps client override
        cache_service: Optional cache service override
        cache_ttl: Cache time-to-live in seconds
        
    Returns:
        Configured LocationService instance
    """
    return LocationService(
        google_maps_client=google_maps_client,
        cache_service=cache_service,
        cache_ttl=cache_ttl
    )