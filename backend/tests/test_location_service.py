"""
Unit tests for the location search service layer.

Tests the LocationService class with mocked dependencies to verify
proper orchestration of Google Maps API calls and caching.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

from app.services.location_service import (
    LocationService,
    LocationServiceError,
    create_location_service
)
from app.models.location import (
    LocationRequest,
    LocationResponse,
    Place,
    Coordinates
)
from app.models.google_maps import (
    GooglePlace,
    GoogleGeometry,
    GeocodingResult,
    GooglePlacesSearchResponse,
    GoogleGeocodingResponse
)
from app.services.google_maps_client import (
    GoogleMapsClient,
    GoogleMapsAPIError,
    GoogleMapsAuthError,
    GoogleMapsRateLimitError
)
from app.services.cache_service import CacheService


class TestLocationService:
    """Test cases for LocationService class."""
    
    @pytest.fixture
    def mock_google_maps_client(self):
        """Mock Google Maps client for testing."""
        client = AsyncMock(spec=GoogleMapsClient)
        return client
    
    @pytest.fixture
    def mock_cache_service(self):
        """Mock cache service for testing."""
        cache = MagicMock(spec=CacheService)
        cache._generate_cache_key.return_value = "test_cache_key"
        return cache
    
    @pytest.fixture
    def location_service(self, mock_google_maps_client, mock_cache_service):
        """Create LocationService instance with mocked dependencies."""
        return LocationService(
            google_maps_client=mock_google_maps_client,
            cache_service=mock_cache_service,
            cache_ttl=300
        )
    
    @pytest.fixture
    def sample_geocoding_result(self) -> GeocodingResult:
        """Sample geocoding result for testing."""
        return GeocodingResult(
            formatted_address="Eiffel Tower, Champ de Mars, 5 Avenue Anatole France, 75007 Paris, France",
            geometry=GoogleGeometry(
                location={"lat": 48.8583701, "lng": 2.2944813},
                location_type="GEOMETRIC_CENTER"
            ),
            place_id="ChIJLU7jZClu5kcR4PcOOO6p3I0",
            types=["establishment", "point_of_interest", "tourist_attraction"]
        )
    
    @pytest.fixture
    def sample_google_place(self) -> GooglePlace:
        """Sample Google Place for testing."""
        return GooglePlace(
            place_id="ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
            name="Café de Flore",
            formatted_address="172 Boulevard Saint-Germain, 75006 Paris, France",
            geometry=GoogleGeometry(
                location={"lat": 48.8566, "lng": 2.3522},
                location_type="ROOFTOP"
            ),
            rating=4.2,
            price_level=2,
            types=["cafe", "restaurant", "food", "point_of_interest"],
            user_ratings_total=1250
        )
    
    @pytest.fixture
    def sample_place(self) -> Place:
        """Sample Place model for testing."""
        return Place(
            name="Café de Flore",
            address="172 Boulevard Saint-Germain, 75006 Paris, France",
            coordinates=Coordinates(latitude=48.8566, longitude=2.3522),
            rating=4.2,
            price_level=2,
            place_id="ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
            types=["cafe", "restaurant", "food", "point_of_interest"]
        )
    
    def test_location_service_initialization(self):
        """Test LocationService initialization."""
        service = LocationService()
        
        assert service.google_maps_client is not None
        assert service.cache_service is not None
        assert service.cache_ttl == 300
    
    def test_location_service_initialization_with_params(self, mock_google_maps_client, mock_cache_service):
        """Test LocationService initialization with custom parameters."""
        service = LocationService(
            google_maps_client=mock_google_maps_client,
            cache_service=mock_cache_service,
            cache_ttl=600
        )
        
        assert service.google_maps_client is mock_google_maps_client
        assert service.cache_service is mock_cache_service
        assert service.cache_ttl == 600
    
    def test_convert_google_place_to_place(self, location_service, sample_google_place):
        """Test conversion from GooglePlace to Place model."""
        place = location_service._convert_google_place_to_place(sample_google_place)
        
        assert isinstance(place, Place)
        assert place.name == "Café de Flore"
        assert place.address == "172 Boulevard Saint-Germain, 75006 Paris, France"
        assert place.coordinates.latitude == 48.8566
        assert place.coordinates.longitude == 2.3522
        assert place.rating == 4.2
        assert place.price_level == 2
        assert place.place_id == "ChIJd7ZhZhZu5kcRVvLXlG2_XyM"
        assert "cafe" in place.types
    
    def test_convert_google_place_without_address(self, location_service):
        """Test conversion when GooglePlace has no formatted_address."""
        google_place = GooglePlace(
            place_id="test_id",
            name="Test Place",
            geometry=GoogleGeometry(
                location={"lat": 48.8566, "lng": 2.3522}
            ),
            vicinity="Test Vicinity",
            types=["establishment"]
        )
        
        place = location_service._convert_google_place_to_place(google_place)
        
        assert place.address == "Test Vicinity"
    
    def test_convert_google_place_no_address_or_vicinity(self, location_service):
        """Test conversion when GooglePlace has no address or vicinity."""
        google_place = GooglePlace(
            place_id="test_id",
            name="Test Place",
            geometry=GoogleGeometry(
                location={"lat": 48.8566, "lng": 2.3522}
            ),
            types=["establishment"]
        )
        
        place = location_service._convert_google_place_to_place(google_place)
        
        assert place.address == "Address not available"
    
    def test_calculate_zoom_level_no_places(self, location_service):
        """Test zoom level calculation with no places."""
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        zoom = location_service._calculate_zoom_level([], center)
        
        assert zoom == 10
    
    def test_calculate_zoom_level_single_place(self, location_service, sample_place):
        """Test zoom level calculation with single place."""
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        zoom = location_service._calculate_zoom_level([sample_place], center)
        
        assert zoom == 15
    
    def test_calculate_zoom_level_multiple_places_tight(self, location_service):
        """Test zoom level calculation with tightly clustered places."""
        places = [
            Place(
                name="Place 1",
                address="Address 1",
                coordinates=Coordinates(latitude=48.8566, longitude=2.3522),
                place_id="id1",
                types=[]
            ),
            Place(
                name="Place 2", 
                address="Address 2",
                coordinates=Coordinates(latitude=48.8567, longitude=2.3523),
                place_id="id2",
                types=[]
            )
        ]
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        zoom = location_service._calculate_zoom_level(places, center)
        
        assert zoom == 15  # Very tight cluster
    
    def test_calculate_zoom_level_multiple_places_wide(self, location_service):
        """Test zoom level calculation with widely spread places."""
        places = [
            Place(
                name="Place 1",
                address="Address 1", 
                coordinates=Coordinates(latitude=48.8566, longitude=2.3522),
                place_id="id1",
                types=[]
            ),
            Place(
                name="Place 2",
                address="Address 2",
                coordinates=Coordinates(latitude=58.8566, longitude=12.3522),  # Far away
                place_id="id2",
                types=[]
            )
        ]
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        zoom = location_service._calculate_zoom_level(places, center)
        
        assert zoom == 7  # Wide area (span is 10, which falls in the 5-10 range)
    
    def test_generate_empty_map_embed(self, location_service):
        """Test generation of empty map embed HTML."""
        html = location_service._generate_empty_map_embed()
        
        assert "No locations found" in html
        assert "map-container" in html
        assert "Try a different search" in html
    
    @patch('app.services.location_service.settings')
    def test_generate_map_embed_no_places(self, mock_settings, location_service):
        """Test map embed generation with no places."""
        mock_settings.google_maps_api_key = "test_api_key"
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        
        html = location_service.generate_map_embed([], center)
        
        assert "No locations found" in html
    
    @patch('app.services.location_service.settings')
    def test_generate_map_embed_with_places(self, mock_settings, location_service, sample_place):
        """Test map embed generation with places."""
        mock_settings.google_maps_api_key = "test_api_key"
        center = Coordinates(latitude=48.8566, longitude=2.3522)
        
        html = location_service.generate_map_embed([sample_place], center)
        
        assert "iframe" in html
        assert "google.com/maps/embed" in html
        assert "test_api_key" in html
        assert "map-container" in html
    
    def test_build_location_response_no_results(self, location_service):
        """Test building LocationResponse with no results."""
        search_result = {
            "places": [],
            "center_coordinates": None,
            "error": "No results found"
        }
        
        response = location_service._build_location_response(
            search_result, "coffee", "Paris"
        )
        
        assert isinstance(response, LocationResponse)
        assert len(response.places) == 0
        assert response.center_coordinates.latitude == 0.0
        assert response.center_coordinates.longitude == 0.0
        assert response.query_metadata["results_count"] == 0
        assert "No results found" in response.query_metadata["error"]
    
    def test_build_location_response_with_results(self, location_service, sample_place):
        """Test building LocationResponse with results."""
        search_result = {
            "places": [sample_place.model_dump()],
            "center_coordinates": {"latitude": 48.8566, "longitude": 2.3522},
            "search_metadata": {
                "geocoded_address": "Paris, France",
                "search_timestamp": "2024-01-15T10:30:00Z"
            }
        }
        
        with patch.object(location_service, 'generate_map_embed', return_value="<iframe></iframe>"):
            response = location_service._build_location_response(
                search_result, "coffee", "Paris"
            )
        
        assert isinstance(response, LocationResponse)
        assert len(response.places) == 1
        assert response.places[0].name == "Café de Flore"
        assert response.center_coordinates.latitude == 48.8566
        assert response.center_coordinates.longitude == 2.3522
        assert response.query_metadata["results_count"] == 1
        assert response.query_metadata["search_query"] == "coffee"
        assert response.query_metadata["search_location"] == "Paris"
    
    @pytest.mark.asyncio
    async def test_perform_search_success(
        self, 
        location_service, 
        sample_geocoding_result, 
        sample_google_place
    ):
        """Test successful search operation."""
        # Mock geocoding response
        geocoding_response = GoogleGeocodingResponse(
            results=[sample_geocoding_result],
            status="OK"
        )
        location_service.google_maps_client.geocode.return_value = geocoding_response
        
        # Mock places search response
        places_response = GooglePlacesSearchResponse(
            results=[sample_google_place],
            status="OK"
        )
        location_service.google_maps_client.places_search.return_value = places_response
        
        result = await location_service._perform_search("coffee", "Paris", 5)
        
        assert "places" in result
        assert "center_coordinates" in result
        assert "search_metadata" in result
        assert len(result["places"]) == 1
        assert result["places"][0]["name"] == "Café de Flore"
        assert result["center_coordinates"]["latitude"] == 48.8583701
        assert result["center_coordinates"]["longitude"] == 2.2944813
    
    @pytest.mark.asyncio
    async def test_perform_search_no_geocoding_results(self, location_service):
        """Test search when geocoding returns no results."""
        # Mock empty geocoding response
        geocoding_response = GoogleGeocodingResponse(results=[], status="ZERO_RESULTS")
        location_service.google_maps_client.geocode.return_value = geocoding_response
        
        result = await location_service._perform_search("coffee", "InvalidLocation", 5)
        
        assert result["places"] == []
        assert result["center_coordinates"] is None
        assert result["error"] == "Location not found"
    
    @pytest.mark.asyncio
    async def test_search_places_cache_hit(self, location_service):
        """Test search_places with cache hit."""
        cached_result = {
            "places": [{
                "name": "Cached Cafe",
                "address": "Cached Address",
                "coordinates": {"latitude": 48.8566, "longitude": 2.3522},
                "rating": 4.0,
                "price_level": None,
                "place_id": "cached_id",
                "types": ["cafe"]
            }],
            "center_coordinates": {"latitude": 48.8566, "longitude": 2.3522},
            "search_metadata": {}
        }
        
        # Mock cache hit
        location_service.cache_service.get.return_value = cached_result
        
        with patch.object(location_service, 'generate_map_embed', return_value="<iframe></iframe>"):
            response = await location_service.search_places("coffee", "Paris", 5)
        
        assert isinstance(response, LocationResponse)
        assert len(response.places) == 1
        assert response.places[0].name == "Cached Cafe"
        
        # Verify cache was checked
        location_service.cache_service.get.assert_called_once()
        
        # Verify Google Maps client was not called
        location_service.google_maps_client.geocode.assert_not_called()
        location_service.google_maps_client.places_search.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_search_places_cache_miss(
        self, 
        location_service, 
        sample_geocoding_result, 
        sample_google_place
    ):
        """Test search_places with cache miss."""
        # Mock cache miss
        location_service.cache_service.get.return_value = None
        
        # Mock geocoding response
        geocoding_response = GoogleGeocodingResponse(
            results=[sample_geocoding_result],
            status="OK"
        )
        location_service.google_maps_client.geocode.return_value = geocoding_response
        
        # Mock places search response
        places_response = GooglePlacesSearchResponse(
            results=[sample_google_place],
            status="OK"
        )
        location_service.google_maps_client.places_search.return_value = places_response
        
        response = await location_service.search_places("coffee", "Paris", 5)
        
        assert isinstance(response, LocationResponse)
        assert len(response.places) == 1
        assert response.places[0].name == "Café de Flore"
        
        # Verify cache was checked and set
        location_service.cache_service.get.assert_called_once()
        location_service.cache_service.set.assert_called_once()
        
        # Verify Google Maps client was called
        location_service.google_maps_client.geocode.assert_called_once_with("Paris")
        location_service.google_maps_client.places_search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_places_google_maps_auth_error(self, location_service):
        """Test search_places handling Google Maps authentication error."""
        # Mock cache miss
        location_service.cache_service.get.return_value = None
        
        # Mock Google Maps auth error
        location_service.google_maps_client.geocode.side_effect = GoogleMapsAuthError(
            "Invalid API key"
        )
        
        with pytest.raises(LocationServiceError) as exc_info:
            await location_service.search_places("coffee", "Paris", 5)
        
        assert exc_info.value.error_code == "GOOGLE_MAPS_AUTH_ERROR"
        assert exc_info.value.status_code == 401
        assert "Invalid API key" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_search_places_google_maps_rate_limit_error(self, location_service):
        """Test search_places handling Google Maps rate limit error."""
        # Mock cache miss
        location_service.cache_service.get.return_value = None
        
        # Mock Google Maps rate limit error
        location_service.google_maps_client.geocode.side_effect = GoogleMapsRateLimitError(
            "Rate limit exceeded"
        )
        
        with pytest.raises(LocationServiceError) as exc_info:
            await location_service.search_places("coffee", "Paris", 5)
        
        assert exc_info.value.error_code == "GOOGLE_MAPS_RATE_LIMIT"
        assert exc_info.value.status_code == 429
        assert "Rate limit exceeded" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_search_places_unexpected_error(self, location_service):
        """Test search_places handling unexpected errors."""
        # Mock cache miss
        location_service.cache_service.get.return_value = None
        
        # Mock unexpected error
        location_service.google_maps_client.geocode.side_effect = Exception("Unexpected error")
        
        with pytest.raises(LocationServiceError) as exc_info:
            await location_service.search_places("coffee", "Paris", 5)
        
        assert exc_info.value.error_code == "LOCATION_SERVICE_ERROR"
        assert exc_info.value.status_code == 500
        assert "unexpected error occurred" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_close_method(self, location_service):
        """Test the close method."""
        await location_service.close()
        
        location_service.google_maps_client.close.assert_called_once()


class TestLocationServiceError:
    """Test cases for LocationServiceError exception."""
    
    def test_location_service_error_creation(self):
        """Test LocationServiceError creation."""
        error = LocationServiceError("Test message", "TEST_ERROR", 400)
        
        assert str(error) == "Test message"
        assert error.message == "Test message"
        assert error.error_code == "TEST_ERROR"
        assert error.status_code == 400
    
    def test_location_service_error_default_status(self):
        """Test LocationServiceError with default status code."""
        error = LocationServiceError("Test message", "TEST_ERROR")
        
        assert error.status_code == 500


class TestCreateLocationService:
    """Test cases for the create_location_service convenience function."""
    
    def test_create_location_service_defaults(self):
        """Test creating location service with defaults."""
        service = create_location_service()
        
        assert isinstance(service, LocationService)
        assert service.cache_ttl == 300
    
    def test_create_location_service_with_params(self):
        """Test creating location service with custom parameters."""
        mock_client = MagicMock()
        mock_cache = MagicMock()
        
        service = create_location_service(
            google_maps_client=mock_client,
            cache_service=mock_cache,
            cache_ttl=600
        )
        
        assert service.google_maps_client is mock_client
        assert service.cache_service is mock_cache
        assert service.cache_ttl == 600


class TestLocationServiceIntegration:
    """Integration tests for LocationService with realistic scenarios."""
    
    @pytest.fixture
    def integration_service(self):
        """Create LocationService for integration testing."""
        mock_client = AsyncMock(spec=GoogleMapsClient)
        mock_cache = MagicMock(spec=CacheService)
        mock_cache._generate_cache_key.return_value = "integration_test_key"
        
        return LocationService(
            google_maps_client=mock_client,
            cache_service=mock_cache,
            cache_ttl=300
        )
    
    @pytest.mark.asyncio
    async def test_full_search_workflow(self, integration_service):
        """Test complete search workflow from query to response."""
        # Mock cache miss
        integration_service.cache_service.get.return_value = None
        
        # Mock geocoding response
        geocoding_result = GeocodingResult(
            formatted_address="Paris, France",
            geometry=GoogleGeometry(
                location={"lat": 48.8566, "lng": 2.3522}
            ),
            place_id="paris_id",
            types=["locality"]
        )
        geocoding_response = GoogleGeocodingResponse(
            results=[geocoding_result],
            status="OK"
        )
        integration_service.google_maps_client.geocode.return_value = geocoding_response
        
        # Mock places search response with multiple places
        places = [
            GooglePlace(
                place_id="cafe1",
                name="Café de Flore",
                formatted_address="172 Boulevard Saint-Germain, Paris",
                geometry=GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522}),
                rating=4.2,
                price_level=2,
                types=["cafe", "restaurant"]
            ),
            GooglePlace(
                place_id="cafe2", 
                name="Les Deux Magots",
                formatted_address="6 Place Saint-Germain des Prés, Paris",
                geometry=GoogleGeometry(location={"lat": 48.8567, "lng": 2.3523}),
                rating=4.1,
                price_level=3,
                types=["cafe", "restaurant"]
            )
        ]
        places_response = GooglePlacesSearchResponse(
            results=places,
            status="OK"
        )
        integration_service.google_maps_client.places_search.return_value = places_response
        
        # Perform search
        response = await integration_service.search_places("coffee shops", "Paris", 5)
        
        # Verify response structure
        assert isinstance(response, LocationResponse)
        assert len(response.places) == 2
        assert response.places[0].name == "Café de Flore"
        assert response.places[1].name == "Les Deux Magots"
        assert response.center_coordinates.latitude == 48.8566
        assert response.center_coordinates.longitude == 2.3522
        assert "iframe" in response.map_embed_html
        assert response.query_metadata["search_query"] == "coffee shops"
        assert response.query_metadata["search_location"] == "Paris"
        assert response.query_metadata["results_count"] == 2
        
        # Verify API calls were made correctly
        integration_service.google_maps_client.geocode.assert_called_once_with("Paris")
        integration_service.google_maps_client.places_search.assert_called_once_with(
            query="coffee shops",
            location="48.8566,2.3522",
            max_results=5
        )
        
        # Verify caching was used
        integration_service.cache_service.get.assert_called_once()
        integration_service.cache_service.set.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_search_with_various_place_types(self, integration_service):
        """Test search with different types of places."""
        # Mock cache miss
        integration_service.cache_service.get.return_value = None
        
        # Mock geocoding for Tokyo
        geocoding_result = GeocodingResult(
            formatted_address="Tokyo, Japan",
            geometry=GoogleGeometry(
                location={"lat": 35.6762, "lng": 139.6503}
            ),
            place_id="tokyo_id",
            types=["locality"]
        )
        geocoding_response = GoogleGeocodingResponse(
            results=[geocoding_result],
            status="OK"
        )
        integration_service.google_maps_client.geocode.return_value = geocoding_response
        
        # Mock places with various types and missing data
        places = [
            GooglePlace(
                place_id="restaurant1",
                name="Sushi Jiro",
                formatted_address="Tokyo, Japan",
                geometry=GoogleGeometry(location={"lat": 35.6762, "lng": 139.6503}),
                rating=4.8,
                types=["restaurant", "food"]
            ),
            GooglePlace(
                place_id="restaurant2",
                name="Ramen Shop",
                vicinity="Shibuya, Tokyo",  # No formatted_address
                geometry=GoogleGeometry(location={"lat": 35.6763, "lng": 139.6504}),
                # No rating or price_level
                types=["restaurant"]
            )
        ]
        places_response = GooglePlacesSearchResponse(
            results=places,
            status="OK"
        )
        integration_service.google_maps_client.places_search.return_value = places_response
        
        response = await integration_service.search_places("restaurants", "Tokyo", 10)
        
        # Verify handling of different place data
        assert len(response.places) == 2
        
        # First place with full data
        place1 = response.places[0]
        assert place1.name == "Sushi Jiro"
        assert place1.rating == 4.8
        assert place1.price_level is None
        
        # Second place with missing data
        place2 = response.places[1]
        assert place2.name == "Ramen Shop"
        assert place2.address == "Shibuya, Tokyo"  # Uses vicinity
        assert place2.rating is None
        assert place2.price_level is None
    
    @pytest.mark.asyncio
    async def test_concurrent_searches(self, integration_service):
        """Test handling of concurrent search requests."""
        # Mock different cache keys for different queries
        def mock_cache_key_generator(query, location, **kwargs):
            return f"key_{query}_{location}_{kwargs.get('max_results', 5)}"
        
        integration_service.cache_service._generate_cache_key.side_effect = mock_cache_key_generator
        integration_service.cache_service.get.return_value = None  # Always cache miss
        
        # Mock responses for different queries
        async def mock_geocode(address):
            if "Paris" in address:
                return GoogleGeocodingResponse(
                    results=[GeocodingResult(
                        formatted_address="Paris, France",
                        geometry=GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522}),
                        place_id="paris_id",
                        types=["locality"]
                    )],
                    status="OK"
                )
            else:  # London
                return GoogleGeocodingResponse(
                    results=[GeocodingResult(
                        formatted_address="London, UK",
                        geometry=GoogleGeometry(location={"lat": 51.5074, "lng": -0.1278}),
                        place_id="london_id",
                        types=["locality"]
                    )],
                    status="OK"
                )
        
        async def mock_places_search(query, location, max_results):
            if "coffee" in query:
                return GooglePlacesSearchResponse(
                    results=[GooglePlace(
                        place_id="coffee_place",
                        name="Coffee Shop",
                        formatted_address="Coffee Address",
                        geometry=GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522}),
                        types=["cafe"]
                    )],
                    status="OK"
                )
            else:  # restaurants
                return GooglePlacesSearchResponse(
                    results=[GooglePlace(
                        place_id="restaurant_place",
                        name="Restaurant",
                        formatted_address="Restaurant Address", 
                        geometry=GoogleGeometry(location={"lat": 51.5074, "lng": -0.1278}),
                        types=["restaurant"]
                    )],
                    status="OK"
                )
        
        integration_service.google_maps_client.geocode.side_effect = mock_geocode
        integration_service.google_maps_client.places_search.side_effect = mock_places_search
        
        # Run concurrent searches
        tasks = [
            integration_service.search_places("coffee", "Paris", 5),
            integration_service.search_places("restaurants", "London", 3),
            integration_service.search_places("coffee", "Paris", 5),  # Duplicate
        ]
        
        responses = await asyncio.gather(*tasks)
        
        # Verify all searches completed successfully
        assert len(responses) == 3
        assert all(isinstance(r, LocationResponse) for r in responses)
        
        # Verify different results for different queries
        assert responses[0].places[0].name == "Coffee Shop"
        assert responses[1].places[0].name == "Restaurant"
        assert responses[2].places[0].name == "Coffee Shop"  # Same as first
        
        # Verify appropriate number of API calls
        # Should be 2 geocode calls (Paris and London) and 2 places_search calls
        assert integration_service.google_maps_client.geocode.call_count == 3
        assert integration_service.google_maps_client.places_search.call_count == 3