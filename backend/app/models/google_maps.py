"""
Google Maps API response models.

This module contains Pydantic models that mirror the structure of responses
from Google Maps APIs (Places API, Geocoding API) for type safety and validation.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union


class GoogleGeometry(BaseModel):
    """Geometry information from Google Maps API responses."""
    
    location: Dict[str, float] = Field(..., description="Lat/lng coordinates")
    location_type: Optional[str] = Field(None, description="Type of location result")
    viewport: Optional[Dict[str, Dict[str, float]]] = Field(
        None, 
        description="Viewport bounds for the result"
    )
    bounds: Optional[Dict[str, Dict[str, float]]] = Field(
        None, 
        description="Bounding box for the result"
    )

    @validator('location')
    def validate_location_coords(cls, v):
        """Validate that location contains valid lat/lng coordinates."""
        if 'lat' not in v or 'lng' not in v:
            raise ValueError('Location must contain lat and lng fields')
        
        lat = v['lat']
        lng = v['lng']
        
        if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
            raise ValueError('Latitude and longitude must be numeric')
        
        if not (-90 <= lat <= 90):
            raise ValueError('Latitude must be between -90 and 90')
        
        if not (-180 <= lng <= 180):
            raise ValueError('Longitude must be between -180 and 180')
        
        return v


class GoogleOpeningHours(BaseModel):
    """Opening hours information from Google Places API."""
    
    open_now: Optional[bool] = Field(None, description="Whether the place is open now")
    periods: Optional[List[Dict[str, Any]]] = Field(
        None, 
        description="Opening periods for each day"
    )
    weekday_text: Optional[List[str]] = Field(
        None, 
        description="Human-readable opening hours"
    )


class GooglePhoto(BaseModel):
    """Photo reference from Google Places API."""
    
    height: int = Field(..., ge=1, description="Photo height in pixels")
    width: int = Field(..., ge=1, description="Photo width in pixels")
    photo_reference: str = Field(..., min_length=1, description="Photo reference string")
    html_attributions: List[str] = Field(
        default_factory=list, 
        description="Required attributions"
    )


class GooglePlace(BaseModel):
    """Google Places API response model."""
    
    place_id: str = Field(..., min_length=1, description="Unique place identifier")
    name: str = Field(..., min_length=1, description="Name of the place")
    formatted_address: Optional[str] = Field(None, description="Human-readable address")
    geometry: GoogleGeometry = Field(..., description="Geographic information")
    rating: Optional[float] = Field(
        None, 
        ge=0, 
        le=5, 
        description="Average rating (0-5 stars)"
    )
    price_level: Optional[int] = Field(
        None, 
        ge=0, 
        le=4, 
        description="Price level (0=free, 4=very expensive)"
    )
    types: List[str] = Field(default_factory=list, description="List of place types")
    user_ratings_total: Optional[int] = Field(
        None, 
        ge=0, 
        description="Total number of ratings"
    )
    vicinity: Optional[str] = Field(None, description="Simplified address")
    opening_hours: Optional[GoogleOpeningHours] = Field(
        None, 
        description="Opening hours information"
    )
    photos: Optional[List[GooglePhoto]] = Field(
        None, 
        description="Photos of the place"
    )
    business_status: Optional[str] = Field(None, description="Business operational status")
    permanently_closed: Optional[bool] = Field(
        None, 
        description="Whether the place is permanently closed"
    )

    @validator('types')
    def validate_types_list(cls, v):
        """Validate the types list."""
        if len(v) > 30:  # Google typically returns fewer than 30 types
            raise ValueError('Too many place types')
        return v

    class Config:
        json_schema_extra = {
            "example": {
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
        }


class GoogleAddressComponent(BaseModel):
    """Address component from Google Geocoding API."""
    
    long_name: str = Field(..., description="Full name of the address component")
    short_name: str = Field(..., description="Abbreviated name of the component")
    types: List[str] = Field(..., description="Types that apply to this component")

    @validator('types')
    def validate_component_types(cls, v):
        """Validate address component types."""
        if not v:
            raise ValueError('Address component must have at least one type')
        if len(v) > 10:
            raise ValueError('Too many address component types')
        return v


class GeocodingResult(BaseModel):
    """Google Geocoding API response model."""
    
    formatted_address: str = Field(..., description="Human-readable address")
    geometry: GoogleGeometry = Field(..., description="Geographic information")
    place_id: str = Field(..., min_length=1, description="Unique place identifier")
    types: List[str] = Field(..., description="Types that apply to this result")
    address_components: Optional[List[GoogleAddressComponent]] = Field(
        None, 
        description="Breakdown of address into components"
    )
    partial_match: Optional[bool] = Field(
        None, 
        description="Whether the result is a partial match"
    )
    postcode_localities: Optional[List[str]] = Field(
        None, 
        description="Localities within a postal code"
    )

    @validator('types')
    def validate_result_types(cls, v):
        """Validate geocoding result types."""
        if not v:
            raise ValueError('Geocoding result must have at least one type')
        return v

    class Config:
        json_schema_extra = {
            "example": {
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
        }


class GooglePlacesSearchResponse(BaseModel):
    """Complete response from Google Places API search."""
    
    results: List[GooglePlace] = Field(default_factory=list, description="Search results")
    status: str = Field(..., description="Status of the request")
    error_message: Optional[str] = Field(None, description="Error message if status != OK")
    info_messages: Optional[List[str]] = Field(
        None, 
        description="Additional information messages"
    )
    next_page_token: Optional[str] = Field(
        None, 
        description="Token for retrieving additional results"
    )

    @validator('status')
    def validate_status(cls, v):
        """Validate the API response status."""
        valid_statuses = [
            'OK', 'ZERO_RESULTS', 'OVER_QUERY_LIMIT', 'REQUEST_DENIED',
            'INVALID_REQUEST', 'UNKNOWN_ERROR'
        ]
        if v not in valid_statuses:
            raise ValueError(f'Invalid status: {v}')
        return v

    @validator('results')
    def validate_results_count(cls, v):
        """Validate results count doesn't exceed API limits."""
        if len(v) > 60:  # Google Places API returns max 60 results
            raise ValueError('Too many results in response')
        return v


class GoogleGeocodingResponse(BaseModel):
    """Complete response from Google Geocoding API."""
    
    results: List[GeocodingResult] = Field(
        default_factory=list, 
        description="Geocoding results"
    )
    status: str = Field(..., description="Status of the request")
    error_message: Optional[str] = Field(None, description="Error message if status != OK")

    @validator('status')
    def validate_geocoding_status(cls, v):
        """Validate the geocoding API response status."""
        valid_statuses = [
            'OK', 'ZERO_RESULTS', 'OVER_DAILY_LIMIT', 'OVER_QUERY_LIMIT',
            'REQUEST_DENIED', 'INVALID_REQUEST', 'UNKNOWN_ERROR'
        ]
        if v not in valid_statuses:
            raise ValueError(f'Invalid geocoding status: {v}')
        return v

    @validator('results')
    def validate_geocoding_results_count(cls, v):
        """Validate geocoding results count."""
        if len(v) > 20:  # Reasonable limit for geocoding results
            raise ValueError('Too many geocoding results')
        return v