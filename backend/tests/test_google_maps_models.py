"""
Unit tests for Google Maps API response models.

Tests validation and serialization for all Google Maps API related models.
"""

import pytest
from pydantic import ValidationError

from app.models.google_maps import (
    GoogleGeometry,
    GoogleOpeningHours,
    GooglePhoto,
    GooglePlace,
    GoogleAddressComponent,
    GeocodingResult,
    GooglePlacesSearchResponse,
    GoogleGeocodingResponse
)


class TestGoogleGeometry:
    """Test cases for the GoogleGeometry model."""

    def test_valid_geometry(self):
        """Test creation of valid geometry."""
        geometry = GoogleGeometry(
            location={"lat": 48.8566, "lng": 2.3522},
            location_type="ROOFTOP"
        )
        
        assert geometry.location["lat"] == 48.8566
        assert geometry.location["lng"] == 2.3522
        assert geometry.location_type == "ROOFTOP"

    def test_geometry_with_viewport(self):
        """Test geometry with viewport bounds."""
        geometry = GoogleGeometry(
            location={"lat": 48.8566, "lng": 2.3522},
            viewport={
                "northeast": {"lat": 48.8580, "lng": 2.3540},
                "southwest": {"lat": 48.8550, "lng": 2.3500}
            }
        )
        
        assert "northeast" in geometry.viewport
        assert "southwest" in geometry.viewport

    def test_invalid_location_missing_fields(self):
        """Test invalid location missing lat or lng."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleGeometry(location={"lat": 48.8566})  # Missing lng
        assert "Location must contain lat and lng fields" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            GoogleGeometry(location={"lng": 2.3522})  # Missing lat
        assert "Location must contain lat and lng fields" in str(exc_info.value)

    def test_invalid_coordinate_values(self):
        """Test invalid coordinate values."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleGeometry(location={"lat": 91.0, "lng": 0.0})
        assert "Latitude must be between -90 and 90" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            GoogleGeometry(location={"lat": 0.0, "lng": 181.0})
        assert "Longitude must be between -180 and 180" in str(exc_info.value)

    def test_invalid_coordinate_types(self):
        """Test invalid coordinate data types."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleGeometry(location={"lat": "invalid", "lng": 2.3522})
        assert "Input should be a valid number" in str(exc_info.value)


class TestGooglePhoto:
    """Test cases for the GooglePhoto model."""

    def test_valid_photo(self):
        """Test creation of valid photo."""
        photo = GooglePhoto(
            height=400,
            width=600,
            photo_reference="test_photo_ref",
            html_attributions=["Test Attribution"]
        )
        
        assert photo.height == 400
        assert photo.width == 600
        assert photo.photo_reference == "test_photo_ref"
        assert len(photo.html_attributions) == 1

    def test_invalid_photo_dimensions(self):
        """Test invalid photo dimensions."""
        with pytest.raises(ValidationError) as exc_info:
            GooglePhoto(
                height=0,
                width=600,
                photo_reference="test_ref"
            )
        assert "Input should be greater than or equal to 1" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            GooglePhoto(
                height=400,
                width=0,
                photo_reference="test_ref"
            )
        assert "Input should be greater than or equal to 1" in str(exc_info.value)

    def test_empty_photo_reference(self):
        """Test empty photo reference."""
        with pytest.raises(ValidationError) as exc_info:
            GooglePhoto(
                height=400,
                width=600,
                photo_reference=""
            )
        assert "String should have at least 1 character" in str(exc_info.value)


class TestGooglePlace:
    """Test cases for the GooglePlace model."""

    def test_valid_google_place(self):
        """Test creation of valid Google place."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        place = GooglePlace(
            place_id="ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
            name="Café de Flore",
            formatted_address="172 Boulevard Saint-Germain, 75006 Paris, France",
            geometry=geometry,
            rating=4.2,
            price_level=2,
            types=["cafe", "restaurant"],
            user_ratings_total=1250
        )
        
        assert place.name == "Café de Flore"
        assert place.rating == 4.2
        assert place.price_level == 2
        assert len(place.types) == 2

    def test_google_place_minimal_fields(self):
        """Test Google place with only required fields."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        place = GooglePlace(
            place_id="test_id",
            name="Test Place",
            geometry=geometry
        )
        
        assert place.name == "Test Place"
        assert place.formatted_address is None
        assert place.rating is None
        assert place.types == []

    def test_invalid_google_place_rating(self):
        """Test invalid rating values for Google place."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        
        with pytest.raises(ValidationError) as exc_info:
            GooglePlace(
                place_id="test_id",
                name="Test Place",
                geometry=geometry,
                rating=6.0
            )
        assert "Input should be less than or equal to 5" in str(exc_info.value)

    def test_too_many_place_types(self):
        """Test validation of too many place types."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        
        with pytest.raises(ValidationError) as exc_info:
            GooglePlace(
                place_id="test_id",
                name="Test Place",
                geometry=geometry,
                types=["type"] * 31  # Too many types
            )
        assert "Too many place types" in str(exc_info.value)

    def test_google_place_with_photos(self):
        """Test Google place with photos."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        photo = GooglePhoto(
            height=400,
            width=600,
            photo_reference="test_ref"
        )
        
        place = GooglePlace(
            place_id="test_id",
            name="Test Place",
            geometry=geometry,
            photos=[photo]
        )
        
        assert len(place.photos) == 1
        assert place.photos[0].photo_reference == "test_ref"


