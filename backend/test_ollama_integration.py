#!/usr/bin/env python3
"""
Test script for Ollama LLM integration with location finding capabilities.
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from ollama_config import (
    OllamaClient, 
    test_ollama_connection, 
    test_location_query,
    LOCATION_ASSISTANT_SYSTEM_PROMPT,
    FUNCTION_CALLING_CONFIG,
    DEFAULT_MODEL_CONFIG
)

async def test_ollama_server():
    """Test if Ollama server is running and accessible."""
    print("🔍 Testing Ollama server connection...")
    
    is_connected = await test_ollama_connection()
    if is_connected:
        print("✅ Ollama server is running and accessible")
        return True
    else:
        print("❌ Ollama server is not accessible")
        return False

async def test_model_availability():
    """Test if the required model is available."""
    print("\n🔍 Checking available models...")
    
    async with OllamaClient() as client:
        models = await client.list_models()
        
        print(f"Available models: {len(models)}")
        for model in models:
            print(f"  - {model['name']} ({model['size']} bytes)")
        
        # Check if Llama 3 Instruct is available
        llama3_available = any("llama3:instruct" in model['name'] for model in models)
        
        if llama3_available:
            print("✅ Llama 3 Instruct model is available")
            return True
        else:
            print("❌ Llama 3 Instruct model is not available")
            return False

async def test_basic_generation():
    """Test basic text generation."""
    print("\n🔍 Testing basic text generation...")
    
    test_prompt = "Hello, can you help me find locations?"
    
    async with OllamaClient() as client:
        response = await client.generate(
            prompt=test_prompt,
            system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT
        )
        
        if "error" in response:
            print(f"❌ Generation failed: {response['error']}")
            return False
        
        print("✅ Basic generation successful")
        print(f"Response: {response.get('response', 'No response')[:200]}...")
        return True

async def test_location_queries():
    """Test location-specific queries."""
    print("\n🔍 Testing location queries...")
    
    test_queries = [
        "Find coffee shops near the Eiffel Tower",
        "Where can I get pizza in Tokyo?",
        "Show me museums in New York",
        "I need a gas station near me"
    ]
    
    success_count = 0
    
    for query in test_queries:
        print(f"\nTesting query: '{query}'")
        
        response = await test_location_query(query)
        
        if "error" in response:
            print(f"❌ Query failed: {response['error']}")
        else:
            print("✅ Query successful")
            response_text = response.get('response', '')
            
            # Check if response mentions using tools or finding locations
            if any(keyword in response_text.lower() for keyword in ['tool', 'find', 'location', 'search']):
                print("✅ Response indicates tool usage awareness")
                success_count += 1
            else:
                print("⚠️  Response doesn't clearly indicate tool usage")
            
            print(f"Response preview: {response_text[:150]}...")
    
    print(f"\n📊 Location query test results: {success_count}/{len(test_queries)} successful")
    return success_count > 0

async def test_function_calling_format():
    """Test function calling format compatibility."""
    print("\n🔍 Testing function calling format...")
    
    # Test with chat format that includes tools
    messages = [
        {
            "role": "system",
            "content": LOCATION_ASSISTANT_SYSTEM_PROMPT
        },
        {
            "role": "user", 
            "content": "Find restaurants near Times Square"
        }
    ]
    
    async with OllamaClient() as client:
        response = await client.chat(
            messages=messages,
            tools=FUNCTION_CALLING_CONFIG["tools"]
        )
        
        if "error" in response:
            print(f"❌ Function calling test failed: {response['error']}")
            return False
        
        print("✅ Function calling format test successful")
        
        # Check if response includes tool calls or mentions
        message = response.get('message', {})
        content = message.get('content', '')
        tool_calls = message.get('tool_calls', [])
        
        print(f"Response content preview: {content[:150]}...")
        if tool_calls:
            print(f"Tool calls detected: {len(tool_calls)}")
            for call in tool_calls:
                print(f"  - Function: {call.get('function', {}).get('name', 'unknown')}")
        
        return True

async def test_model_parameters():
    """Test model parameter configuration."""
    print("\n🔍 Testing model parameters...")
    
    # Test with different temperature settings
    test_prompt = "Find coffee shops in Paris"
    
    configs_to_test = [
        {"temperature": 0.1, "name": "Low temperature (consistent)"},
        {"temperature": 0.5, "name": "Medium temperature"},
    ]
    
    success_count = 0
    
    async with OllamaClient() as client:
        for config_info in configs_to_test:
            config = DEFAULT_MODEL_CONFIG.copy()
            config["temperature"] = config_info["temperature"]
            
            print(f"\nTesting {config_info['name']} (temp={config['temperature']})")
            
            response = await client.generate(
                prompt=test_prompt,
                model_config=config
            )
            
            if "error" not in response:
                print("✅ Parameter configuration successful")
                success_count += 1
            else:
                print(f"❌ Parameter test failed: {response['error']}")
    
    print(f"\n📊 Parameter test results: {success_count}/{len(configs_to_test)} successful")
    return success_count > 0

async def run_all_tests():
    """Run all Ollama integration tests."""
    print("🚀 Starting Ollama LLM Integration Tests")
    print("=" * 50)
    
    tests = [
        ("Server Connection", test_ollama_server),
        ("Model Availability", test_model_availability),
        ("Basic Generation", test_basic_generation),
        ("Location Queries", test_location_queries),
        ("Function Calling Format", test_function_calling_format),
        ("Model Parameters", test_model_parameters),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n📊 Overall Results: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! Ollama integration is ready.")
        return True
    else:
        print("⚠️  Some tests failed. Please check the configuration.")
        return False

if __name__ == "__main__":
    # Run the tests
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)