"""
Ollama model configuration for optimal function calling and location assistance.
"""

from typing import Dict, Any
import json

# Model configuration for Llama 3 Instruct
LLAMA3_CONFIG = {
    "model": "llama3:instruct",
    "temperature": 0.1,  # Low temperature for consistent tool usage
    "top_p": 0.9,
    "top_k": 40,
    "num_ctx": 4096,  # Context window
    "num_predict": 512,  # Max tokens to generate
    "repeat_penalty": 1.1,
    "seed": -1,  # Random seed (-1 for random)
    "stop": ["<|eot_id|>"],  # Stop tokens for Llama 3
}

# Alternative model configurations
MISTRAL_CONFIG = {
    "model": "mistral:7b-instruct",
    "temperature": 0.1,
    "top_p": 0.9,
    "num_ctx": 4096,
    "num_predict": 512,
    "repeat_penalty": 1.1,
}

MIXTRAL_CONFIG = {
    "model": "mixtral:8x7b-instruct",
    "temperature": 0.1,
    "top_p": 0.9,
    "num_ctx": 4096,
    "num_predict": 512,
    "repeat_penalty": 1.1,
}

# Default configuration
DEFAULT_MODEL_CONFIG = LLAMA3_CONFIG

def get_model_config(model_name: str = "llama3") -> Dict[str, Any]:
    """Get configuration for specified model."""
    configs = {
        "llama3": LLAMA3_CONFIG,
        "mistral": MISTRAL_CONFIG,
        "mixtral": MIXTRAL_CONFIG,
    }
    return configs.get(model_name, DEFAULT_MODEL_CONFIG)

def create_ollama_request(prompt: str, system_prompt: str = None, model_config: Dict[str, Any] = None) -> Dict[str, Any]:
    """Create a properly formatted Ollama API request."""
    if model_config is None:
        model_config = DEFAULT_MODEL_CONFIG
    
    request = {
        "model": model_config["model"],
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": model_config["temperature"],
            "top_p": model_config["top_p"],
            "num_ctx": model_config["num_ctx"],
            "num_predict": model_config["num_predict"],
            "repeat_penalty": model_config["repeat_penalty"],
        }
    }
    
    if system_prompt:
        request["system"] = system_prompt
    
    if "stop" in model_config:
        request["options"]["stop"] = model_config["stop"]
    
    return request

# Function calling configuration for Open WebUI
FUNCTION_CALLING_CONFIG = {
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "find_location",
                "description": "Find locations and places based on user queries with Google Maps integration",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "What to search for (e.g., 'coffee shops', 'restaurants', 'museums')"
                        },
                        "location": {
                            "type": "string",
                            "description": "Where to search (e.g., 'Eiffel Tower', 'Tokyo', 'New York', 'near me')"
                        }
                    },
                    "required": ["query", "location"]
                }
            }
        }
    ]
}