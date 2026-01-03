"""
Core data models for location services.

This module contains Pydantic models for location requests, responses,
and related data structures used throughout the application.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
import re


class Coordinates(BaseModel):
    """Geographic coordinates with latitude and longitude."""
    
    latitude: float = Field(
        ..., 
        ge=-90, 
        le=90, 
        description="Latitude in decimal degrees (-90 to 90)"
    )
    longitude: float = Field(
        ..., 
        ge=-180, 
        le=180, 
        description="Longitude in decimal degrees (-180 to 180)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "latitude": 48.8566,
                "longitude": 2.3522
            }
        }


class Place(BaseModel):
    """Represents a place or location with details from Google Maps."""
    
    name: str = Field(..., min_length=1, max_length=200, description="Name of the place")
    address: str = Field(..., min_length=1, max_length=500, description="Formatted address")
    coordinates: Coordinates = Field(..., description="Geographic coordinates")
    rating: Optional[float] = Field(
        None, 
        ge=0, 
        le=5, 
        description="Rating from 0 to 5 stars"
    )
    price_level: Optional[int] = Field(
        None, 
        ge=0, 
        le=4, 
        description="Price level from 0 (free) to 4 (very expensive)"
    )
    place_id: str = Field(..., min_length=1, description="Google Maps place ID")
    types: List[str] = Field(default_factory=list, description="List of place types")

    @validator('types')
    def validate_types(cls, v):
        """Ensure types list doesn't exceed reasonable limits."""
        if len(v) > 20:
            raise ValueError('Too many place types (maximum 20)')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Café de Flore",
                "address": "172 Boulevard Saint-Germain, 75006 Paris, France",
                "coordinates": {
                    "latitude": 48.8566,
                    "longitude": 2.3522
                },
                "rating": 4.2,
                "price_level": 2,
                "place_id": "ChIJd7ZhZhZu5kcRVvLXlG2_XyM",
                "types": ["cafe", "restaurant", "food", "point_of_interest"]
            }
        }


class LocationRequest(BaseModel):
    """Request model for location search operations."""
    
    query: str = Field(
        ..., 
        min_length=2, 
        max_length=200, 
        description="What to search for (e.g., 'coffee shops', 'restaurants')"
    )
    location: str = Field(
        ..., 
        min_length=2, 
        max_length=200, 
        description="Where to search (e.g., 'Eiffel Tower', 'Tokyo', 'near me')"
    )
    max_results: int = Field(
        default=5, 
        ge=1, 
        le=20, 
        description="Maximum number of results to return"
    )

    @validator('query')
    def validate_query(cls, v):
        """Validate and sanitize the search query."""
        v = v.strip()
        if len(v) < 2:
            raise ValueError('Query must be at least 2 characters long')
        if len(v) > 200:
            raise ValueError('Query is too long (maximum 200 characters)')
        
        # Check for potentially malicious patterns
        if re.search(r'[<>"\']', v):
            raise ValueError('Query contains invalid characters')
        
        return v

    @validator('location')
    def validate_location(cls, v):
        """Validate and sanitize the location parameter."""
        v = v.strip()
        if len(v) < 2:
            raise ValueError('Location must be at least 2 characters long')
        if len(v) > 200:
            raise ValueError('Location is too long (maximum 200 characters)')
        
        # Check for potentially malicious patterns
        if re.search(r'[<>"\']', v):
            raise ValueError('Location contains invalid characters')
        
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "query": "coffee shops",
                "location": "Eiffel Tower, Paris",
                "max_results": 5
            }
        }


class LocationResponse(BaseModel):
    """Response model for location search operations."""
    
    places: List[Place] = Field(default_factory=list, description="List of found places")
    map_embed_html: str = Field(..., description="HTML for embedded Google Map")
    center_coordinates: Coordinates = Field(..., description="Center coordinates for the map")
    query_metadata: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Additional metadata about the query"
    )

    @validator('places')
    def validate_places_count(cls, v):
        """Ensure places list doesn't exceed reasonable limits."""
        if len(v) > 50:
            raise ValueError('Too many places in response (maximum 50)')
        return v

    class Config:
        json_schema_extra = {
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
                        "types": ["cafe", "restaurant"]
                    }
                ],
                "map_embed_html": "<iframe src='...'></iframe>",
                "center_coordinates": {
                    "latitude": 48.8566,
                    "longitude": 2.3522
                },
                "query_metadata": {
                    "search_query": "coffee shops",
                    "search_location": "Eiffel Tower, Paris",
                    "results_count": 1,
                    "search_timestamp": "2024-01-15T10:30:00Z"
                }
            }
        }


class CacheEntry(BaseModel):
    """Model for cache entries with TTL support."""
    
    data: Dict[str, Any] = Field(..., description="Cached data")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    ttl_seconds: int = Field(..., ge=1, description="Time to live in seconds")

    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        return (datetime.now() - self.created_at).total_seconds() > self.ttl_seconds

    class Config:
        json_schema_extra = {
            "example": {
                "data": {"places": [], "query": "coffee shops"},
                "created_at": "2024-01-15T10:30:00Z",
                "ttl_seconds": 300
            }
        }