"""
Unit tests for location data models.

Tests validation, serialization, and business logic for all location-related models.
"""

import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError

from app.models.location import (
    Coordinates,
    Place,
    LocationRequest,
    LocationResponse,
    CacheEntry
)


class TestCoordinates:
    """Test cases for the Coordinates model."""

    def test_valid_coordinates(self):
        """Test creation of valid coordinates."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        assert coords.latitude == 48.8566
        assert coords.longitude == 2.3522

    def test_boundary_coordinates(self):
        """Test coordinates at valid boundaries."""
        # Test boundary values
        coords_north = Coordinates(latitude=90.0, longitude=0.0)
        coords_south = Coordinates(latitude=-90.0, longitude=0.0)
        coords_east = Coordinates(latitude=0.0, longitude=180.0)
        coords_west = Coordinates(latitude=0.0, longitude=-180.0)
        
        assert coords_north.latitude == 90.0
        assert coords_south.latitude == -90.0
        assert coords_east.longitude == 180.0
        assert coords_west.longitude == -180.0

    def test_invalid_latitude(self):
        """Test invalid latitude values."""
        with pytest.raises(ValidationError) as exc_info:
            Coordinates(latitude=91.0, longitude=0.0)
        assert "Input should be less than or equal to 90" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            Coordinates(latitude=-91.0, longitude=0.0)
        assert "Input should be greater than or equal to -90" in str(exc_info.value)

    def test_invalid_longitude(self):
        """Test invalid longitude values."""
        with pytest.raises(ValidationError) as exc_info:
            Coordinates(latitude=0.0, longitude=181.0)
        assert "Input should be less than or equal to 180" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            Coordinates(latitude=0.0, longitude=-181.0)
        assert "Input should be greater than or equal to -180" in str(exc_info.value)

    def test_coordinates_serialization(self):
        """Test JSON serialization of coordinates."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        json_data = coords.model_dump()
        
        assert json_data == {
            "latitude": 48.8566,
            "longitude": 2.3522
        }


class TestPlace:
    """Test cases for the Place model."""

    def test_valid_place(self):
        """Test creation of a valid place."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        place = Place(
            name="Café de Flore",
            address="172 Boulevard Saint-Germain, 75006 Paris, France",
            coordinates=coords,
            rating=4.2,
            price_level=2,
            place_id="ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
            types=["cafe", "restaurant"]
        )
        
        assert place.name == "Café de Flore"
        assert place.rating == 4.2
        assert place.price_level == 2
        assert len(place.types) == 2

    def test_place_minimal_fields(self):
        """Test place with only required fields."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        place = Place(
            name="Test Place",
            address="Test Address",
            coordinates=coords,
            place_id="test_place_id"
        )
        
        assert place.name == "Test Place"
        assert place.rating is None
        assert place.price_level is None
        assert place.types == []

    def test_invalid_place_name(self):
        """Test invalid place names."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        
        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="",
                address="Test Address",
                coordinates=coords,
                place_id="test_id"
            )
        assert "String should have at least 1 character" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="x" * 201,  # Too long
                address="Test Address",
                coordinates=coords,
                place_id="test_id"
            )
        assert "String should have at most 200 characters" in str(exc_info.value)

    def test_invalid_rating(self):
        """Test invalid rating values."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        
        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="Test Place",
                address="Test Address",
                coordinates=coords,
                place_id="test_id",
                rating=-1.0
            )
        assert "Input should be greater than or equal to 0" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="Test Place",
                address="Test Address",
                coordinates=coords,
                place_id="test_id",
                rating=6.0
            )
        assert "Input should be less than or equal to 5" in str(exc_info.value)

    def test_invalid_price_level(self):
        """Test invalid price level values."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        
        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="Test Place",
                address="Test Address",
                coordinates=coords,
                place_id="test_id",
                price_level=-1
            )
        assert "Input should be greater than or equal to 0" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="Test Place",
                address="Test Address",
                coordinates=coords,
                place_id="test_id",
                price_level=5
            )
        assert "Input should be less than or equal to 4" in str(exc_info.value)

    def test_too_many_types(self):
        """Test validation of too many place types."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        
        with pytest.raises(ValidationError) as exc_info:
            Place(
                name="Test Place",
                address="Test Address",
                coordinates=coords,
                place_id="test_id",
                types=["type"] * 21  # Too many types
            )
        assert "Too many place types (maximum 20)" in str(exc_info.value)


