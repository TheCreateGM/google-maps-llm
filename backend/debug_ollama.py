#!/usr/bin/env python3
"""
Debug Ollama connection issues.
"""

import asyncio
import httpx
import json

async def test_direct_connection():
    """Test direct connection to Ollama."""
    print("Testing direct connection to Ollama...")
    
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            # Test health check
            print("1. Testing health check...")
            response = await client.get("http://localhost:11434/api/tags")
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Models available: {len(data.get('models', []))}")
            
            # Test generation
            print("\n2. Testing generation...")
            request_data = {
                "model": "llama3:instruct",
                "prompt": "Hello, can you help me find locations?",
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": 4096,
                    "num_predict": 100
                }
            }
            
            response = await client.post(
                "http://localhost:11434/api/generate",
                json=request_data
            )
            
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data.get('response', '')[:200]}...")
                print("✅ Direct connection successful!")
                return True
            else:
                print(f"❌ Error: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_direct_connection())
    print(f"\nResult: {'Success' if success else 'Failed'}")