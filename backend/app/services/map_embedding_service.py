"""
Map embedding service for generating Google Maps HTML with markers and info windows.

This module provides functionality to generate interactive Google Maps embeds
with proper iframe configuration, coordinate-based centering, zoom level calculation,
and place markers with info windows.
"""

import logging
import math
from typing import List, Optional, Dict, Any
from urllib.parse import quote, urlencode

from ..models.location import Place, Coordinates
from ..config.settings import settings


logger = logging.getLogger(__name__)


class MapEmbeddingService:
    """
    Service for generating Google Maps embeds with markers and info windows.
    
    This service creates HTML templates for Google Maps that include:
    - Proper iframe configuration
    - Coordinate-based map centering
    - Automatic zoom level calculation
    - Place markers with info windows
    - Interactive map features
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the map embedding service.
        
        Args:
            api_key: Google Maps API key (defaults to settings)
        """
        self.api_key = api_key or settings.google_maps_api_key
        if not self.api_key:
            logger.warning("Google Maps API key not configured")
    
    def generate_interactive_map_embed(
        self, 
        places: List[Place], 
        center: Coordinates,
        width: str = "100%",
        height: str = "400px",
        zoom_level: Optional[int] = None
    ) -> str:
        """
        Generate interactive Google Maps embed with markers and info windows.
        
        Args:
            places: List of places to show as markers
            center: Center coordinates for the map
            width: Map width (CSS format)
            height: Map height (CSS format)
            zoom_level: Optional zoom level override
            
        Returns:
            HTML string with interactive Google Map
        """
        if not self.api_key:
            return self._generate_no_api_key_message()
        
        if not places:
            return self._generate_empty_map_embed(center, width, height)
        
        # Calculate optimal zoom level if not provided
        if zoom_level is None:
            zoom_level = self._calculate_optimal_zoom_level(places, center)
        
        # Generate the map HTML with JavaScript API
        map_html = self._generate_javascript_map_html(
            places, center, width, height, zoom_level
        )
        
        return map_html
    
    def generate_simple_embed(
        self,
        places: List[Place],
        center: Coordinates,
        width: str = "100%", 
        height: str = "400px",
        zoom_level: Optional[int] = None
    ) -> str:
        """
        Generate simple Google Maps embed using iframe (fallback method).
        
        Args:
            places: List of places to show
            center: Center coordinates for the map
            width: Map width (CSS format)
            height: Map height (CSS format)
            zoom_level: Optional zoom level override
            
        Returns:
            HTML string with iframe-based Google Map
        """
        if not self.api_key:
            return self._generate_no_api_key_message()
        
        if not places:
            return self._generate_empty_map_embed(center, width, height)
        
        # Calculate zoom level if not provided
        if zoom_level is None:
            zoom_level = self._calculate_optimal_zoom_level(places, center)
        
        # Use the first place as the main location for the embed
        main_place = places[0]
        
        # Build embed URL parameters
        embed_params = {
            'key': self.api_key,
            'q': f"{main_place.coordinates.latitude},{main_place.coordinates.longitude}",
            'center': f"{center.latitude},{center.longitude}",
            'zoom': str(zoom_level)
        }
        
        embed_url = f"https://www.google.com/maps/embed/v1/place?{urlencode(embed_params)}"
        
        # Generate iframe HTML
        iframe_html = f"""
        <div class="map-container" style="width: {width}; height: {height}; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <iframe
                width="100%"
                height="100%"
                frameborder="0"
                style="border:0"
                referrerpolicy="no-referrer-when-downgrade"
                src="{embed_url}"
                allowfullscreen
                loading="lazy">
            </iframe>
        </div>
        """.strip()
        
        return iframe_html
    
    def _generate_javascript_map_html(
        self,
        places: List[Place],
        center: Coordinates,
        width: str,
        height: str,
        zoom_level: int
    ) -> str:
        """
        Generate interactive map HTML using Google Maps JavaScript API.
        
        Args:
            places: List of places to show as markers
            center: Center coordinates
            width: Map width
            height: Map height
            zoom_level: Zoom level
            
        Returns:
            HTML string with JavaScript-based interactive map
        """
        # Generate unique map ID
        map_id = f"map_{hash(str(places[0].place_id if places else 'empty'))}"
        
        # Prepare places data for JavaScript
        places_json = self._prepare_places_for_javascript(places)
        
        # Generate the complete HTML with embedded JavaScript
        html_template = f"""
        <div class="map-container" style="width: {width}; height: {height}; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <div id="{map_id}" style="width: 100%; height: 100%;"></div>
        </div>
        
        <script>
        (function() {{
            // Check if Google Maps API is already loaded
            if (typeof google === 'undefined' || typeof google.maps === 'undefined') {{
                // Load Google Maps API
                const script = document.createElement('script');
                script.src = 'https://maps.googleapis.com/maps/api/js?key={self.api_key}&callback=initMap_{map_id}';
                script.async = true;
                script.defer = true;
                document.head.appendChild(script);
            }} else {{
                // API already loaded, initialize map directly
                initMap_{map_id}();
            }}
            
            window.initMap_{map_id} = function() {{
                const mapCenter = {{ lat: {center.latitude}, lng: {center.longitude} }};
                const mapOptions = {{
                    zoom: {zoom_level},
                    center: mapCenter,
                    mapTypeId: google.maps.MapTypeId.ROADMAP,
                    gestureHandling: 'cooperative',
                    zoomControl: true,
                    mapTypeControl: false,
                    scaleControl: true,
                    streetViewControl: true,
                    rotateControl: false,
                    fullscreenControl: true
                }};
                
                const map = new google.maps.Map(document.getElementById('{map_id}'), mapOptions);
                const infoWindow = new google.maps.InfoWindow();
                
                // Add markers for each place
                const places = {places_json};
                const markers = [];
                
                places.forEach(function(place, index) {{
                    const marker = new google.maps.Marker({{
                        position: {{ lat: place.coordinates.latitude, lng: place.coordinates.longitude }},
                        map: map,
                        title: place.name,
                        animation: google.maps.Animation.DROP,
                        icon: {{
                            url: 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
                            scaledSize: new google.maps.Size(32, 32)
                        }}
                    }});
                    
                    // Create info window content
                    const infoContent = createInfoWindowContent(place);
                    
                    // Add click listener to marker
                    marker.addListener('click', function() {{
                        infoWindow.setContent(infoContent);
                        infoWindow.open(map, marker);
                    }});
                    
                    markers.push(marker);
                    
                    // Open first marker's info window by default
                    if (index === 0) {{
                        infoWindow.setContent(infoContent);
                        infoWindow.open(map, marker);
                    }}
                }});
                
                // Adjust map bounds to fit all markers if multiple places
                if (markers.length > 1) {{
                    const bounds = new google.maps.LatLngBounds();
                    markers.forEach(function(marker) {{
                        bounds.extend(marker.getPosition());
                    }});
                    map.fitBounds(bounds);
                    
                    // Ensure minimum zoom level
                    google.maps.event.addListenerOnce(map, 'bounds_changed', function() {{
                        if (map.getZoom() > 15) {{
                            map.setZoom(15);
                        }}
                    }});
                }}
            }};
            
            function createInfoWindowContent(place) {{
                const rating = place.rating ? `
                    <div style="margin: 5px 0;">
                        <span style="color: #fbbc04;">★</span> ${{place.rating.toFixed(1)}}
                    </div>
                ` : '';
                
                const priceLevel = place.price_level !== null ? `
                    <div style="margin: 5px 0;">
                        Price: ${'$'.repeat(place.price_level + 1)}
                    </div>
                ` : '';
                
                const types = place.types && place.types.length > 0 ? `
                    <div style="margin: 5px 0; font-size: 12px; color: #666;">
                        ${{place.types.slice(0, 3).join(', ')}}
                    </div>
                ` : '';
                
                return `
                    <div style="max-width: 300px; font-family: Arial, sans-serif;">
                        <h3 style="margin: 0 0 10px 0; color: #1a73e8; font-size: 16px;">${{place.name}}</h3>
                        <p style="margin: 5px 0; color: #666; font-size: 14px;">${{place.address}}</p>
                        ${{rating}}
                        ${{priceLevel}}
                        ${{types}}
                        <div style="margin-top: 10px;">
                            <a href="https://www.google.com/maps/place/?q=place_id:${{place.place_id}}" 
                               target="_blank" 
                               style="color: #1a73e8; text-decoration: none; font-size: 14px;">
                                View on Google Maps →
                            </a>
                        </div>
                    </div>
                `;
            }}
        }})();
        </script>
        """.strip()
        
        return html_template
    
    def _prepare_places_for_javascript(self, places: List[Place]) -> str:
        """
        Prepare places data for JavaScript consumption.
        
        Args:
            places: List of places
            
        Returns:
            JSON string representation of places
        """
        import json
        
        places_data = []
        for place in places:
            place_data = {
                'name': place.name,
                'address': place.address,
                'coordinates': {
                    'latitude': place.coordinates.latitude,
                    'longitude': place.coordinates.longitude
                },
                'rating': place.rating,
                'price_level': place.price_level,
                'place_id': place.place_id,
                'types': place.types
            }
            places_data.append(place_data)
        
        return json.dumps(places_data)
    
    def _calculate_optimal_zoom_level(self, places: List[Place], center: Coordinates) -> int:
        """
        Calculate optimal zoom level based on the distribution of places.
        
        Args:
            places: List of places
            center: Center coordinates
            
        Returns:
            Optimal zoom level (1-20)
        """
        if not places:
            return 10  # Default zoom level
        
        if len(places) == 1:
            return 15  # Close zoom for single place
        
        # Calculate bounding box of all places
        latitudes = [place.coordinates.latitude for place in places]
        longitudes = [place.coordinates.longitude for place in places]
        
        min_lat, max_lat = min(latitudes), max(latitudes)
        min_lng, max_lng = min(longitudes), max(longitudes)
        
        # Calculate spans
        lat_span = max_lat - min_lat
        lng_span = max_lng - min_lng
        max_span = max(lat_span, lng_span)
        
        # Determine zoom level based on span
        # These values are empirically determined for good visual results
        if max_span > 10:
            return 4   # Continental view
        elif max_span > 5:
            return 6   # Country/large region view
        elif max_span > 2:
            return 8   # State/province view
        elif max_span > 1:
            return 10  # City view
        elif max_span > 0.5:
            return 12  # District view
        elif max_span > 0.1:
            return 14  # Neighborhood view
        elif max_span > 0.01:
            return 16  # Street view
        else:
            return 17  # Block view
    
    def _calculate_map_bounds(self, places: List[Place]) -> Dict[str, float]:
        """
        Calculate map bounds that encompass all places.
        
        Args:
            places: List of places
            
        Returns:
            Dictionary with north, south, east, west bounds
        """
        if not places:
            return {'north': 0, 'south': 0, 'east': 0, 'west': 0}
        
        latitudes = [place.coordinates.latitude for place in places]
        longitudes = [place.coordinates.longitude for place in places]
        
        # Add padding (roughly 10% of the span)
        lat_span = max(latitudes) - min(latitudes)
        lng_span = max(longitudes) - min(longitudes)
        
        lat_padding = max(lat_span * 0.1, 0.001)  # Minimum padding
        lng_padding = max(lng_span * 0.1, 0.001)
        
        return {
            'north': max(latitudes) + lat_padding,
            'south': min(latitudes) - lat_padding,
            'east': max(longitudes) + lng_padding,
            'west': min(longitudes) - lng_padding
        }
    
    def _generate_empty_map_embed(
        self, 
        center: Coordinates, 
        width: str = "100%", 
        height: str = "400px"
    ) -> str:
        """
        Generate HTML for empty map when no places are found.
        
        Args:
            center: Center coordinates
            width: Map width
            height: Map height
            
        Returns:
            HTML string for empty map
        """
        return f"""
        <div class="map-container" style="width: {width}; height: {height}; border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center; background-color: #f8f9fa; border: 2px dashed #dee2e6;">
            <div style="text-align: center; color: #6c757d; padding: 20px;">
                <div style="font-size: 48px; margin-bottom: 16px;">📍</div>
                <h3 style="margin: 0 0 8px 0; font-size: 18px; font-weight: 500;">No locations found</h3>
                <p style="margin: 0; font-size: 14px;">Try a different search query or location</p>
                <p style="margin: 8px 0 0 0; font-size: 12px; color: #adb5bd;">
                    Searched near: {center.latitude:.4f}, {center.longitude:.4f}
                </p>
            </div>
        </div>
        """.strip()
    
    def _generate_no_api_key_message(self) -> str:
        """
        Generate HTML message when API key is not configured.
        
        Returns:
            HTML string with API key error message
        """
        return """
        <div class="map-container" style="width: 100%; height: 400px; border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center; background-color: #fff3cd; border: 2px solid #ffeaa7;">
            <div style="text-align: center; color: #856404; padding: 20px;">
                <div style="font-size: 48px; margin-bottom: 16px;">⚠️</div>
                <h3 style="margin: 0 0 8px 0; font-size: 18px; font-weight: 500;">Google Maps API Key Required</h3>
                <p style="margin: 0; font-size: 14px;">Please configure GOOGLE_MAPS_API_KEY environment variable</p>
            </div>
        </div>
        """.strip()
    
    def generate_static_map_url(
        self,
        places: List[Place],
        center: Coordinates,
        width: int = 600,
        height: int = 400,
        zoom_level: Optional[int] = None
    ) -> str:
        """
        Generate URL for Google Static Maps API as fallback.
        
        Args:
            places: List of places to show as markers
            center: Center coordinates
            width: Map width in pixels
            height: Map height in pixels
            zoom_level: Optional zoom level
            
        Returns:
            URL for static map image
        """
        if not self.api_key:
            return ""
        
        if zoom_level is None:
            zoom_level = self._calculate_optimal_zoom_level(places, center)
        
        # Build markers parameter
        markers = []
        for i, place in enumerate(places[:10]):  # Limit to 10 markers for URL length
            marker = f"color:red|label:{chr(65+i)}|{place.coordinates.latitude},{place.coordinates.longitude}"
            markers.append(marker)
        
        # Build URL parameters
        params = {
            'center': f"{center.latitude},{center.longitude}",
            'zoom': str(zoom_level),
            'size': f"{width}x{height}",
            'maptype': 'roadmap',
            'key': self.api_key
        }
        
        if markers:
            params['markers'] = '|'.join(markers)
        
        base_url = "https://maps.googleapis.com/maps/api/staticmap"
        return f"{base_url}?{urlencode(params, safe='|')}"


# Convenience function for creating service instances
def create_map_embedding_service(api_key: Optional[str] = None) -> MapEmbeddingService:
    """
    Create a new MapEmbeddingService instance.
    
    Args:
        api_key: Optional Google Maps API key override
        
    Returns:
        Configured MapEmbeddingService instance
    """
    return MapEmbeddingService(api_key=api_key)