class TestLocationRequest:
    """Test cases for the LocationRequest model."""

    def test_valid_location_request(self):
        """Test creation of a valid location request."""
        request = LocationRequest(
            query="coffee shops",
            location="Eiffel Tower, Paris",
            max_results=5
        )
        
        assert request.query == "coffee shops"
        assert request.location == "Eiffel Tower, Paris"
        assert request.max_results == 5

    def test_location_request_defaults(self):
        """Test default values for location request."""
        request = LocationRequest(
            query="restaurants",
            location="Tokyo"
        )
        
        assert request.max_results == 5  # Default value

    def test_query_validation(self):
        """Test query field validation."""
        # Test minimum length
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="x", location="Paris")
        assert "String should have at least 2 characters" in str(exc_info.value)

        # Test maximum length
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="x" * 201, location="Paris")
        assert "String should have at most 200 characters" in str(exc_info.value)

        # Test invalid characters
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee<script>", location="Paris")
        assert "Query contains invalid characters" in str(exc_info.value)

    def test_location_validation(self):
        """Test location field validation."""
        # Test minimum length
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee", location="x")
        assert "String should have at least 2 characters" in str(exc_info.value)

        # Test maximum length
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee", location="x" * 201)
        assert "String should have at most 200 characters" in str(exc_info.value)

        # Test invalid characters
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee", location="Paris'>alert()")
        assert "Location contains invalid characters" in str(exc_info.value)

    def test_max_results_validation(self):
        """Test max_results field validation."""
        # Test minimum value
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee", location="Paris", max_results=0)
        assert "Input should be greater than or equal to 1" in str(exc_info.value)

        # Test maximum value
        with pytest.raises(ValidationError) as exc_info:
            LocationRequest(query="coffee", location="Paris", max_results=21)
        assert "Input should be less than or equal to 20" in str(exc_info.value)

    def test_query_whitespace_trimming(self):
        """Test that query and location are trimmed of whitespace."""
        request = LocationRequest(
            query="  coffee shops  ",
            location="  Paris  "
        )
        
        assert request.query == "coffee shops"
        assert request.location == "Paris"


class TestLocationResponse:
    """Test cases for the LocationResponse model."""

    def test_valid_location_response(self):
        """Test creation of a valid location response."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        place = Place(
            name="Test Place",
            address="Test Address",
            coordinates=coords,
            place_id="test_id"
        )
        
        response = LocationResponse(
            places=[place],
            map_embed_html="<iframe src='test'></iframe>",
            center_coordinates=coords,
            query_metadata={"test": "data"}
        )
        
        assert len(response.places) == 1
        assert response.map_embed_html == "<iframe src='test'></iframe>"
        assert response.center_coordinates.latitude == 48.8566

    def test_empty_location_response(self):
        """Test location response with no places."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        
        response = LocationResponse(
            places=[],
            map_embed_html="<iframe src='test'></iframe>",
            center_coordinates=coords
        )
        
        assert len(response.places) == 0
        assert response.query_metadata == {}  # Default empty dict

    def test_too_many_places(self):
        """Test validation of too many places in response."""
        coords = Coordinates(latitude=48.8566, longitude=2.3522)
        places = []
        
        for i in range(51):  # Too many places
            place = Place(
                name=f"Place {i}",
                address=f"Address {i}",
                coordinates=coords,
                place_id=f"id_{i}"
            )
            places.append(place)
        
        with pytest.raises(ValidationError) as exc_info:
            LocationResponse(
                places=places,
                map_embed_html="<iframe></iframe>",
                center_coordinates=coords
            )
        assert "Too many places in response (maximum 50)" in str(exc_info.value)


class TestCacheEntry:
    """Test cases for the CacheEntry model."""

    def test_valid_cache_entry(self):
        """Test creation of a valid cache entry."""
        entry = CacheEntry(
            data={"test": "data"},
            ttl_seconds=300
        )
        
        assert entry.data == {"test": "data"}
        assert entry.ttl_seconds == 300
        assert isinstance(entry.created_at, datetime)

    def test_cache_entry_expiration(self):
        """Test cache entry expiration logic."""
        # Create entry that should not be expired
        entry = CacheEntry(
            data={"test": "data"},
            ttl_seconds=300
        )
        assert not entry.is_expired()

        # Create entry that should be expired
        past_time = datetime.now() - timedelta(seconds=400)
        entry_expired = CacheEntry(
            data={"test": "data"},
            created_at=past_time,
            ttl_seconds=300
        )
        assert entry_expired.is_expired()

    def test_invalid_ttl(self):
        """Test invalid TTL values."""
        with pytest.raises(ValidationError) as exc_info:
            CacheEntry(
                data={"test": "data"},
                ttl_seconds=0
            )
        assert "Input should be greater than or equal to 1" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            CacheEntry(
                data={"test": "data"},
                ttl_seconds=-1
            )
        assert "Input should be greater than or equal to 1" in str(exc_info.value)

    def test_cache_entry_serialization(self):
        """Test JSON serialization of cache entry."""
        entry = CacheEntry(
            data={"places": [], "query": "test"},
            ttl_seconds=300
        )
        
        json_data = entry.model_dump()
        
        assert "data" in json_data
        assert "created_at" in json_data
        assert "ttl_seconds" in json_data
        assert json_data["ttl_seconds"] == 300