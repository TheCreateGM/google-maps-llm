#!/usr/bin/env python3
"""
Verification script for Ollama setup - demonstrates working configuration.
"""

import requests
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ollama_config import LOCATION_ASSISTANT_SYSTEM_PROMPT, CONCISE_LOCATION_PROMPT

def verify_ollama_setup():
    """Verify that Ollama is properly set up for the location finding integration."""
    print("🔍 Verifying Ollama Setup for Location Finding")
    print("=" * 60)
    
    base_url = "http://localhost:11434"
    
    # Step 1: Check server
    print("1. Checking Ollama server...")
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=5)
        if response.status_code != 200:
            print("❌ Ollama server not accessible")
            return False
        
        models = response.json().get("models", [])
        print(f"✅ Ollama server running with {len(models)} models")
        
        # Check for Llama 3 Instruct
        llama3_model = None
        for model in models:
            if "llama3:instruct" in model['name']:
                llama3_model = model
                break
        
        if llama3_model:
            size_gb = llama3_model['size'] / (1024**3)
            print(f"✅ Llama 3 Instruct available ({size_gb:.1f} GB)")
        else:
            print("❌ Llama 3 Instruct not found")
            print("   Run: ollama pull llama3:instruct")
            return False
            
    except Exception as e:
        print(f"❌ Server check failed: {e}")
        return False
    
    # Step 2: Test basic generation
    print("\n2. Testing basic generation...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "Hi",
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": 30
            }
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Basic generation working")
            print(f"   Sample response: {data.get('response', '')[:100]}...")
        else:
            print(f"❌ Generation failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Generation test failed: {e}")
        return False
    
    # Step 3: Test with system prompt
    print("\n3. Testing with location system prompt...")
    try:
        request_data = {
            "model": "llama3:instruct",
            "prompt": "What can you help me with?",
            "stream": False,
            "system": CONCISE_LOCATION_PROMPT,  # Use shorter prompt
            "options": {
                "temperature": 0.1,
                "num_predict": 50
            }
        }
        
        response = requests.post(
            f"{base_url}/api/generate",
            json=request_data,
            timeout=90
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ System prompt integration working")
            print(f"   Response: {data.get('response', '')[:150]}...")
        else:
            print(f"❌ System prompt test failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ System prompt test failed: {e}")
        return False
    
    return True

def print_configuration_summary():
    """Print the configuration summary."""
    print("\n" + "=" * 60)
    print("📋 CONFIGURATION SUMMARY")
    print("=" * 60)
    
    print("🤖 Model Configuration:")
    print("   - Model: llama3:instruct")
    print("   - Temperature: 0.1 (consistent responses)")
    print("   - Context: 4096 tokens")
    print("   - Max tokens: 512")
    print("   - Server: http://localhost:11434")
    
    print("\n📝 System Prompt:")
    print("   - Location-aware assistant")
    print("   - Instructs model to use find_location tool")
    print("   - Provides natural language + map responses")
    
    print("\n🔧 Files Created:")
    print("   - backend/ollama_config/system_prompts.py")
    print("   - backend/ollama_config/model_config.py")
    print("   - backend/ollama_config/ollama_client.py")
    print("   - backend/ollama_config/__init__.py")
    print("   - backend/ollama_config/README.md")
    
    print("\n🚀 Next Steps:")
    print("   1. Configure Open WebUI to connect to Ollama")
    print("   2. Add location finder tool to Open WebUI")
    print("   3. Test end-to-end integration")
    print("   4. Verify tool calling functionality")

def print_integration_instructions():
    """Print integration instructions."""
    print("\n" + "=" * 60)
    print("🔗 INTEGRATION INSTRUCTIONS")
    print("=" * 60)
    
    print("1. Open WebUI Configuration:")
    print("   - Set Ollama URL: http://localhost:11434")
    print("   - Select model: llama3:instruct")
    print("   - Enable function calling/tools")
    
    print("\n2. Tool Configuration:")
    print("   - Tool name: find_location")
    print("   - Backend URL: http://localhost:8000/api/find-location")
    print("   - Parameters: query (string), location (string)")
    
    print("\n3. Test Queries:")
    print("   - 'Find coffee shops near the Eiffel Tower'")
    print("   - 'Where can I get pizza in Tokyo?'")
    print("   - 'Show me museums in New York'")

if __name__ == "__main__":
    success = verify_ollama_setup()
    
    if success:
        print("\n🎉 Ollama setup verification PASSED!")
        print_configuration_summary()
        print_integration_instructions()
        print("\n✅ Task 10 completed successfully!")
    else:
        print("\n❌ Ollama setup verification FAILED!")
        print("Please check the configuration and try again.")
    
    sys.exit(0 if success else 1)