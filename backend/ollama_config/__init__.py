"""
Ollama configuration and client for LLM integration.
"""

from .ollama_client import OllamaClient, test_ollama_connection, test_location_query
from .model_config import (
    DEFAULT_MODEL_CONFIG,
    LLAMA3_CONFIG,
    MISTRAL_CONFIG,
    MIXTRAL_CONFIG,
    get_model_config,
    create_ollama_request,
    FUNCTION_CALLING_CONFIG
)
from .system_prompts import (
    LOCATION_ASSISTANT_SYSTEM_PROMPT,
    CONCISE_LOCATION_PROMPT,
    FUNCTION_CALLING_PROMPT
)

__all__ = [
    "OllamaClient",
    "test_ollama_connection",
    "test_location_query",
    "DEFAULT_MODEL_CONFIG",
    "LLAMA3_CONFIG",
    "MISTRAL_CONFIG", 
    "MIXTRAL_CONFIG",
    "get_model_config",
    "create_ollama_request",
    "FUNCTION_CALLING_CONFIG",
    "LOCATION_ASSISTANT_SYSTEM_PROMPT",
    "CONCISE_LOCATION_PROMPT",
    "FUNCTION_CALLING_PROMPT"
]