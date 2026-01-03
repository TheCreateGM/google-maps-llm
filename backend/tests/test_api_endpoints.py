"""
Integration tests for FastAPI endpoints.

Tests the API endpoints with proper request/response handling,
error scenarios, and validation.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any
from fastapi.testclient import TestClient
from fastapi import status

from app.main import app
from app.models.location import LocationRequest, LocationResponse, Place, Coordinates
from app.services.location_service import LocationServiceError
from app.services.google_maps_client import GoogleMapsAPIError
from app.dependencies import get_location_service


# Create test client
client = TestClient(app)


class TestLocationEndpoints:
    """Test cases for location API endpoints."""
    
    def test_root_endpoint(self):
        """Test the root endpoint returns API information."""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"] == "LLM Maps Integration API"
        assert data["version"] == "1.0.0"
        assert "docs" in data
        assert "health" in data
        assert "api_endpoints" in data
    
    def test_basic_health_endpoint(self):
        """Test the basic health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "llm-maps-integration-api"
        assert data["version"] == "1.0.0"
    
    def test_detailed_health_endpoint_healthy(self):
        """Test the detailed health check endpoint when service is healthy."""
        # Mock location service
        mock_service = MagicMock()
        mock_service.google_maps_client.geocode = AsyncMock()
        mock_service.google_maps_client.geocode.return_value = MagicMock(
            results=[MagicMock()]
        )
        mock_service.cache_service.set = MagicMock()
        mock_service.cache_service.get = MagicMock(return_value={"test": True})
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            response = client.get("/api/health")
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["status"] == "healthy"
            assert data["service"] == "location-api"
            assert data["dependencies"]["google_maps"] == "available"
            assert data["dependencies"]["cache"] == "available"
            assert "timestamp" in data
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_detailed_health_endpoint_unhealthy(self):
        """Test the detailed health check endpoint when service is unhealthy."""
        # Mock location service with failing dependencies
        mock_service = MagicMock()
        mock_service.google_maps_client.geocode = AsyncMock(
            side_effect=Exception("API key invalid")
        )
        mock_service.cache_service.set = MagicMock(side_effect=Exception("Cache error"))
        mock_service.cache_service.get = MagicMock(side_effect=Exception("Cache error"))
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            response = client.get("/api/health")
            
            assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
            data = response.json()
            assert data["status"] == "unhealthy"
            assert data["dependencies"]["google_maps"] == "unavailable"
            assert data["dependencies"]["cache"] == "unavailable"
            assert "errors" in data
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_find_location_success(self):
        """Test successful location search."""
        # Mock successful location service response
        mock_service = MagicMock()
        mock_response = LocationResponse(
            places=[
                Place(
                    name="Test Cafe",
                    address="123 Test St, Test City",
                    coordinates=Coordinates(latitude=40.7128, longitude=-74.0060),
                    rating=4.5,
                    price_level=2,
                    place_id="test_place_id",
                    types=["cafe", "restaurant"]
                )
            ],
            map_embed_html="<iframe src='test'></iframe>",
            center_coordinates=Coordinates(latitude=40.7128, longitude=-74.0060),
            query_metadata={
                "search_query": "coffee shops",
                "search_location": "New York",
                "results_count": 1
            }
        )
        mock_service.search_places = AsyncMock(return_value=mock_response)
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            # Make request
            request_data = {
                "query": "coffee shops",
                "location": "New York",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert len(data["places"]) == 1
            assert data["places"][0]["name"] == "Test Cafe"
            assert data["places"][0]["rating"] == 4.5
            assert "map_embed_html" in data
            assert "center_coordinates" in data
            assert "query_metadata" in data
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_find_location_validation_error_missing_query(self):
        """Test validation error when query is missing."""
        request_data = {
            "location": "New York",
            "max_results": 5
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
        assert "details" in data
    
    def test_find_location_validation_error_short_query(self):
        """Test validation error when query is too short."""
        request_data = {
            "query": "a",  # Too short
            "location": "New York",
            "max_results": 5
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
    
    def test_find_location_validation_error_long_query(self):
        """Test validation error when query is too long."""
        request_data = {
            "query": "a" * 201,  # Too long
            "location": "New York",
            "max_results": 5
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
    
    def test_find_location_validation_error_invalid_characters(self):
        """Test validation error when query contains invalid characters."""
        request_data = {
            "query": "coffee<script>alert('xss')</script>",
            "location": "New York",
            "max_results": 5
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
    
    def test_find_location_validation_error_invalid_max_results(self):
        """Test validation error when max_results is out of range."""
        request_data = {
            "query": "coffee shops",
            "location": "New York",
            "max_results": 25  # Too high
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
    
    def test_find_location_service_error(self):
        """Test handling of LocationServiceError."""
        # Mock service to raise LocationServiceError
        mock_service = MagicMock()
        mock_service.search_places = AsyncMock(
            side_effect=LocationServiceError(
                "Google Maps API unavailable",
                "GOOGLE_MAPS_ERROR",
                502
            )
        )
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "coffee shops",
                "location": "New York",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_502_BAD_GATEWAY
            data = response.json()
            assert data["error"] == "Google Maps API unavailable"
            assert data["code"] == "GOOGLE_MAPS_ERROR"
            assert data["query"] == "coffee shops"
            assert data["location"] == "New York"
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_find_location_unexpected_error(self):
        """Test handling of unexpected errors."""
        # Mock service to raise unexpected exception
        mock_service = MagicMock()
        mock_service.search_places = AsyncMock(
            side_effect=Exception("Unexpected error")
        )
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "coffee shops",
                "location": "New York",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            data = response.json()
            assert data["error"] == "An unexpected error occurred"
            assert data["code"] == "INTERNAL_SERVER_ERROR"
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_find_location_no_results(self):
        """Test handling when no locations are found."""
        # Mock service to return empty results
        mock_service = MagicMock()
        mock_response = LocationResponse(
            places=[],
            map_embed_html="<div>No locations found</div>",
            center_coordinates=Coordinates(latitude=0.0, longitude=0.0),
            query_metadata={
                "search_query": "nonexistent place",
                "search_location": "nowhere",
                "results_count": 0,
                "error": "No results found"
            }
        )
        mock_service.search_places = AsyncMock(return_value=mock_response)
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "nonexistent place",
                "location": "nowhere",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert len(data["places"]) == 0
            assert data["query_metadata"]["results_count"] == 0
            assert "error" in data["query_metadata"]
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()


class TestErrorHandlingMiddleware:
    """Test cases for error handling middleware."""
    
    def test_404_not_found(self):
        """Test 404 error handling."""
        response = client.get("/nonexistent-endpoint")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        # FastAPI returns {"detail": "Not Found"} by default for 404s
        assert "detail" in data
        assert data["detail"] == "Not Found"
    
    def test_405_method_not_allowed(self):
        """Test 405 error handling."""
        response = client.put("/api/find-location")
        
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
        data = response.json()
        # FastAPI returns {"detail": "Method Not Allowed"} by default for 405s
        assert "detail" in data
        assert data["detail"] == "Method Not Allowed"
    
    def test_invalid_json_body(self):
        """Test handling of invalid JSON in request body."""
        response = client.post(
            "/api/find-location",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"


class TestRequestSanitization:
    """Test cases for request validation and sanitization."""
    
    def test_query_sanitization_whitespace(self):
        """Test that query whitespace is properly handled."""
        mock_service = MagicMock()
        mock_response = LocationResponse(
            places=[],
            map_embed_html="<div>No results</div>",
            center_coordinates=Coordinates(latitude=0.0, longitude=0.0),
            query_metadata={}
        )
        mock_service.search_places = AsyncMock(return_value=mock_response)
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "  coffee shops  ",  # Leading/trailing whitespace
                "location": "  New York  ",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_200_OK
            # Verify that the service was called with trimmed strings
            mock_service.search_places.assert_called_once_with(
                query="coffee shops",
                location="New York",
                max_results=5
            )
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_location_validation_special_characters(self):
        """Test location validation with special characters."""
        request_data = {
            "query": "restaurants",
            "location": "Paris<script>",  # Invalid characters
            "max_results": 5
        }
        response = client.post("/api/find-location", json=request_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        assert data["error"] == "Request validation failed"
        assert data["code"] == "VALIDATION_ERROR"
    
    def test_default_max_results(self):
        """Test that max_results defaults to 5 when not provided."""
        mock_service = MagicMock()
        mock_response = LocationResponse(
            places=[],
            map_embed_html="<div>No results</div>",
            center_coordinates=Coordinates(latitude=0.0, longitude=0.0),
            query_metadata={}
        )
        mock_service.search_places = AsyncMock(return_value=mock_response)
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "coffee shops",
                "location": "New York"
                # max_results not provided
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_200_OK
            # Verify that the service was called with default max_results=5
            mock_service.search_places.assert_called_once_with(
                query="coffee shops",
                location="New York",
                max_results=5
            )
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()


class TestResponseFormat:
    """Test cases for API response format consistency."""
    
    def test_successful_response_format(self):
        """Test that successful responses have the correct format."""
        mock_service = MagicMock()
        mock_response = LocationResponse(
            places=[
                Place(
                    name="Test Place",
                    address="123 Test St",
                    coordinates=Coordinates(latitude=40.7128, longitude=-74.0060),
                    rating=4.0,
                    price_level=1,
                    place_id="test_id",
                    types=["restaurant"]
                )
            ],
            map_embed_html="<iframe></iframe>",
            center_coordinates=Coordinates(latitude=40.7128, longitude=-74.0060),
            query_metadata={
                "search_query": "test",
                "search_location": "test",
                "results_count": 1
            }
        )
        mock_service.search_places = AsyncMock(return_value=mock_response)
        
        # Override the dependency
        app.dependency_overrides[get_location_service] = lambda: mock_service
        
        try:
            request_data = {
                "query": "test",
                "location": "test",
                "max_results": 5
            }
            response = client.post("/api/find-location", json=request_data)
            
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            
            # Verify response structure
            assert "places" in data
            assert "map_embed_html" in data
            assert "center_coordinates" in data
            assert "query_metadata" in data
            
            # Verify place structure
            place = data["places"][0]
            assert "name" in place
            assert "address" in place
            assert "coordinates" in place
            assert "rating" in place
            assert "price_level" in place
            assert "place_id" in place
            assert "types" in place
            
            # Verify coordinates structure
            coords = place["coordinates"]
            assert "latitude" in coords
            assert "longitude" in coords
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()
    
    def test_error_response_format(self):
        """Test that error responses have consistent format."""
        response = client.post("/api/find-location", json={})
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        data = response.json()
        
        # Verify error response structure
        assert "error" in data
        assert "code" in data
        assert "details" in data
        assert "path" in data
        assert "method" in data
        
        # Verify details structure
        assert isinstance(data["details"], list)
        if data["details"]:
            detail = data["details"][0]
            assert "field" in detail
            assert "message" in detail
            assert "type" in detail