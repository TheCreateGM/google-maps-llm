#!/usr/bin/env python3
"""
Simple test for Ollama integration.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ollama_config import OllamaClient, LOCATION_ASSISTANT_SYSTEM_PROMPT

async def simple_test():
    """Simple test of Ollama functionality."""
    print("Testing Ollama integration...")
    
    async with OllamaClient() as client:
        # Test 1: Basic generation
        print("\n1. Testing basic generation...")
        response = await client.generate(
            prompt="Hello, can you help me find locations?",
            system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT
        )
        
        if "error" in response:
            print(f"❌ Error: {response['error']}")
            return False
        
        print("✅ Basic generation successful")
        print(f"Response: {response.get('response', '')[:200]}...")
        
        # Test 2: Location query
        print("\n2. Testing location query...")
        response = await client.generate(
            prompt="Find coffee shops near the Eiffel Tower",
            system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT
        )
        
        if "error" in response:
            print(f"❌ Error: {response['error']}")
            return False
        
        print("✅ Location query successful")
        print(f"Response: {response.get('response', '')[:200]}...")
        
        # Test 3: Different temperature
        print("\n3. Testing with different temperature...")
        config = {
            "model": "llama3:instruct",
            "temperature": 0.1,
            "top_p": 0.9,
            "num_ctx": 4096,
            "num_predict": 512,
            "repeat_penalty": 1.1,
        }
        
        response = await client.generate(
            prompt="What can you help me with?",
            system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT,
            model_config=config
        )
        
        if "error" in response:
            print(f"❌ Error: {response['error']}")
            return False
        
        print("✅ Temperature configuration successful")
        print(f"Response: {response.get('response', '')[:200]}...")
        
        return True

if __name__ == "__main__":
    success = asyncio.run(simple_test())
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n❌ Some tests failed!")
    sys.exit(0 if success else 1)