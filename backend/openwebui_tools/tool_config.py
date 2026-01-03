"""
Open WebUI tool configuration for the location finder.

This module provides the configuration and registration logic for integrating
the location finder API with Open WebUI as a callable tool.
"""

import json
import os
from typing import Dict, Any, Optional
from pathlib import Path


class OpenWebUIToolConfig:
    """Configuration manager for Open WebUI tool integration."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize the tool configuration.
        
        Args:
            base_url: Base URL of the backend API service
        """
        self.base_url = base_url.rstrip('/')
        self.tool_dir = Path(__file__).parent
        self.tool_definition_file = self.tool_dir / "location_finder_tool.json"
    
    def get_tool_definition(self) -> Dict[str, Any]:
        """
        Load and return the tool definition from JSON file.
        
        Returns:
            Dictionary containing the complete tool definition
            
        Raises:
            FileNotFoundError: If tool definition file doesn't exist
            json.JSONDecodeError: If tool definition file is invalid JSON
        """
        if not self.tool_definition_file.exists():
            raise FileNotFoundError(f"Tool definition file not found: {self.tool_definition_file}")
        
        with open(self.tool_definition_file, 'r', encoding='utf-8') as f:
            tool_def = json.load(f)
        
        # Update base URL if different from default
        if self.base_url != "http://localhost:8000":
            tool_def["api"]["base_url"] = self.base_url
        
        return tool_def
    
    def get_openwebui_function_schema(self) -> Dict[str, Any]:
        """
        Generate Open WebUI compatible function schema.
        
        Returns:
            Function schema formatted for Open WebUI tool registration
        """
        tool_def = self.get_tool_definition()
        
        return {
            "type": "function",
            "function": {
                "name": tool_def["function"]["name"],
                "description": tool_def["function"]["description"],
                "parameters": tool_def["function"]["parameters"]
            }
        }
    
    def get_tool_metadata(self) -> Dict[str, Any]:
        """
        Get tool metadata for Open WebUI registration.
        
        Returns:
            Metadata dictionary with tool information
        """
        tool_def = self.get_tool_definition()
        
        return {
            "name": tool_def["name"],
            "description": tool_def["description"],
            "version": tool_def["version"],
            "author": tool_def["author"],
            "api_endpoint": f"{self.base_url}{tool_def['api']['endpoint']}",
            "method": tool_def["api"]["method"],
            "timeout": tool_def["api"]["timeout"],
            "retry_attempts": tool_def["api"]["retry_attempts"]
        }
    
    def validate_configuration(self) -> Dict[str, Any]:
        """
        Validate the tool configuration and environment.
        
        Returns:
            Validation result with status and any issues found
        """
        issues = []
        warnings = []
        
        # Check if tool definition file exists and is valid
        try:
            tool_def = self.get_tool_definition()
        except FileNotFoundError:
            issues.append("Tool definition file not found")
            return {"status": "invalid", "issues": issues, "warnings": warnings}
        except json.JSONDecodeError as e:
            issues.append(f"Invalid JSON in tool definition: {e}")
            return {"status": "invalid", "issues": issues, "warnings": warnings}
        
        # Check required fields in tool definition
        required_fields = ["name", "description", "function", "api"]
        for field in required_fields:
            if field not in tool_def:
                issues.append(f"Missing required field: {field}")
        
        # Check function schema
        if "function" in tool_def:
            func_def = tool_def["function"]
            required_func_fields = ["name", "description", "parameters"]
            for field in required_func_fields:
                if field not in func_def:
                    issues.append(f"Missing required function field: {field}")
        
        # Check API configuration
        if "api" in tool_def:
            api_def = tool_def["api"]
            required_api_fields = ["endpoint", "method"]
            for field in required_api_fields:
                if field not in api_def:
                    issues.append(f"Missing required API field: {field}")
        
        # Check environment variables
        if "configuration" in tool_def and "required_environment_variables" in tool_def["configuration"]:
            for env_var in tool_def["configuration"]["required_environment_variables"]:
                if not os.getenv(env_var):
                    warnings.append(f"Environment variable not set: {env_var}")
        
        # Determine overall status
        if issues:
            status = "invalid"
        elif warnings:
            status = "valid_with_warnings"
        else:
            status = "valid"
        
        return {
            "status": status,
            "issues": issues,
            "warnings": warnings,
            "tool_name": tool_def.get("name", "unknown"),
            "api_endpoint": f"{self.base_url}{tool_def.get('api', {}).get('endpoint', '')}"
        }
    
    def generate_openwebui_tool_file(self, output_path: Optional[str] = None) -> str:
        """
        Generate a complete Open WebUI tool file.
        
        Args:
            output_path: Optional path to save the generated file
            
        Returns:
            Path to the generated tool file
        """
        if output_path is None:
            output_path = self.tool_dir / "openwebui_location_finder.json"
        else:
            output_path = Path(output_path)
        
        tool_def = self.get_tool_definition()
        
        # Create Open WebUI specific tool configuration
        openwebui_tool = {
            "id": f"tool_{tool_def['name']}",
            "name": tool_def["name"],
            "description": tool_def["description"],
            "version": tool_def["version"],
            "author": tool_def["author"],
            "type": "api_tool",
            "config": {
                "api": {
                    "base_url": self.base_url,
                    "endpoint": tool_def["api"]["endpoint"],
                    "method": tool_def["api"]["method"],
                    "headers": tool_def["api"]["headers"],
                    "timeout": tool_def["api"]["timeout"]
                },
                "function_schema": self.get_openwebui_function_schema(),
                "response_format": tool_def["response_format"],
                "usage_examples": tool_def["usage_examples"],
                "error_handling": tool_def["error_handling"]
            },
            "enabled": True,
            "auto_approve": False  # Require user approval for function calls
        }
        
        # Save the generated tool file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(openwebui_tool, f, indent=2, ensure_ascii=False)
        
        return str(output_path)