class TestGoogleAddressComponent:
    """Test cases for the GoogleAddressComponent model."""

    def test_valid_address_component(self):
        """Test creation of valid address component."""
        component = GoogleAddressComponent(
            long_name="Paris",
            short_name="Paris",
            types=["locality", "political"]
        )
        
        assert component.long_name == "Paris"
        assert component.short_name == "Paris"
        assert len(component.types) == 2

    def test_empty_component_types(self):
        """Test address component with no types."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleAddressComponent(
                long_name="Paris",
                short_name="Paris",
                types=[]
            )
        assert "Address component must have at least one type" in str(exc_info.value)

    def test_too_many_component_types(self):
        """Test address component with too many types."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleAddressComponent(
                long_name="Paris",
                short_name="Paris",
                types=["type"] * 11  # Too many types
            )
        assert "Too many address component types" in str(exc_info.value)


class TestGeocodingResult:
    """Test cases for the GeocodingResult model."""

    def test_valid_geocoding_result(self):
        """Test creation of valid geocoding result."""
        geometry = GoogleGeometry(location={"lat": 48.8583701, "lng": 2.2944813})
        result = GeocodingResult(
            formatted_address="Eiffel Tower, Champ de Mars, 5 Avenue Anatole France, 75007 Paris, France",
            geometry=geometry,
            place_id="ChIJLU7jZClu5kcR4PcOOO6p3I0",
            types=["establishment", "point_of_interest", "tourist_attraction"]
        )
        
        assert "Eiffel Tower" in result.formatted_address
        assert len(result.types) == 3
        assert result.place_id == "ChIJLU7jZClu5kcR4PcOOO6p3I0"

    def test_geocoding_result_with_components(self):
        """Test geocoding result with address components."""
        geometry = GoogleGeometry(location={"lat": 48.8583701, "lng": 2.2944813})
        component = GoogleAddressComponent(
            long_name="Paris",
            short_name="Paris",
            types=["locality", "political"]
        )
        
        result = GeocodingResult(
            formatted_address="Test Address",
            geometry=geometry,
            place_id="test_id",
            types=["establishment"],
            address_components=[component]
        )
        
        assert len(result.address_components) == 1
        assert result.address_components[0].long_name == "Paris"

    def test_geocoding_result_empty_types(self):
        """Test geocoding result with no types."""
        geometry = GoogleGeometry(location={"lat": 48.8583701, "lng": 2.2944813})
        
        with pytest.raises(ValidationError) as exc_info:
            GeocodingResult(
                formatted_address="Test Address",
                geometry=geometry,
                place_id="test_id",
                types=[]
            )
        assert "Geocoding result must have at least one type" in str(exc_info.value)


