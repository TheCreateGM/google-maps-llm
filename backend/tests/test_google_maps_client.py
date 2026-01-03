"""
Unit tests for Google Maps API client service.

Tests the GoogleMapsClient class with mocked API responses to verify
proper error handling, response parsing, and API integration.
"""

import pytest
import httpx
import os
from unittest.mock import AsyncMock, patch, MagicMock
from typing import Dict, Any

# Set test environment before importing app modules
os.environ["GOOGLE_MAPS_API_KEY"] = "test_api_key_for_testing"

from app.services.google_maps_client import (
    GoogleMapsClient,
    GoogleMapsAPIError,
    GoogleMapsAuthError,
    GoogleMapsRateLimitError,
    GoogleMapsServiceError,
    create_google_maps_client
)
from app.models.google_maps import (
    GooglePlacesSearchResponse,
    GoogleGeocodingResponse,
    GooglePlace,
    GeocodingResult
)


class TestGoogleMapsClient:
    """Test cases for GoogleMapsClient class."""
    
    @pytest.fixture
    def mock_api_key(self):
        """Mock API key for testing."""
        return "test_api_key_123"
    
    @pytest.fixture
    def client(self, mock_api_key):
        """Create a GoogleMapsClient instance for testing."""
        return GoogleMapsClient(api_key=mock_api_key)
    
    @pytest.fixture
    def mock_places_response(self) -> Dict[str, Any]:
        """Mock successful Places API response."""
        return {
            "results": [
                {
                    "place_id": "ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
                    "name": "Café de Flore",
                    "formatted_address": "172 Boulevard Saint-Germain, 75006 Paris, France",
                    "geometry": {
                        "location": {
                            "lat": 48.8566,
                            "lng": 2.3522
                        },
                        "location_type": "ROOFTOP"
                    },
                    "rating": 4.2,
                    "price_level": 2,
                    "types": ["cafe", "restaurant", "food", "point_of_interest"],
                    "user_ratings_total": 1250
                }
            ],
            "status": "OK"
        }
    
    @pytest.fixture
    def mock_geocoding_response(self) -> Dict[str, Any]:
        """Mock successful Geocoding API response."""
        return {
            "results": [
                {
                    "formatted_address": "Eiffel Tower, Champ de Mars, 5 Avenue Anatole France, 75007 Paris, France",
                    "geometry": {
                        "location": {
                            "lat": 48.8583701,
                            "lng": 2.2944813
                        },
                        "location_type": "GEOMETRIC_CENTER"
                    },
                    "place_id": "ChIJLU7jZClu5kcR4PcOOO6p3I0",
                    "types": ["establishment", "point_of_interest", "tourist_attraction"]
                }
            ],
            "status": "OK"
        }
    
    @pytest.fixture
    def mock_place_details_response(self) -> Dict[str, Any]:
        """Mock successful Place Details API response."""
        return {
            "result": {
                "place_id": "ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
                "name": "Café de Flore",
                "formatted_address": "172 Boulevard Saint-Germain, 75006 Paris, France",
                "geometry": {
                    "location": {
                        "lat": 48.8566,
                        "lng": 2.3522
                    },
                    "location_type": "ROOFTOP"
                },
                "rating": 4.2,
                "price_level": 2,
                "types": ["cafe", "restaurant", "food", "point_of_interest"],
                "user_ratings_total": 1250,
                "business_status": "OPERATIONAL"
            },
            "status": "OK"
        }
    
    def test_client_initialization(self, mock_api_key):
        """Test GoogleMapsClient initialization."""
        client = GoogleMapsClient(api_key=mock_api_key)
        
        assert client.api_key == mock_api_key
        assert client.base_url == "https://maps.googleapis.com/maps/api"
        assert client.timeout == 30.0
        assert client.client is not None
    
    def test_client_initialization_with_settings(self):
        """Test GoogleMapsClient initialization using settings."""
        with patch('app.services.google_maps_client.settings') as mock_settings:
            mock_settings.google_maps_api_key = "settings_api_key"
            client = GoogleMapsClient()
            
            assert client.api_key == "settings_api_key"
    
    def test_build_url(self, client):
        """Test URL building with parameters."""
        params = {"query": "coffee shops", "location": "Paris"}
        url = client._build_url("place/textsearch/json", params)
        
        expected_base = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        assert url.startswith(expected_base)
        assert "query=coffee+shops" in url
        assert "location=Paris" in url
        assert f"key={client.api_key}" in url
    
    @pytest.mark.asyncio
    async def test_places_search_success(self, client, mock_places_response):
        """Test successful places search."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_places_response
        
        with patch.object(client.client, 'get', return_value=mock_response):
            result = await client.places_search("coffee shops", "Paris")
            
            assert isinstance(result, GooglePlacesSearchResponse)
            assert len(result.results) == 1
            assert result.results[0].name == "Café de Flore"
            assert result.status == "OK"
    
    @pytest.mark.asyncio
    async def test_places_search_with_max_results(self, client, mock_places_response):
        """Test places search with max results limit."""
        # Add more results to test limiting
        mock_places_response["results"] = mock_places_response["results"] * 10
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_places_response
        
        with patch.object(client.client, 'get', return_value=mock_response):
            result = await client.places_search("coffee shops", "Paris", max_results=3)
            
            assert len(result.results) == 3
    
    @pytest.mark.asyncio
    async def test_geocode_success(self, client, mock_geocoding_response):
        """Test successful geocoding."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_geocoding_response
        
        with patch.object(client.client, 'get', return_value=mock_response):
            result = await client.geocode("Eiffel Tower, Paris")
            
            assert isinstance(result, GoogleGeocodingResponse)
            assert len(result.results) == 1
            assert "Eiffel Tower" in result.results[0].formatted_address
            assert result.status == "OK"
    
    @pytest.mark.asyncio
    async def test_get_place_details_success(self, client, mock_place_details_response):
        """Test successful place details retrieval."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_place_details_response
        
        with patch.object(client.client, 'get', return_value=mock_response):
            result = await client.get_place_details("ChIJd7ZhZhZu5kcRVvLXlG2_XyM")
            
            assert isinstance(result, GooglePlace)
            assert result.name == "Café de Flore"
            assert result.place_id == "ChIJd7ZhZhZu5kcRVvLXlG2_XyM"
    
    @pytest.mark.asyncio
    async def test_get_place_details_not_found(self, client):
        """Test place details when place is not found."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "NOT_FOUND"}
        
        with patch.object(client.client, 'get', return_value=mock_response):
            result = await client.get_place_details("invalid_place_id")
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_handle_response_auth_error(self, client):
        """Test handling of authentication errors."""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.text = "API key invalid"
        
        with pytest.raises(GoogleMapsAuthError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "API key invalid or quota exceeded" in str(exc_info.value)
        assert exc_info.value.status_code == 401
        assert exc_info.value.error_code == "GOOGLE_MAPS_AUTH_ERROR"
    
    @pytest.mark.asyncio
    async def test_handle_response_rate_limit_error(self, client):
        """Test handling of rate limit errors."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        
        with pytest.raises(GoogleMapsRateLimitError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "rate limit exceeded" in str(exc_info.value)
        assert exc_info.value.status_code == 429
        assert exc_info.value.error_code == "GOOGLE_MAPS_RATE_LIMIT"
    
    @pytest.mark.asyncio
    async def test_handle_response_service_error(self, client):
        """Test handling of service errors."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal server error"
        
        with pytest.raises(GoogleMapsServiceError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "service error" in str(exc_info.value)
        assert exc_info.value.status_code == 502
        assert exc_info.value.error_code == "GOOGLE_MAPS_SERVICE_ERROR"
    
    @pytest.mark.asyncio
    async def test_handle_response_request_denied(self, client):
        """Test handling of REQUEST_DENIED status."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "REQUEST_DENIED",
            "error_message": "API key not authorized"
        }
        
        with pytest.raises(GoogleMapsAuthError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "API key not authorized" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_handle_response_over_query_limit(self, client):
        """Test handling of OVER_QUERY_LIMIT status."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "OVER_QUERY_LIMIT",
            "error_message": "Quota exceeded"
        }
        
        with pytest.raises(GoogleMapsRateLimitError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "Quota exceeded" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_handle_response_unknown_error(self, client):
        """Test handling of UNKNOWN_ERROR status."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "UNKNOWN_ERROR",
            "error_message": "Something went wrong"
        }
        
        with pytest.raises(GoogleMapsServiceError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "Something went wrong" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_handle_response_invalid_json(self, client):
        """Test handling of invalid JSON response."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        
        with pytest.raises(GoogleMapsServiceError) as exc_info:
            await client._handle_response(mock_response)
        
        assert "Invalid response format" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_places_search_timeout_error(self, client):
        """Test handling of timeout errors in places search."""
        with patch.object(client.client, 'get', side_effect=httpx.TimeoutException("Timeout")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.places_search("coffee shops", "Paris")
            
            assert "timed out" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_places_search_request_error(self, client):
        """Test handling of request errors in places search."""
        with patch.object(client.client, 'get', side_effect=httpx.RequestError("Connection failed")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.places_search("coffee shops", "Paris")
            
            assert "Failed to connect" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_geocode_timeout_error(self, client):
        """Test handling of timeout errors in geocoding."""
        with patch.object(client.client, 'get', side_effect=httpx.TimeoutException("Timeout")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.geocode("Eiffel Tower")
            
            assert "timed out" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_geocode_request_error(self, client):
        """Test handling of request errors in geocoding."""
        with patch.object(client.client, 'get', side_effect=httpx.RequestError("Connection failed")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.geocode("Eiffel Tower")
            
            assert "Failed to connect" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_place_details_timeout_error(self, client):
        """Test handling of timeout errors in place details."""
        with patch.object(client.client, 'get', side_effect=httpx.TimeoutException("Timeout")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.get_place_details("place_id")
            
            assert "timed out" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_place_details_request_error(self, client):
        """Test handling of request errors in place details."""
        with patch.object(client.client, 'get', side_effect=httpx.RequestError("Connection failed")):
            with pytest.raises(GoogleMapsServiceError) as exc_info:
                await client.get_place_details("place_id")
            
            assert "Failed to connect" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_context_manager(self, mock_api_key):
        """Test async context manager functionality."""
        async with GoogleMapsClient(api_key=mock_api_key) as client:
            assert client.api_key == mock_api_key
            assert client.client is not None
        
        # Client should be closed after context exit
        # Note: We can't easily test this without accessing private attributes
    
    @pytest.mark.asyncio
    async def test_close_method(self, client):
        """Test explicit close method."""
        # Mock the aclose method
        client.client.aclose = AsyncMock()
        
        await client.close()
        
        client.client.aclose.assert_called_once()


class TestGoogleMapsClientExceptions:
    """Test cases for Google Maps client exception classes."""
    
    def test_google_maps_api_error(self):
        """Test base GoogleMapsAPIError exception."""
        error = GoogleMapsAPIError("Test message", 500, "TEST_ERROR")
        
        assert str(error) == "Test message"
        assert error.message == "Test message"
        assert error.status_code == 500
        assert error.error_code == "TEST_ERROR"
    
    def test_google_maps_auth_error(self):
        """Test GoogleMapsAuthError exception."""
        error = GoogleMapsAuthError()
        
        assert "Invalid or missing" in str(error)
        assert error.status_code == 401
        assert error.error_code == "GOOGLE_MAPS_AUTH_ERROR"
        
        # Test with custom message
        custom_error = GoogleMapsAuthError("Custom auth error")
        assert str(custom_error) == "Custom auth error"
    
    def test_google_maps_rate_limit_error(self):
        """Test GoogleMapsRateLimitError exception."""
        error = GoogleMapsRateLimitError()
        
        assert "rate limit exceeded" in str(error)
        assert error.status_code == 429
        assert error.error_code == "GOOGLE_MAPS_RATE_LIMIT"
        
        # Test with custom message
        custom_error = GoogleMapsRateLimitError("Custom rate limit error")
        assert str(custom_error) == "Custom rate limit error"
    
    def test_google_maps_service_error(self):
        """Test GoogleMapsServiceError exception."""
        error = GoogleMapsServiceError()
        
        assert "service unavailable" in str(error)
        assert error.status_code == 502
        assert error.error_code == "GOOGLE_MAPS_SERVICE_ERROR"
        
        # Test with custom message
        custom_error = GoogleMapsServiceError("Custom service error")
        assert str(custom_error) == "Custom service error"


class TestCreateGoogleMapsClient:
    """Test cases for the create_google_maps_client convenience function."""
    
    @pytest.mark.asyncio
    async def test_create_client_with_api_key(self):
        """Test creating client with explicit API key."""
        client = await create_google_maps_client(api_key="test_key")
        
        assert isinstance(client, GoogleMapsClient)
        assert client.api_key == "test_key"
    
    @pytest.mark.asyncio
    async def test_create_client_without_api_key(self):
        """Test creating client without explicit API key (uses settings)."""
        with patch('app.services.google_maps_client.settings') as mock_settings:
            mock_settings.google_maps_api_key = "settings_key"
            client = await create_google_maps_client()
            
            assert isinstance(client, GoogleMapsClient)
            assert client.api_key == "settings_key"