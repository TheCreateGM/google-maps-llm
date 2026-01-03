"""
Test script for Open WebUI tool integration.

This module provides comprehensive testing for the location finder tool
integration with Open WebUI, including tool discovery, function calling,
and response validation.
"""

import asyncio
import json
import httpx
import sys
from typing import Dict, Any, Optional
from pathlib import Path

from tool_config import OpenWebUIToolConfig
from auth_config import AuthConfig


class ToolIntegrationTester:
    """Test suite for Open WebUI tool integration."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the integration tester.
        
        Args:
            base_url: Base URL of the backend API service
        """
        self.base_url = base_url.rstrip('/')
        self.tool_config = OpenWebUIToolConfig(base_url)
        self.auth_config = AuthConfig()
        self.test_results = []
    
    async def test_api_connectivity(self) -> Dict[str, Any]:
        """
        Test basic API connectivity and health.
        
        Returns:
            Test result dictionary
        """
        test_name = "API Connectivity"
        print(f"Testing {test_name}...")
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Test basic health endpoint
                response = await client.get(f"{self.base_url}/health")
                
                if response.status_code == 200:
                    result = {
                        "test": test_name,
                        "status": "passed",
                        "message": "API is accessible and healthy",
                        "response_data": response.json()
                    }
                else:
                    result = {
                        "test": test_name,
                        "status": "failed",
                        "message": f"API health check failed with status {response.status_code}",
                        "response_data": response.text
                    }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Failed to connect to API: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def test_tool_configuration_validation(self) -> Dict[str, Any]:
        """
        Test tool configuration validation.
        
        Returns:
            Test result dictionary
        """
        test_name = "Tool Configuration Validation"
        print(f"Testing {test_name}...")
        
        try:
            validation_result = self.tool_config.validate_configuration()
            
            if validation_result["status"] in ["valid", "valid_with_warnings"]:
                result = {
                    "test": test_name,
                    "status": "passed",
                    "message": f"Tool configuration is {validation_result['status']}",
                    "validation_result": validation_result
                }
            else:
                result = {
                    "test": test_name,
                    "status": "failed",
                    "message": f"Tool configuration validation failed: {validation_result['status']}",
                    "validation_result": validation_result
                }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Tool configuration validation error: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def test_function_schema_generation(self) -> Dict[str, Any]:
        """
        Test Open WebUI function schema generation.
        
        Returns:
            Test result dictionary
        """
        test_name = "Function Schema Generation"
        print(f"Testing {test_name}...")
        
        try:
            schema = self.tool_config.get_openwebui_function_schema()
            
            # Validate required schema fields
            required_fields = ["type", "function"]
            missing_fields = [field for field in required_fields if field not in schema]
            
            if not missing_fields:
                # Validate function definition
                func_def = schema["function"]
                required_func_fields = ["name", "description", "parameters"]
                missing_func_fields = [field for field in required_func_fields if field not in func_def]
                
                if not missing_func_fields:
                    result = {
                        "test": test_name,
                        "status": "passed",
                        "message": "Function schema generated successfully",
                        "schema": schema
                    }
                else:
                    result = {
                        "test": test_name,
                        "status": "failed",
                        "message": f"Missing function fields: {missing_func_fields}",
                        "schema": schema
                    }
            else:
                result = {
                    "test": test_name,
                    "status": "failed",
                    "message": f"Missing schema fields: {missing_fields}",
                    "schema": schema
                }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Schema generation error: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def test_function_calling(self) -> Dict[str, Any]:
        """
        Test actual function calling with sample data.
        
        Returns:
            Test result dictionary
        """
        test_name = "Function Calling"
        print(f"Testing {test_name}...")
        
        try:
            # Get authentication headers
            headers = self.auth_config.get_request_headers()
            
            # Sample function call data
            test_request = {
                "query": "coffee shops",
                "location": "Eiffel Tower, Paris",
                "max_results": 3
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/find-location",
                    json=test_request,
                    headers=headers
                )
                
                if response.status_code == 200:
                    response_data = response.json()
                    
                    # Validate response structure
                    required_fields = ["places", "map_embed_html", "center_coordinates", "query_metadata"]
                    missing_fields = [field for field in required_fields if field not in response_data]
                    
                    if not missing_fields:
                        result = {
                            "test": test_name,
                            "status": "passed",
                            "message": f"Function call successful, found {len(response_data['places'])} places",
                            "request": test_request,
                            "response_summary": {
                                "places_count": len(response_data["places"]),
                                "has_map_embed": bool(response_data["map_embed_html"]),
                                "center_coordinates": response_data["center_coordinates"],
                                "query_metadata": response_data["query_metadata"]
                            }
                        }
                    else:
                        result = {
                            "test": test_name,
                            "status": "failed",
                            "message": f"Response missing required fields: {missing_fields}",
                            "request": test_request,
                            "response": response_data
                        }
                else:
                    result = {
                        "test": test_name,
                        "status": "failed",
                        "message": f"Function call failed with status {response.status_code}",
                        "request": test_request,
                        "response": response.text
                    }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Function call error: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def test_error_handling(self) -> Dict[str, Any]:
        """
        Test error handling with invalid requests.
        
        Returns:
            Test result dictionary
        """
        test_name = "Error Handling"
        print(f"Testing {test_name}...")
        
        try:
            headers = self.auth_config.get_request_headers()
            
            # Test with invalid request (missing required fields)
            invalid_request = {
                "query": "",  # Invalid: too short
                "location": "Paris"
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/find-location",
                    json=invalid_request,
                    headers=headers
                )
                
                if response.status_code == 422:  # Validation error expected
                    result = {
                        "test": test_name,
                        "status": "passed",
                        "message": "Error handling working correctly - validation error returned",
                        "request": invalid_request,
                        "response_status": response.status_code
                    }
                else:
                    result = {
                        "test": test_name,
                        "status": "failed",
                        "message": f"Expected validation error (422), got {response.status_code}",
                        "request": invalid_request,
                        "response": response.text
                    }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Error handling test failed: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def test_openwebui_tool_file_generation(self) -> Dict[str, Any]:
        """
        Test Open WebUI tool file generation.
        
        Returns:
            Test result dictionary
        """
        test_name = "Open WebUI Tool File Generation"
        print(f"Testing {test_name}...")
        
        try:
            # Generate the tool file
            output_path = self.tool_config.generate_openwebui_tool_file()
            
            # Verify the file was created and is valid JSON
            tool_file_path = Path(output_path)
            if tool_file_path.exists():
                with open(tool_file_path, 'r', encoding='utf-8') as f:
                    tool_data = json.load(f)
                
                # Validate required fields
                required_fields = ["id", "name", "description", "type", "config"]
                missing_fields = [field for field in required_fields if field not in tool_data]
                
                if not missing_fields:
                    result = {
                        "test": test_name,
                        "status": "passed",
                        "message": f"Open WebUI tool file generated successfully: {output_path}",
                        "file_path": output_path,
                        "tool_id": tool_data.get("id"),
                        "tool_name": tool_data.get("name")
                    }
                else:
                    result = {
                        "test": test_name,
                        "status": "failed",
                        "message": f"Generated tool file missing required fields: {missing_fields}",
                        "file_path": output_path
                    }
            else:
                result = {
                    "test": test_name,
                    "status": "failed",
                    "message": f"Tool file was not created at expected path: {output_path}"
                }
        
        except Exception as e:
            result = {
                "test": test_name,
                "status": "failed",
                "message": f"Tool file generation error: {e}",
                "error": str(e)
            }
        
        self.test_results.append(result)
        print(f"  Result: {result['status']} - {result['message']}")
        return result
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """
        Run all integration tests.
        
        Returns:
            Complete test results summary
        """
        print("Starting Open WebUI Tool Integration Tests")
        print("=" * 50)
        
        # Run all tests
        await self.test_api_connectivity()
        await self.test_tool_configuration_validation()
        await self.test_function_schema_generation()
        await self.test_function_calling()
        await self.test_error_handling()
        await self.test_openwebui_tool_file_generation()
        
        # Generate summary
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r["status"] == "passed"])
        failed_tests = total_tests - passed_tests
        
        summary = {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "success_rate": f"{(passed_tests / total_tests * 100):.1f}%" if total_tests > 0 else "0%",
            "all_tests_passed": failed_tests == 0,
            "test_results": self.test_results
        }
        
        print("\n" + "=" * 50)
        print("Test Results Summary")
        print("=" * 50)
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {summary['success_rate']}")
        
        if failed_tests > 0:
            print("\nFailed Tests:")
            for result in self.test_results:
                if result["status"] == "failed":
                    print(f"  - {result['test']}: {result['message']}")
        
        return summary
    
    def save_test_results(self, output_path: Optional[str] = None) -> str:
        """
        Save test results to a JSON file.
        
        Args:
            output_path: Optional path to save results
            
        Returns:
            Path to saved results file
        """
        if output_path is None:
            output_path = Path(__file__).parent / "test_results.json"
        else:
            output_path = Path(output_path)
        
        summary = {
            "test_run_timestamp": "2024-01-15T10:30:00Z",
            "base_url": self.base_url,
            "total_tests": len(self.test_results),
            "passed": len([r for r in self.test_results if r["status"] == "passed"]),
            "failed": len([r for r in self.test_results if r["status"] == "failed"]),
            "test_results": self.test_results
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        return str(output_path)


async def main():
    """Main function for running integration tests."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Open WebUI tool integration tester")
    parser.add_argument("--base-url", default="http://localhost:8000", 
                       help="Backend API base URL")
    parser.add_argument("--save-results", help="Path to save test results JSON file")
    parser.add_argument("--test", choices=[
        "connectivity", "config", "schema", "function", "error", "generation", "all"
    ], default="all", help="Specific test to run")
    
    args = parser.parse_args()
    
    tester = ToolIntegrationTester(base_url=args.base_url)
    
    if args.test == "all":
        summary = await tester.run_all_tests()
    else:
        # Run specific test
        test_methods = {
            "connectivity": tester.test_api_connectivity,
            "config": tester.test_tool_configuration_validation,
            "schema": tester.test_function_schema_generation,
            "function": tester.test_function_calling,
            "error": tester.test_error_handling,
            "generation": tester.test_openwebui_tool_file_generation
        }
        
        if args.test in test_methods:
            await test_methods[args.test]()
            summary = {
                "test_results": tester.test_results,
                "all_tests_passed": all(r["status"] == "passed" for r in tester.test_results)
            }
    
    # Save results if requested
    if args.save_results:
        results_path = tester.save_test_results(args.save_results)
        print(f"\nTest results saved to: {results_path}")
    
    # Exit with appropriate code
    if not summary.get("all_tests_passed", False):
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())