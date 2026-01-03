"""
Google Maps API client service.

This module provides an async client for interacting with Google Maps APIs,
including Places API and Geocoding API, with proper error handling and
configuration management.
"""

import httpx
import logging
import time
from typing import Optional, Dict, Any
from urllib.parse import urlencode

from ..models.google_maps import (
    GooglePlacesSearchResponse,
    GoogleGeocodingResponse,
    GooglePlace,
    GeocodingResult
)
from ..config.settings import settings
from ..config.logging import (
    log_google_maps_request,
    log_google_maps_response,
    log_error
)
from ..exceptions import (
    GoogleMapsAPIError,
    GoogleMapsAuthError,
    GoogleMapsRateLimitError,
    GoogleMapsServiceError,
    GoogleMapsQuotaExceededError,
    GoogleMapsInvalidRequestError,
    GoogleMapsTimeoutError,
    GoogleMapsConnectionError
)


logger = logging.getLogger(__name__)


class GoogleMapsAPIError(Exception):
    """Base exception for Google Maps API errors."""
    
    def __init__(self, message: str, status_code: int, error_code: str, details: dict = None):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class GoogleMapsAuthError(GoogleMapsAPIError):
    """Exception for Google Maps API authentication errors."""
    
    def __init__(self, message: str = "Invalid or missing Google Maps API key", details: dict = None):
        super().__init__(message, 401, "GOOGLE_MAPS_AUTH_ERROR", details)


class GoogleMapsRateLimitError(GoogleMapsAPIError):
    """Exception for Google Maps API rate limit errors."""
    
    def __init__(self, message: str = "Google Maps API rate limit exceeded", details: dict = None):
        super().__init__(message, 429, "GOOGLE_MAPS_RATE_LIMIT", details)


class GoogleMapsServiceError(GoogleMapsAPIError):
    """Exception for Google Maps API service unavailability."""
    
    def __init__(self, message: str = "Google Maps API service unavailable", details: dict = None):
        super().__init__(message, 502, "GOOGLE_MAPS_SERVICE_ERROR", details)


class GoogleMapsQuotaExceededError(GoogleMapsAPIError):
    """Exception for Google Maps API quota exceeded errors."""
    
    def __init__(self, message: str = "Google Maps API quota exceeded", details: dict = None):
        super().__init__(message, 429, "GOOGLE_MAPS_QUOTA_EXCEEDED", details)


class GoogleMapsInvalidRequestError(GoogleMapsAPIError):
    """Exception for Google Maps API invalid request errors."""
    
    def __init__(self, message: str = "Invalid request to Google Maps API", details: dict = None):
        super().__init__(message, 400, "GOOGLE_MAPS_INVALID_REQUEST", details)


class GoogleMapsTimeoutError(GoogleMapsAPIError):
    """Exception for Google Maps API timeout errors."""
    
    def __init__(self, message: str = "Google Maps API request timed out", details: dict = None):
        super().__init__(message, 504, "GOOGLE_MAPS_TIMEOUT", details)


class GoogleMapsConnectionError(GoogleMapsAPIError):
    """Exception for Google Maps API connection errors."""
    
    def __init__(self, message: str = "Failed to connect to Google Maps API", details: dict = None):
        super().__init__(message, 502, "GOOGLE_MAPS_CONNECTION_ERROR", details)


