# Open WebUI Tool Configuration

This directory contains the configuration files and utilities for integrating the LLM Maps Integration API with Open WebUI as a callable tool.

## Overview

The location finder tool enables Large Language Models (LLMs) running in Open WebUI to search for locations and places using Google Maps APIs. The tool provides structured responses with place information and embedded maps for visualization.

## Files

### Core Configuration Files

- **`location_finder_tool.json`** - Complete tool definition with function schema, API configuration, and usage examples
- **`tool_config.py`** - Python configuration manager for tool setup and validation
- **`auth_config.py`** - Authentication configuration manager for API access
- **`test_tool_integration.py`** - Comprehensive test suite for tool integration

### Generated Files

- **`openwebui_location_finder.json`** - Generated Open WebUI-specific tool configuration
- **`auth_config.json`** - Authentication configuration (created when needed)
- **`test_results.json`** - Test results from integration testing

## Quick Start

### 1. Validate Tool Configuration

```bash
cd backend/openwebui_tools
python tool_config.py --validate
```

### 2. Generate Open WebUI Tool File

```bash
python tool_config.py --generate --base-url http://localhost:8000
```

### 3. Set Up Authentication (Optional)

For no authentication (local development):
```bash
python auth_config.py --create none
```

For API key authentication:
```bash
python auth_config.py --create api_key --api-key your-api-key-here
```

### 4. Test Integration

```bash
# Test all components
python test_tool_integration.py --base-url http://localhost:8000

# Test specific component
python test_tool_integration.py --test function --base-url http://localhost:8000
```

## Open WebUI Integration

### Method 1: Manual Tool Registration

1. Generate the Open WebUI tool file:
   ```bash
   python tool_config.py --generate
   ```

2. Copy the generated `openwebui_location_finder.json` content

3. In Open WebUI:
   - Go to Admin Panel → Tools
   - Click "Add Tool"
   - Paste the JSON configuration
   - Enable the tool

### Method 2: Tool Discovery (if supported)

1. Ensure your backend API is running on `http://localhost:8000`

2. In Open WebUI settings, add the tool discovery endpoint:
   ```
   http://localhost:8000/openwebui_tools/location_finder_tool.json
   ```

3. Open WebUI will automatically discover and register the tool

## Tool Usage in Open WebUI

Once configured, users can interact with the tool through natural language:

### Example Conversations

**User:** "Find me coffee shops near the Eiffel Tower"

**LLM Response:** The LLM will automatically call the location finder tool and respond with:
- A list of coffee shops with names, addresses, and ratings
- An embedded Google Map showing the locations
- Natural language description of the results

**User:** "Show me Italian restaurants in Rome"

**LLM Response:** The tool will search for Italian restaurants in Rome and provide:
- Restaurant details with ratings and price levels
- Interactive map with restaurant locations marked
- Contextual information about the search results

## Configuration Options

### Tool Definition (`location_finder_tool.json`)

Key configuration sections:

```json
{
  "name": "location_finder",
  "description": "Find locations and places using Google Maps APIs",
  "function": {
    "name": "find_location",
    "parameters": {
      "query": "What to search for",
      "location": "Where to search",
      "max_results": "Number of results (1-20)"
    }
  },
  "api": {
    "base_url": "http://localhost:8000",
    "endpoint": "/api/find-location",
    "method": "POST"
  }
}
```

### Authentication Configuration

The tool supports multiple authentication methods:

- **None** (default for local development)
- **API Key** (X-API-Key header)
- **Bearer Token** (Authorization header)
- **Custom Headers** (flexible authentication)

### Environment Variables

Set these environment variables for proper operation:

```bash
# Required for Google Maps integration
GOOGLE_MAPS_API_KEY=your_google_maps_api_key

# Optional for authentication
API_KEY=your_api_key_if_needed
BEARER_TOKEN=your_bearer_token_if_needed
```

## Testing and Validation

### Comprehensive Test Suite

The test suite validates:

1. **API Connectivity** - Backend service availability
2. **Tool Configuration** - JSON schema validation
3. **Function Schema** - Open WebUI compatibility
4. **Function Calling** - Actual API requests
5. **Error Handling** - Invalid request handling
6. **Tool File Generation** - Open WebUI file creation

### Running Tests

```bash
# Run all tests
python test_tool_integration.py

# Run specific test
python test_tool_integration.py --test connectivity

# Save test results
python test_tool_integration.py --save-results test_results.json
```

### Test Results Interpretation

- **Passed**: All tests successful, tool ready for use
- **Failed**: Issues found, check error messages
- **Warnings**: Non-critical issues, tool may still work

## Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Ensure backend service is running on correct port
   - Check firewall settings
   - Verify base URL configuration

2. **Tool Not Discovered**
   - Validate JSON syntax in tool definition
   - Check Open WebUI tool discovery settings
   - Verify API endpoint accessibility

3. **Function Calls Fail**
   - Check authentication configuration
   - Verify Google Maps API key is set
   - Review API request/response logs

4. **Invalid Responses**
   - Validate response schema matches expectations
   - Check for API rate limiting
   - Review error handling configuration

### Debug Mode

Enable debug logging for detailed troubleshooting:

```bash
export LOG_LEVEL=DEBUG
python test_tool_integration.py --test function
```

### Validation Commands

```bash
# Validate tool configuration
python tool_config.py --validate

# Validate authentication setup
python auth_config.py --validate

# Test API connectivity
curl -X GET http://localhost:8000/health

# Test function calling
curl -X POST http://localhost:8000/api/find-location \
  -H "Content-Type: application/json" \
  -d '{"query": "coffee shops", "location": "Paris", "max_results": 3}'
```

## Advanced Configuration

### Custom Base URL

For non-standard deployments:

```bash
python tool_config.py --generate --base-url https://your-api-domain.com
```

### Production Deployment

1. Update authentication to use API keys or tokens
2. Configure HTTPS endpoints
3. Set appropriate CORS headers
4. Enable rate limiting
5. Set up monitoring and logging

### Multiple Environment Support

Create environment-specific configurations:

```bash
# Development
python tool_config.py --generate --base-url http://localhost:8000

# Staging  
python tool_config.py --generate --base-url https://staging-api.example.com

# Production
python tool_config.py --generate --base-url https://api.example.com
```

## Support and Documentation

- **API Documentation**: Available at `http://localhost:8000/docs`
- **Health Check**: `http://localhost:8000/health`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

For additional support, check the main project README and API documentation.