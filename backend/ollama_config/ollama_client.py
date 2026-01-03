"""
Ollama client for LLM integration with location finding capabilities.
"""

import httpx
import json
import asyncio
from typing import Dict, Any, Optional, List
from .model_config import DEFAULT_MODEL_CONFIG, create_ollama_request, FUNCTION_CALLING_CONFIG
from .system_prompts import LOCATION_ASSISTANT_SYSTEM_PROMPT

class OllamaClient:
    """Client for interacting with Ollama server."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(60.0))
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def health_check(self) -> bool:
        """Check if Ollama server is running."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False
    
    async def list_models(self) -> List[Dict[str, Any]]:
        """List available models."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                return data.get("models", [])
            return []
        except Exception:
            return []
    
    async def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        model_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate response from Ollama model."""
        if model_config is None:
            model_config = DEFAULT_MODEL_CONFIG
        
        # Create request data in the format Ollama expects
        request_data = {
            "model": model_config["model"],
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": model_config["temperature"],
                "top_p": model_config.get("top_p", 0.9),
                "num_ctx": model_config.get("num_ctx", 4096),
                "num_predict": model_config.get("num_predict", 512),
                "repeat_penalty": model_config.get("repeat_penalty", 1.1),
            }
        }
        
        # Add system prompt if provided
        if system_prompt:
            request_data["system"] = system_prompt
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json=request_data
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"Ollama API error: {response.status_code}",
                    "response": response.text
                }
        except Exception as e:
            return {
                "error": f"Connection error: {str(e)}"
            }
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model_config: Optional[Dict[str, Any]] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Chat with model using conversation format."""
        if model_config is None:
            model_config = DEFAULT_MODEL_CONFIG
        
        request_data = {
            "model": model_config["model"],
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": model_config["temperature"],
                "top_p": model_config.get("top_p", 0.9),
                "num_ctx": model_config.get("num_ctx", 4096),
                "num_predict": model_config.get("num_predict", 512),
                "repeat_penalty": model_config.get("repeat_penalty", 1.1),
            }
        }
        
        # Note: Ollama may not support tools in chat format yet
        # This is for future compatibility
        if tools:
            request_data["tools"] = tools
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=request_data
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"Ollama API error: {response.status_code}",
                    "response": response.text
                }
        except Exception as e:
            return {
                "error": f"Connection error: {str(e)}"
            }

# Convenience functions
async def test_ollama_connection() -> bool:
    """Test connection to Ollama server."""
    async with OllamaClient() as client:
        return await client.health_check()

async def test_location_query(query: str) -> Dict[str, Any]:
    """Test a location query with the configured model."""
    async with OllamaClient() as client:
        return await client.generate(
            prompt=query,
            system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT
        )