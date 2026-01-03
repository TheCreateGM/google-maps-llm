#!/usr/bin/env python3
"""
Example usage script for the location finder tool.

This script demonstrates how to use the location finder tool programmatically,
both for testing and as a reference for integration with other systems.
"""

import asyncio
import json
import httpx
from typing import Dict, Any, Optional

from auth_config import AuthConfig


class LocationFinderExample:
    """Example usage of the location finder tool."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the example client.
        
        Args:
            base_url: Base URL of the backend API service
        """
        self.base_url = base_url.rstrip('/')
        self.auth_config = AuthConfig()
    
    async def find_location(
        self, 
        query: str, 
        location: str, 
        max_results: int = 5
    ) -> Optional[Dict[str, Any]]:
        """
        Find locations using the API.
        
        Args:
            query: What to search for
            location: Where to search
            max_results: Maximum number of results
            
        Returns:
            API response or None if failed
        """
        try:
            headers = self.auth_config.get_request_headers()
            
            request_data = {
                "query": query,
                "location": location,
                "max_results": max_results
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/find-location",
                    json=request_data,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"API Error: {response.status_code} - {response.text}")
                    return None
        
        except Exception as e:
            print(f"Request failed: {e}")
            return None
    
    def format_results(self, response: Dict[str, Any]) -> str:
        """
        Format API response for display.
        
        Args:
            response: API response data
            
        Returns:
            Formatted string representation
        """
        if not response or "places" not in response:
            return "No results found"
        
        places = response["places"]
        metadata = response.get("query_metadata", {})
        
        output = []
        output.append(f"Found {len(places)} places")
        output.append(f"Search: {metadata.get('search_query', 'N/A')} near {metadata.get('search_location', 'N/A')}")
        output.append("-" * 50)
        
        for i, place in enumerate(places, 1):
            output.append(f"{i}. {place['name']}")
            output.append(f"   Address: {place['address']}")
            output.append(f"   Coordinates: {place['coordinates']['latitude']:.4f}, {place['coordinates']['longitude']:.4f}")
            
            if place.get('rating'):
                output.append(f"   Rating: {place['rating']}/5.0")
            
            if place.get('price_level') is not None:
                price_symbols = ["Free", "$", "$$", "$$$", "$$$$"]
                price_level = min(place['price_level'], len(price_symbols) - 1)
                output.append(f"   Price Level: {price_symbols[price_level]}")
            
            if place.get('types'):
                output.append(f"   Types: {', '.join(place['types'][:3])}")
            
            output.append("")
        
        # Add map information
        if response.get("map_embed_html"):
            output.append("📍 Interactive map available in HTML response")
        
        return "\n".join(output)
    
    async def run_examples(self) -> None:
        """Run a series of example queries."""
        examples = [
            {
                "description": "Find coffee shops near a famous landmark",
                "query": "coffee shops",
                "location": "Eiffel Tower, Paris",
                "max_results": 3
            },
            {
                "description": "Find Italian restaurants in a city",
                "query": "Italian restaurants",
                "location": "Rome, Italy",
                "max_results": 5
            },
            {
                "description": "Find gas stations in a specific area",
                "query": "gas stations",
                "location": "downtown Los Angeles",
                "max_results": 3
            },
            {
                "description": "Find hotels with good ratings",
                "query": "hotels",
                "location": "Tokyo, Japan",
                "max_results": 4
            }
        ]
        
        print("Location Finder Tool - Example Usage")
        print("=" * 50)
        print(f"API Base URL: {self.base_url}")
        print()
        
        for i, example in enumerate(examples, 1):
            print(f"Example {i}: {example['description']}")
            print("-" * 30)
            print(f"Query: '{example['query']}'")
            print(f"Location: '{example['location']}'")
            print(f"Max Results: {example['max_results']}")
            print()
            
            # Make the API call
            response = await self.find_location(
                query=example["query"],
                location=example["location"],
                max_results=example["max_results"]
            )
            
            if response:
                formatted_results = self.format_results(response)
                print("Results:")
                print(formatted_results)
            else:
                print("❌ Failed to get results")
            
            print("\n" + "=" * 50 + "\n")
    
    async def interactive_mode(self) -> None:
        """Run in interactive mode for custom queries."""
        print("Location Finder Tool - Interactive Mode")
        print("=" * 40)
        print("Enter your location queries (or 'quit' to exit)")
        print()
        
        while True:
            try:
                query = input("What are you looking for? ").strip()
                if query.lower() in ['quit', 'exit', 'q']:
                    break
                
                if not query:
                    continue
                
                location = input("Where should I search? ").strip()
                if not location:
                    continue
                
                max_results_input = input("Max results (default 5): ").strip()
                try:
                    max_results = int(max_results_input) if max_results_input else 5
                    max_results = max(1, min(max_results, 20))  # Clamp to valid range
                except ValueError:
                    max_results = 5
                
                print("\nSearching...")
                response = await self.find_location(query, location, max_results)
                
                if response:
                    formatted_results = self.format_results(response)
                    print("\n" + formatted_results)
                else:
                    print("❌ Failed to get results")
                
                print("\n" + "-" * 40 + "\n")
            
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    async def test_api_health(self) -> bool:
        """
        Test if the API is healthy and accessible.
        
        Returns:
            True if API is healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/health")
                
                if response.status_code == 200:
                    health_data = response.json()
                    print(f"✅ API is healthy: {health_data.get('status', 'unknown')}")
                    return True
                else:
                    print(f"❌ API health check failed: {response.status_code}")
                    return False
        
        except Exception as e:
            print(f"❌ Cannot connect to API: {e}")
            return False


async def main():
    """Main function for example script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Location finder tool example usage")
    parser.add_argument("--base-url", default="http://localhost:8000",
                       help="Backend API base URL")
    parser.add_argument("--mode", choices=["examples", "interactive", "health"],
                       default="examples", help="Run mode")
    parser.add_argument("--query", help="Search query for single request")
    parser.add_argument("--location", help="Search location for single request")
    parser.add_argument("--max-results", type=int, default=5,
                       help="Maximum results for single request")
    
    args = parser.parse_args()
    
    # Create example client
    client = LocationFinderExample(base_url=args.base_url)
    
    if args.mode == "health":
        # Test API health
        is_healthy = await client.test_api_health()
        if not is_healthy:
            print("\nMake sure the backend API is running:")
            print(f"  python -m uvicorn app.main:app --host 0.0.0.0 --port 8000")
            return
    
    elif args.mode == "examples":
        # Test API health first
        is_healthy = await client.test_api_health()
        if not is_healthy:
            print("API is not accessible. Please start the backend service first.")
            return
        
        # Run example queries
        await client.run_examples()
    
    elif args.mode == "interactive":
        # Test API health first
        is_healthy = await client.test_api_health()
        if not is_healthy:
            print("API is not accessible. Please start the backend service first.")
            return
        
        # Run interactive mode
        await client.interactive_mode()
    
    # Handle single query mode
    if args.query and args.location:
        print(f"Single Query Mode")
        print(f"Query: {args.query}")
        print(f"Location: {args.location}")
        print(f"Max Results: {args.max_results}")
        print()
        
        response = await client.find_location(
            query=args.query,
            location=args.location,
            max_results=args.max_results
        )
        
        if response:
            formatted_results = client.format_results(response)
            print(formatted_results)
        else:
            print("❌ Failed to get results")


if __name__ == "__main__":
    asyncio.run(main())