def create_tool_config(base_url: str = "http://localhost:8000") -> OpenWebUIToolConfig:
    """
    Factory function to create a tool configuration instance.
    
    Args:
        base_url: Base URL of the backend API service
        
    Returns:
        Configured OpenWebUIToolConfig instance
    """
    return OpenWebUIToolConfig(base_url=base_url)


def validate_tool_setup() -> Dict[str, Any]:
    """
    Validate the complete tool setup for Open WebUI integration.
    
    Returns:
        Validation result with detailed status information
    """
    config = create_tool_config()
    return config.validate_configuration()


if __name__ == "__main__":
    """CLI interface for tool configuration management."""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="Open WebUI tool configuration manager")
    parser.add_argument("--validate", action="store_true", help="Validate tool configuration")
    parser.add_argument("--generate", action="store_true", help="Generate Open WebUI tool file")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Backend API base URL")
    parser.add_argument("--output", help="Output path for generated tool file")
    
    args = parser.parse_args()
    
    config = create_tool_config(base_url=args.base_url)
    
    if args.validate:
        result = config.validate_configuration()
        print(f"Validation Status: {result['status']}")
        
        if result['issues']:
            print("\nIssues:")
            for issue in result['issues']:
                print(f"  - {issue}")
        
        if result['warnings']:
            print("\nWarnings:")
            for warning in result['warnings']:
                print(f"  - {warning}")
        
        if result['status'] == 'invalid':
            sys.exit(1)
    
    if args.generate:
        output_path = config.generate_openwebui_tool_file(args.output)
        print(f"Generated Open WebUI tool file: {output_path}")
        
        # Also validate after generation
        result = config.validate_configuration()
        if result['status'] != 'invalid':
            print("Tool configuration is ready for Open WebUI integration")
        else:
            print("Warning: Generated tool has configuration issues")
            sys.exit(1)