class TestGooglePlacesSearchResponse:
    """Test cases for the GooglePlacesSearchResponse model."""

    def test_valid_places_search_response(self):
        """Test creation of valid places search response."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        place = GooglePlace(
            place_id="test_id",
            name="Test Place",
            geometry=geometry
        )
        
        response = GooglePlacesSearchResponse(
            results=[place],
            status="OK"
        )
        
        assert len(response.results) == 1
        assert response.status == "OK"
        assert response.error_message is None

    def test_places_search_response_with_error(self):
        """Test places search response with error."""
        response = GooglePlacesSearchResponse(
            results=[],
            status="REQUEST_DENIED",
            error_message="API key invalid"
        )
        
        assert len(response.results) == 0
        assert response.status == "REQUEST_DENIED"
        assert response.error_message == "API key invalid"

    def test_invalid_places_search_status(self):
        """Test invalid status in places search response."""
        with pytest.raises(ValidationError) as exc_info:
            GooglePlacesSearchResponse(
                results=[],
                status="INVALID_STATUS"
            )
        assert "Invalid status: INVALID_STATUS" in str(exc_info.value)

    def test_too_many_places_results(self):
        """Test too many results in places search response."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        results = []
        
        for i in range(61):  # Too many results
            place = GooglePlace(
                place_id=f"id_{i}",
                name=f"Place {i}",
                geometry=geometry
            )
            results.append(place)
        
        with pytest.raises(ValidationError) as exc_info:
            GooglePlacesSearchResponse(
                results=results,
                status="OK"
            )
        assert "Too many results in response" in str(exc_info.value)

    def test_places_search_response_with_next_page_token(self):
        """Test places search response with next page token."""
        response = GooglePlacesSearchResponse(
            results=[],
            status="OK",
            next_page_token="test_token_123"
        )
        
        assert response.next_page_token == "test_token_123"


class TestGoogleGeocodingResponse:
    """Test cases for the GoogleGeocodingResponse model."""

    def test_valid_geocoding_response(self):
        """Test creation of valid geocoding response."""
        geometry = GoogleGeometry(location={"lat": 48.8583701, "lng": 2.2944813})
        result = GeocodingResult(
            formatted_address="Test Address",
            geometry=geometry,
            place_id="test_id",
            types=["establishment"]
        )
        
        response = GoogleGeocodingResponse(
            results=[result],
            status="OK"
        )
        
        assert len(response.results) == 1
        assert response.status == "OK"

    def test_geocoding_response_zero_results(self):
        """Test geocoding response with zero results."""
        response = GoogleGeocodingResponse(
            results=[],
            status="ZERO_RESULTS"
        )
        
        assert len(response.results) == 0
        assert response.status == "ZERO_RESULTS"

    def test_invalid_geocoding_status(self):
        """Test invalid status in geocoding response."""
        with pytest.raises(ValidationError) as exc_info:
            GoogleGeocodingResponse(
                results=[],
                status="INVALID_GEOCODING_STATUS"
            )
        assert "Invalid geocoding status: INVALID_GEOCODING_STATUS" in str(exc_info.value)

    def test_too_many_geocoding_results(self):
        """Test too many results in geocoding response."""
        geometry = GoogleGeometry(location={"lat": 48.8566, "lng": 2.3522})
        results = []
        
        for i in range(21):  # Too many results
            result = GeocodingResult(
                formatted_address=f"Address {i}",
                geometry=geometry,
                place_id=f"id_{i}",
                types=["establishment"]
            )
            results.append(result)
        
        with pytest.raises(ValidationError) as exc_info:
            GoogleGeocodingResponse(
                results=results,
                status="OK"
            )
        assert "Too many geocoding results" in str(exc_info.value)

    def test_geocoding_response_with_error(self):
        """Test geocoding response with error message."""
        response = GoogleGeocodingResponse(
            results=[],
            status="REQUEST_DENIED",
            error_message="Geocoding API access denied"
        )
        
        assert response.status == "REQUEST_DENIED"
        assert response.error_message == "Geocoding API access denied"