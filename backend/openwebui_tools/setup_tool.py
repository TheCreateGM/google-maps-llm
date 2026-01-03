#!/usr/bin/env python3
"""
Setup script for Open WebUI tool integration.

This script automates the setup process for integrating the location finder
tool with Open WebUI, including configuration validation, file generation,
and basic testing.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

from tool_config import OpenWebUIToolConfig
from auth_config import AuthConfig
from test_tool_integration import ToolIntegrationTester


class ToolSetup:
    """Automated setup manager for Open WebUI tool integration."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the setup manager.
        
        Args:
            base_url: Base URL of the backend API service
        """
        self.base_url = base_url
        self.tool_config = OpenWebUIToolConfig(base_url)
        self.auth_config = AuthConfig()
        self.setup_dir = Path(__file__).parent
    
    def print_header(self, title: str) -> None:
        """Print a formatted header."""
        print("\n" + "=" * 60)
        print(f" {title}")
        print("=" * 60)
    
    def print_step(self, step: int, description: str) -> None:
        """Print a formatted step."""
        print(f"\n[Step {step}] {description}")
        print("-" * 40)
    
    def check_prerequisites(self) -> Dict[str, Any]:
        """
        Check system prerequisites for tool setup.
        
        Returns:
            Dictionary with prerequisite check results
        """
        self.print_step(1, "Checking Prerequisites")
        
        checks = {
            "python_version": sys.version_info >= (3, 7),
            "required_files": {
                "tool_definition": (self.setup_dir / "location_finder_tool.json").exists(),
                "tool_config": (self.setup_dir / "tool_config.py").exists(),
                "auth_config": (self.setup_dir / "auth_config.py").exists(),
                "test_script": (self.setup_dir / "test_tool_integration.py").exists()
            },
            "environment_vars": {
                "google_maps_api_key": bool(os.getenv("GOOGLE_MAPS_API_KEY"))
            }
        }
        
        # Print results
        print(f"✓ Python Version: {sys.version.split()[0]} (>= 3.7 required)")
        
        print("\nRequired Files:")
        for file_name, exists in checks["required_files"].items():
            status = "✓" if exists else "✗"
            print(f"  {status} {file_name}")
        
        print("\nEnvironment Variables:")
        for var_name, is_set in checks["environment_vars"].items():
            status = "✓" if is_set else "⚠"
            print(f"  {status} {var_name.upper()}")
        
        if not checks["environment_vars"]["google_maps_api_key"]:
            print("    Warning: GOOGLE_MAPS_API_KEY not set - API calls will fail")
        
        all_files_exist = all(checks["required_files"].values())
        return {
            "success": checks["python_version"] and all_files_exist,
            "warnings": not checks["environment_vars"]["google_maps_api_key"],
            "details": checks
        }
    
    def setup_authentication(self, auth_type: str = "none", api_key: Optional[str] = None) -> Dict[str, Any]:
        """
        Set up authentication configuration.
        
        Args:
            auth_type: Type of authentication to configure
            api_key: Optional API key for authentication
            
        Returns:
            Setup result dictionary
        """
        self.print_step(2, f"Setting Up Authentication ({auth_type})")
        
        try:
            # Create authentication configuration
            config = self.auth_config.create_auth_config(
                auth_type=auth_type,
                api_key=api_key
            )
            
            # Save configuration
            config_path = self.auth_config.save_auth_config(config)
            
            # Validate configuration
            validation = self.auth_config.validate_auth_config()
            
            print(f"✓ Authentication configuration created: {config_path}")
            print(f"✓ Configuration type: {auth_type}")
            print(f"✓ Validation status: {validation['status']}")
            
            if validation['warnings']:
                print("\nWarnings:")
                for warning in validation['warnings']:
                    print(f"  ⚠ {warning}")
            
            return {
                "success": validation['status'] != 'invalid',
                "config_path": config_path,
                "validation": validation
            }
        
        except Exception as e:
            print(f"✗ Authentication setup failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def generate_tool_files(self) -> Dict[str, Any]:
        """
        Generate Open WebUI tool configuration files.
        
        Returns:
            Generation result dictionary
        """
        self.print_step(3, "Generating Tool Configuration Files")
        
        try:
            # Validate tool configuration
            validation = self.tool_config.validate_configuration()
            print(f"✓ Tool definition validation: {validation['status']}")
            
            if validation['issues']:
                print("Issues found:")
                for issue in validation['issues']:
                    print(f"  ✗ {issue}")
                return {
                    "success": False,
                    "validation": validation
                }
            
            # Generate Open WebUI tool file
            tool_file_path = self.tool_config.generate_openwebui_tool_file()
            print(f"✓ Open WebUI tool file generated: {tool_file_path}")
            
            # Verify generated file
            tool_file = Path(tool_file_path)
            if tool_file.exists():
                with open(tool_file, 'r', encoding='utf-8') as f:
                    tool_data = json.load(f)
                
                print(f"✓ Tool ID: {tool_data.get('id')}")
                print(f"✓ Tool Name: {tool_data.get('name')}")
                print(f"✓ API Endpoint: {tool_data.get('config', {}).get('api', {}).get('base_url')}{tool_data.get('config', {}).get('api', {}).get('endpoint')}")
            
            return {
                "success": True,
                "tool_file_path": tool_file_path,
                "validation": validation
            }
        
        except Exception as e:
            print(f"✗ Tool file generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def test_configuration(self, run_api_tests: bool = False) -> Dict[str, Any]:
        """
        Test the tool configuration.
        
        Args:
            run_api_tests: Whether to run tests that require the API to be running
            
        Returns:
            Test result dictionary
        """
        self.print_step(4, "Testing Tool Configuration")
        
        try:
            tester = ToolIntegrationTester(self.base_url)
            
            # Always run these tests (don't require API)
            config_result = await tester.test_tool_configuration_validation()
            schema_result = await tester.test_function_schema_generation()
            generation_result = await tester.test_openwebui_tool_file_generation()
            
            results = [config_result, schema_result, generation_result]
            
            if run_api_tests:
                print("Running API-dependent tests...")
                connectivity_result = await tester.test_api_connectivity()
                function_result = await tester.test_function_calling()
                error_result = await tester.test_error_handling()
                
                results.extend([connectivity_result, function_result, error_result])
            else:
                print("Skipping API-dependent tests (use --test-api to include)")
            
            # Summary
            passed = len([r for r in results if r["status"] == "passed"])
            total = len(results)
            
            print(f"\nTest Summary: {passed}/{total} tests passed")
            
            if passed < total:
                print("\nFailed tests:")
                for result in results:
                    if result["status"] == "failed":
                        print(f"  ✗ {result['test']}: {result['message']}")
            
            return {
                "success": passed == total,
                "passed": passed,
                "total": total,
                "results": results
            }
        
        except Exception as e:
            print(f"✗ Configuration testing failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_integration_guide(self) -> str:
        """
        Create a step-by-step integration guide.
        
        Returns:
            Path to created guide file
        """
        guide_content = f"""# Open WebUI Integration Guide

