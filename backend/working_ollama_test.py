#!/usr/bin/env python3
"""
Working test for Ollama using requests.
"""

import requests
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ollama_config import LOCATION_ASSISTANT_SYSTEM_PROMPT

def test_ollama_with_requests():
    """Test Ollama using requests library."""
    print("Testing Ollama with requests...")
    
    base_url = "http://localhost:11434"
    
    # Test 1: Health check
    print("1. Testing health check...")
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print(f"✅ Health check successful. {len(models)} models available.")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check exception: {e}")
        return False
    
    # Test 2: Basic generation
    print("\n2. Testing basic generation...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "Hello, can you help me find locations?",
            "stream": False,
            "system": LOCATION_ASSISTANT_SYSTEM_PROMPT,
            "options": {
                "temperature": 0.1,
                "num_ctx": 4096,
                "num_predict": 200
            }
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            print(f"✅ Generation successful!")
            print(f"Response: {response_text[:300]}...")
            
            # Check if response mentions tools or location finding
            if any(keyword in response_text.lower() for keyword in ['tool', 'find', 'location', 'search']):
                print("✅ Response indicates tool usage awareness")
            else:
                print("⚠️  Response doesn't clearly indicate tool usage")
            
        else:
            print(f"❌ Generation failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Generation exception: {e}")
        return False
    
    # Test 3: Location-specific query
    print("\n3. Testing location query...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "Find coffee shops near the Eiffel Tower",
            "stream": False,
            "system": LOCATION_ASSISTANT_SYSTEM_PROMPT,
            "options": {
                "temperature": 0.1,
                "num_ctx": 4096,
                "num_predict": 300
            }
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            print(f"✅ Location query successful!")
            print(f"Response: {response_text[:300]}...")
            
            # Check for tool usage indicators
            tool_indicators = ['find_location', 'tool', 'function', 'api', 'search']
            if any(indicator in response_text.lower() for indicator in tool_indicators):
                print("✅ Response suggests tool usage")
            else:
                print("⚠️  Response doesn't suggest tool usage")
            
        else:
            print(f"❌ Location query failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Location query exception: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = test_ollama_with_requests()
    if success:
        print("\n🎉 All tests passed! Ollama integration is working.")
    else:
        print("\n❌ Some tests failed.")
    sys.exit(0 if success else 1)