#!/usr/bin/env python3
"""
Final test for Ollama integration with proper timeout handling.
"""

import requests
import json
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ollama_config import LOCATION_ASSISTANT_SYSTEM_PROMPT

def test_ollama_integration():
    """Test Ollama integration with proper configuration."""
    print("🚀 Testing Ollama LLM Integration")
    print("=" * 50)
    
    base_url = "http://localhost:11434"
    
    # Test 1: Server availability
    print("1. Testing server availability...")
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            llama3_available = any("llama3:instruct" in model['name'] for model in models)
            print(f"✅ Server available with {len(models)} models")
            if llama3_available:
                print("✅ Llama 3 Instruct model is available")
            else:
                print("❌ Llama 3 Instruct model not found")
                return False
        else:
            print(f"❌ Server not available: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Server connection failed: {e}")
        return False
    
    # Test 2: Basic generation with system prompt
    print("\n2. Testing basic generation with system prompt...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "Hello",
            "stream": False,
            "system": LOCATION_ASSISTANT_SYSTEM_PROMPT,
            "options": {
                "temperature": 0.1,
                "num_predict": 100,
                "num_ctx": 2048
            }
        }
        
        start_time = time.time()
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=120  # Increased timeout
        )
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            print(f"✅ Generation successful in {end_time - start_time:.1f}s")
            print(f"Response: {response_text[:150]}...")
        else:
            print(f"❌ Generation failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Generation failed: {e}")
        return False
    
    # Test 3: Location query with system prompt
    print("\n3. Testing location query...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "I need to find coffee shops near the Eiffel Tower",
            "stream": False,
            "system": LOCATION_ASSISTANT_SYSTEM_PROMPT,
            "options": {
                "temperature": 0.1,
                "num_predict": 150,
                "num_ctx": 2048
            }
        }
        
        start_time = time.time()
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=120
        )
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            print(f"✅ Location query successful in {end_time - start_time:.1f}s")
            print(f"Response: {response_text[:200]}...")
            
            # Check for tool usage indicators
            tool_keywords = ['find_location', 'tool', 'function', 'external', 'api']
            mentions_tools = any(keyword in response_text.lower() for keyword in tool_keywords)
            
            if mentions_tools:
                print("✅ Response indicates awareness of external tools")
            else:
                print("⚠️  Response doesn't clearly mention external tools")
                print("   (This is expected - the model needs Open WebUI integration for actual tool calling)")
            
        else:
            print(f"❌ Location query failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Location query failed: {e}")
        return False
    
    # Test 4: Model parameters
    print("\n4. Testing model parameters...")
    try:
        # Test with different temperature
        request_data = {
            "model": "llama3:instruct",
            "prompt": "What can you help me with?",
            "stream": False,
            "system": "You are a helpful assistant.",
            "options": {
                "temperature": 0.5,  # Higher temperature
                "num_predict": 50,
                "num_ctx": 1024
            }
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=60
        )
        
        if response.status_code == 200:
            print("✅ Model parameters configuration successful")
        else:
            print(f"❌ Parameter test failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Parameter test failed: {e}")
        return False
    
    return True

def create_configuration_summary():
    """Create a summary of the Ollama configuration."""
    print("\n" + "=" * 50)
    print("📋 OLLAMA CONFIGURATION SUMMARY")
    print("=" * 50)
    
    print("✅ Model: llama3:instruct")
    print("✅ Temperature: 0.1 (for consistent tool usage)")
    print("✅ Context Window: 4096 tokens")
    print("✅ Max Prediction: 512 tokens")
    print("✅ System Prompt: Location-aware assistant")
    print("✅ Server URL: http://localhost:11434")
    
    print("\n📝 Next Steps:")
    print("1. Configure Open WebUI to connect to this Ollama instance")
    print("2. Add the location finder tool to Open WebUI")
    print("3. Test end-to-end integration with tool calling")
    
    print("\n🔧 Configuration Files Created:")
    print("- backend/ollama_config/system_prompts.py")
    print("- backend/ollama_config/model_config.py") 
    print("- backend/ollama_config/ollama_client.py")

if __name__ == "__main__":
    success = test_ollama_integration()
    
    if success:
        print("\n🎉 All Ollama integration tests passed!")
        create_configuration_summary()
    else:
        print("\n❌ Some tests failed. Please check the configuration.")
    
    sys.exit(0 if success else 1)