## Generated Configuration

This guide was generated automatically for your Open WebUI tool integration.

### Configuration Summary

- **Tool Name**: location_finder
- **API Base URL**: {self.base_url}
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
   - `{self.base_url}/openwebui_tools/location_finder_tool.json`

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
- Check that the backend API is running on {self.base_url}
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
curl -X GET {self.base_url}/health

# Test function calling
curl -X POST {self.base_url}/api/find-location \\
  -H "Content-Type: application/json" \\
  -d '{{"query": "coffee shops", "location": "Paris", "max_results": 3}}'

# Run integration tests
python test_tool_integration.py
```

### Support

- API Documentation: {self.base_url}/docs
- Health Check: {self.base_url}/health
- OpenAPI Schema: {self.base_url}/openapi.json

For additional help, refer to the README.md file in this directory.
"""
        
        guide_path = self.setup_dir / "INTEGRATION_GUIDE.md"
        with open(guide_path, 'w', encoding='utf-8') as f:
            f.write(guide_content)
        
        return str(guide_path)
    
    async def run_complete_setup(
        self, 
        auth_type: str = "none", 
        api_key: Optional[str] = None,
        test_api: bool = False
    ) -> Dict[str, Any]:
        """
        Run the complete setup process.
        
        Args:
            auth_type: Authentication type to configure
            api_key: Optional API key for authentication
            test_api: Whether to run API-dependent tests
            
        Returns:
            Complete setup result
        """
        self.print_header("Open WebUI Tool Setup")
        print(f"Setting up location finder tool for: {self.base_url}")
        
        # Step 1: Check prerequisites
        prereq_result = self.check_prerequisites()
        if not prereq_result["success"]:
            print("\n✗ Prerequisites check failed. Please resolve issues and try again.")
            return {"success": False, "step": "prerequisites", "result": prereq_result}
        
        # Step 2: Setup authentication
        auth_result = self.setup_authentication(auth_type, api_key)
        if not auth_result["success"]:
            print("\n✗ Authentication setup failed.")
            return {"success": False, "step": "authentication", "result": auth_result}
        
        # Step 3: Generate tool files
        generation_result = self.generate_tool_files()
        if not generation_result["success"]:
            print("\n✗ Tool file generation failed.")
            return {"success": False, "step": "generation", "result": generation_result}
        
        # Step 4: Test configuration
        test_result = await self.test_configuration(test_api)
        
        # Step 5: Create integration guide
        self.print_step(5, "Creating Integration Guide")
        guide_path = self.create_integration_guide()
        print(f"✓ Integration guide created: {guide_path}")
        
        # Final summary
        self.print_header("Setup Complete")
        
        if test_result["success"]:
            print("✅ All setup steps completed successfully!")
            print("\nNext Steps:")
            print("1. Ensure your backend API is running")
            print("2. Follow the integration guide to add the tool to Open WebUI")
            print("3. Test the tool with natural language queries")
        else:
            print("⚠️  Setup completed with some test failures")
            print("The tool configuration is ready, but some tests failed.")
            print("Check the test results and resolve any issues.")
        
        print(f"\nGenerated Files:")
        print(f"  - Tool Configuration: openwebui_location_finder.json")
        print(f"  - Authentication Config: auth_config.json")
        print(f"  - Integration Guide: INTEGRATION_GUIDE.md")
        
        return {
            "success": True,
            "steps": {
                "prerequisites": prereq_result,
                "authentication": auth_result,
                "generation": generation_result,
                "testing": test_result
            },
            "guide_path": guide_path
        }


async def main():
    """Main function for setup script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Open WebUI tool setup script")
    parser.add_argument("--base-url", default="http://localhost:8000",
                       help="Backend API base URL")
    parser.add_argument("--auth-type", choices=["none", "api_key", "bearer", "custom"],
                       default="none", help="Authentication type")
    parser.add_argument("--api-key", help="API key for authentication")
    parser.add_argument("--test-api", action="store_true",
                       help="Run API-dependent tests (requires running backend)")
    parser.add_argument("--quick", action="store_true",
                       help="Quick setup with minimal testing")
    
    args = parser.parse_args()
    
    # Create setup manager
    setup = ToolSetup(base_url=args.base_url)
    
    # Run setup
    result = await setup.run_complete_setup(
        auth_type=args.auth_type,
        api_key=args.api_key,
        test_api=args.test_api and not args.quick
    )
    
    # Exit with appropriate code
    if not result["success"]:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())