class GoogleMapsClient:
    """
    Async client for Google Maps APIs.
    
    Provides methods for interacting with Google Places API and Geocoding API
    with proper error handling and response validation.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Google Maps client.
        
        Args:
            api_key: Google Maps API key. If not provided, uses settings.
        """
        self.api_key = api_key or settings.google_maps_api_key
        self.base_url = "https://maps.googleapis.com/maps/api"
        self.timeout = 30.0
        
        # HTTP client configuration
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            headers={
                "User-Agent": "LLM-Maps-Integration/1.0"
            }
        )
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    def _build_url(self, endpoint: str, params: Dict[str, Any]) -> str:
        """
        Build a complete URL for the Google Maps API endpoint.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            Complete URL with encoded parameters
        """
        # Add API key to parameters
        params["key"] = self.api_key
        
        # Build the complete URL
        url = f"{self.base_url}/{endpoint}"
        if params:
            url += f"?{urlencode(params)}"
        
        return url
    
    async def _handle_response(self, response: httpx.Response, endpoint: str, request_start_time: float) -> Dict[str, Any]:
        """
        Handle HTTP response and raise appropriate exceptions for errors.
        
        Args:
            response: HTTP response from Google Maps API
            endpoint: API endpoint for logging
            request_start_time: Request start time for calculating duration
            
        Returns:
            Parsed JSON response data
            
        Raises:
            GoogleMapsAuthError: For authentication errors
            GoogleMapsRateLimitError: For rate limit errors
            GoogleMapsServiceError: For service unavailability
        """
        response_time_ms = (time.time() - request_start_time) * 1000
        
        # Handle HTTP status codes
        if response.status_code == 403:
            error_details = {
                "http_status": response.status_code,
                "response_text": response.text[:500],  # Limit response text length
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message="Authentication error"
            )
            raise GoogleMapsAuthError("Google Maps API key invalid or quota exceeded", error_details)
        
        elif response.status_code == 429:
            error_details = {
                "http_status": response.status_code,
                "response_text": response.text[:500],
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message="Rate limit exceeded"
            )
            raise GoogleMapsRateLimitError("Google Maps API rate limit exceeded", error_details)
        
        elif response.status_code >= 500:
            error_details = {
                "http_status": response.status_code,
                "response_text": response.text[:500],
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message=f"Service error: {response.status_code}"
            )
            raise GoogleMapsServiceError(f"Google Maps API service error: {response.status_code}", error_details)
        
        elif response.status_code == 400:
            error_details = {
                "http_status": response.status_code,
                "response_text": response.text[:500],
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message="Invalid request"
            )
            raise GoogleMapsInvalidRequestError(f"Invalid request to Google Maps API: {response.text[:200]}", error_details)
        
        elif response.status_code != 200:
            error_details = {
                "http_status": response.status_code,
                "response_text": response.text[:500],
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message=f"Unexpected response: {response.status_code}"
            )
            raise GoogleMapsServiceError(f"Unexpected API response: {response.status_code}", error_details)
        
        try:
            data = response.json()
        except Exception as e:
            error_details = {
                "http_status": response.status_code,
                "parse_error": str(e),
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                error_message="Invalid JSON response"
            )
            raise GoogleMapsServiceError("Invalid response format from Google Maps API", error_details)
        
        # Handle API-level error statuses
        status = data.get("status", "UNKNOWN_ERROR")
        error_message = data.get("error_message")
        
        if status == "REQUEST_DENIED":
            error_details = {
                "api_status": status,
                "api_error_message": error_message,
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                api_status=status,
                error_message=error_message or "Request denied"
            )
            raise GoogleMapsAuthError(error_message or "Request denied by Google Maps API", error_details)
        
        elif status in ["OVER_QUERY_LIMIT", "OVER_DAILY_LIMIT"]:
            error_details = {
                "api_status": status,
                "api_error_message": error_message,
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                api_status=status,
                error_message=error_message or "Quota exceeded"
            )
            raise GoogleMapsQuotaExceededError(error_message or "Google Maps API quota exceeded", error_details)
        
        elif status == "INVALID_REQUEST":
            error_details = {
                "api_status": status,
                "api_error_message": error_message,
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                api_status=status,
                error_message=error_message or "Invalid request"
            )
            raise GoogleMapsInvalidRequestError(error_message or "Invalid request to Google Maps API", error_details)
        
        elif status == "UNKNOWN_ERROR":
            error_details = {
                "api_status": status,
                "api_error_message": error_message,
                "endpoint": endpoint
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=response.status_code,
                response_time_ms=response_time_ms,
                api_status=status,
                error_message=error_message or "Unknown error"
            )
            raise GoogleMapsServiceError(error_message or "Unknown error from Google Maps API", error_details)
        
        # Log successful response
        results_count = None
        if "results" in data:
            results_count = len(data["results"])
        
        log_google_maps_response(
            endpoint=endpoint,
            status_code=response.status_code,
            response_time_ms=response_time_ms,
            results_count=results_count,
            api_status=status
        )
        
        return data
    
    async def places_search(
        self, 
        query: str, 
        location: Optional[str] = None,
        radius: int = 5000,
        max_results: int = 5
    ) -> GooglePlacesSearchResponse:
        """
        Search for places using Google Places API.
        
        Args:
            query: Search query (e.g., "coffee shops", "restaurants")
            location: Location context (e.g., "Eiffel Tower", "Tokyo")
            radius: Search radius in meters (default: 5000)
            max_results: Maximum number of results (default: 5)
            
        Returns:
            GooglePlacesSearchResponse with search results
            
        Raises:
            GoogleMapsAPIError: For various API errors
        """
        endpoint = "place/textsearch/json"
        logger.info(f"Searching places: query='{query}', location='{location}'")
        
        # Build search parameters
        params = {
            "query": query,
            "type": "establishment"
        }
        
        # Add location context if provided
        if location:
            params["location"] = location
            params["radius"] = radius
        
        # Log the request
        log_google_maps_request(endpoint, params)
        
        # Build URL and make request
        url = self._build_url(endpoint, params)
        request_start_time = time.time()
        
        try:
            response = await self.client.get(url)
            data = await self._handle_response(response, endpoint, request_start_time)
            
            # Limit results to max_results
            if "results" in data and len(data["results"]) > max_results:
                data["results"] = data["results"][:max_results]
            
            # Parse and validate response
            places_response = GooglePlacesSearchResponse(**data)
            
            logger.info(f"Places search completed: {len(places_response.results)} results")
            return places_response
            
        except httpx.TimeoutException as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "timeout_seconds": self.timeout,
                "query": query,
                "location": location
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=504,
                response_time_ms=response_time_ms,
                error_message="Request timed out"
            )
            log_error(e, context=error_details)
            raise GoogleMapsTimeoutError("Google Places API request timed out", error_details)
        
        except httpx.RequestError as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "connection_error": str(e),
                "query": query,
                "location": location
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=502,
                response_time_ms=response_time_ms,
                error_message=f"Connection failed: {e}"
            )
            log_error(e, context=error_details)
            raise GoogleMapsConnectionError(f"Failed to connect to Google Places API: {e}", error_details)
    
    async def geocode(self, address: str) -> GoogleGeocodingResponse:
        """
        Geocode an address using Google Geocoding API.
        
        Args:
            address: Address to geocode (e.g., "Eiffel Tower, Paris")
            
        Returns:
            GoogleGeocodingResponse with geocoding results
            
        Raises:
            GoogleMapsAPIError: For various API errors
        """
        endpoint = "geocode/json"
        logger.info(f"Geocoding address: '{address}'")
        
        # Build geocoding parameters
        params = {
            "address": address
        }
        
        # Log the request
        log_google_maps_request(endpoint, params)
        
        # Build URL and make request
        url = self._build_url(endpoint, params)
        request_start_time = time.time()
        
        try:
            response = await self.client.get(url)
            data = await self._handle_response(response, endpoint, request_start_time)
            
            # Parse and validate response
            geocoding_response = GoogleGeocodingResponse(**data)
            
            logger.info(f"Geocoding completed: {len(geocoding_response.results)} results")
            return geocoding_response
            
        except httpx.TimeoutException as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "timeout_seconds": self.timeout,
                "address": address
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=504,
                response_time_ms=response_time_ms,
                error_message="Request timed out"
            )
            log_error(e, context=error_details)
            raise GoogleMapsTimeoutError("Google Geocoding API request timed out", error_details)
        
        except httpx.RequestError as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "connection_error": str(e),
                "address": address
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=502,
                response_time_ms=response_time_ms,
                error_message=f"Connection failed: {e}"
            )
            log_error(e, context=error_details)
            raise GoogleMapsConnectionError(f"Failed to connect to Google Geocoding API: {e}", error_details)
    
    async def get_place_details(self, place_id: str) -> Optional[GooglePlace]:
        """
        Get detailed information about a specific place.
        
        Args:
            place_id: Google Place ID
            
        Returns:
            GooglePlace with detailed information, or None if not found
            
        Raises:
            GoogleMapsAPIError: For various API errors
        """
        endpoint = "place/details/json"
        logger.info(f"Getting place details for: {place_id}")
        
        # Build place details parameters
        params = {
            "place_id": place_id,
            "fields": "place_id,name,formatted_address,geometry,rating,price_level,types,user_ratings_total,opening_hours,photos,business_status"
        }
        
        # Log the request
        log_google_maps_request(endpoint, params)
        
        # Build URL and make request
        url = self._build_url(endpoint, params)
        request_start_time = time.time()
        
        try:
            response = await self.client.get(url)
            data = await self._handle_response(response, endpoint, request_start_time)
            
            # Check if place was found
            if data.get("status") == "NOT_FOUND":
                logger.warning(f"Place not found: {place_id}")
                return None
            
            # Extract place data
            place_data = data.get("result")
            if not place_data:
                logger.warning(f"No place data returned for: {place_id}")
                return None
            
            # Parse and validate place
            place = GooglePlace(**place_data)
            
            logger.info(f"Place details retrieved: {place.name}")
            return place
            
        except httpx.TimeoutException as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "timeout_seconds": self.timeout,
                "place_id": place_id
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=504,
                response_time_ms=response_time_ms,
                error_message="Request timed out"
            )
            log_error(e, context=error_details)
            raise GoogleMapsTimeoutError("Google Place Details API request timed out", error_details)
        
        except httpx.RequestError as e:
            response_time_ms = (time.time() - request_start_time) * 1000
            error_details = {
                "endpoint": endpoint,
                "connection_error": str(e),
                "place_id": place_id
            }
            log_google_maps_response(
                endpoint=endpoint,
                status_code=502,
                response_time_ms=response_time_ms,
                error_message=f"Connection failed: {e}"
            )
            log_error(e, context=error_details)
            raise GoogleMapsConnectionError(f"Failed to connect to Google Place Details API: {e}", error_details)


# Convenience function for creating client instances
async def create_google_maps_client(api_key: Optional[str] = None) -> GoogleMapsClient:
    """
    Create a new GoogleMapsClient instance.
    
    Args:
        api_key: Optional API key override
        
    Returns:
        Configured GoogleMapsClient instance
    """
    return GoogleMapsClient(api_key=api_key)