# Ollama LLM Integration Configuration

This directory contains the configuration and client code for integrating with Ollama LLM server for location finding capabilities.

## Overview

The Ollama integration provides:
- **Model**: Llama 3 Instruct 8B for function calling capabilities
- **System Prompts**: Optimized prompts for location-aware assistance
- **Client Library**: Async client for interacting with Ollama API
- **Configuration**: Model parameters optimized for consistent tool usage

## Files

- `system_prompts.py` - System prompts for location assistance
- `model_config.py` - Model parameters and configuration
- `ollama_client.py` - Async client for Ollama API
- `__init__.py` - Module exports

## Configuration

### Model Settings
- **Model**: `llama3:instruct`
- **Temperature**: 0.1 (for consistent tool usage)
- **Context Window**: 4096 tokens
- **Max Prediction**: 512 tokens
- **Top P**: 0.9
- **Repeat Penalty**: 1.1

### System Prompt
The system prompt instructs the model to:
1. Use external tools for location queries
2. Call `find_location` function with appropriate parameters
3. Provide natural language responses with embedded maps
4. Ask for clarification when queries are ambiguous

## Usage

### Basic Usage
```python
from ollama_config import OllamaClient, LOCATION_ASSISTANT_SYSTEM_PROMPT

async with OllamaClient() as client:
    response = await client.generate(
        prompt="Find coffee shops near the Eiffel Tower",
        system_prompt=LOCATION_ASSISTANT_SYSTEM_PROMPT
    )
    print(response['response'])
```

### Testing Connection
```python
from ollama_config import test_ollama_connection

is_connected = await test_ollama_connection()
```

## Integration with Open WebUI

1. **Ollama Server**: Ensure Ollama is running on `http://localhost:11434`
2. **Model**: Pull the `llama3:instruct` model
3. **Open WebUI**: Configure to connect to the Ollama instance
4. **Tool Integration**: Add the location finder tool to Open WebUI

## Performance Notes

- The Llama 3 Instruct 8B model may take 10-30 seconds to respond
- Consider using smaller models (like `llama3.2:latest`) for faster responses during development
- The model performs better with shorter, focused prompts

## Testing

Run the test scripts to verify the integration:

```bash
# Basic functionality test
python final_ollama_test.py

# Simple connection test  
python simple_ollama_test.py

# Debug connection issues
python debug_ollama.py
```

## Troubleshooting

### Common Issues

1. **Connection Timeout**: The model may be slow to respond. Increase timeout values.
2. **Model Not Found**: Ensure `llama3:instruct` is pulled with `ollama pull llama3:instruct`
3. **Server Not Running**: Start Ollama with `ollama serve`

### Performance Optimization

1. Use smaller context windows for faster responses
2. Limit `num_predict` to reduce generation time
3. Consider using quantized models for better performance
4. Ensure sufficient system resources (RAM/GPU)

## Next Steps

1. Configure Open WebUI to use this Ollama instance
2. Add the backend location finder tool to Open WebUI
3. Test end-to-end integration with actual tool calling
4. Optimize prompts based on real usage patterns