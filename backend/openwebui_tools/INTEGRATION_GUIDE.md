# Open WebUI Integration Guide

## Generated Configuration

This guide was generated automatically for your Open WebUI tool integration.

### Configuration Summary

- **Tool Name**: location_finder
- **API Base URL**: http://localhost:8000
- **Authentication**: Configured (see auth_config.json)
- **Generated Files**: 
  - openwebui_location_finder.json (main tool configuration)
  - auth_config.json (authentication settings)

### Integration Steps

#### Method 1: Manual Tool Registration

1. **Copy Tool Configuration**
   ```bash
   cat openwebui_location_finder.json
   ```

2. **Add to Open WebUI**
   - Open Open WebUI admin panel
   - Navigate to Tools section
   - Click "Add Tool" or "Import Tool"
   - Paste the JSON configuration
   - Enable the tool

3. **Test Integration**
   - Start a new conversation
   - Ask: "Find coffee shops near the Eiffel Tower"
   - The LLM should automatically use the location finder tool

#### Method 2: API Integration (if supported)

1. **Configure Tool Discovery**
   - In Open WebUI settings, add tool endpoint:
   - `http://localhost:8000/openwebui_tools/location_finder_tool.json`

2. **Automatic Discovery**
   - Open WebUI will discover and register the tool automatically

### Usage Examples

Once integrated, users can ask natural language questions:

- "Find Italian restaurants in Rome"
- "Show me gas stations near downtown Los Angeles"  
- "Where are the best coffee shops near Central Park?"
- "Find hotels in Tokyo with good ratings"

The LLM will automatically:
1. Recognize the location intent
2. Call the location finder tool
3. Process the results
4. Provide a natural language response with embedded maps

### Troubleshooting

#### Tool Not Working
- Check that the backend API is running on http://localhost:8000
- Verify GOOGLE_MAPS_API_KEY environment variable is set
- Review Open WebUI logs for error messages

#### Authentication Issues
- Check auth_config.json for correct authentication type
- Verify API keys are properly configured
- Test API connectivity manually

#### No Results Returned
- Verify Google Maps API key has proper permissions
- Check API quotas and billing in Google Cloud Console
- Test with simpler queries first

### Testing Commands

```bash
# Validate configuration
python tool_config.py --validate

# Test API connectivity
curl -X GET http://localhost:8000/health

# Test function calling
curl -X POST http://localhost:8000/api/find-location \
  -H "Content-Type: application/json" \
  -d '{"query": "coffee shops", "location": "Paris", "max_results": 3}'

# Run integration tests
python test_tool_integration.py
```

### Support

- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- OpenAPI Schema: http://localhost:8000/openapi.json

For additional help, refer to the README.md file in this directory.
