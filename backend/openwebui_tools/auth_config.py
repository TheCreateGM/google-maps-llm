"""
Authentication configuration for Open WebUI tool integration.

This module handles authentication setup and configuration for the location finder
tool when integrated with Open WebUI.
"""

import os
import json
from typing import Dict, Any, Optional
from pathlib import Path


class AuthConfig:
    """Authentication configuration manager for Open WebUI integration."""
    
    def __init__(self):
        """Initialize authentication configuration."""
        self.config_dir = Path(__file__).parent
        self.auth_config_file = self.config_dir / "auth_config.json"
    
    def create_auth_config(
        self, 
        api_key: Optional[str] = None,
        auth_type: str = "none",
        custom_headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Create authentication configuration for the tool.
        
        Args:
            api_key: Optional API key for authentication
            auth_type: Type of authentication ("none", "api_key", "bearer", "custom")
            custom_headers: Optional custom headers for authentication
            
        Returns:
            Authentication configuration dictionary
        """
        auth_config = {
            "auth_type": auth_type,
            "description": "Authentication configuration for LLM Maps Integration API",
            "last_updated": "2024-01-15T10:30:00Z"
        }
        
        if auth_type == "none":
            auth_config.update({
                "enabled": False,
                "description": "No authentication required - API is open for local development",
                "headers": {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "OpenWebUI-LocationFinder/1.0"
                }
            })
        
        elif auth_type == "api_key":
            auth_config.update({
                "enabled": True,
                "api_key": api_key or "${API_KEY}",  # Placeholder for environment variable
                "header_name": "X-API-Key",
                "headers": {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "OpenWebUI-LocationFinder/1.0",
                    "X-API-Key": api_key or "${API_KEY}"
                },
                "description": "API key authentication for secure access"
            })
        
        elif auth_type == "bearer":
            auth_config.update({
                "enabled": True,
                "token": api_key or "${BEARER_TOKEN}",
                "headers": {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "OpenWebUI-LocationFinder/1.0",
                    "Authorization": f"Bearer {api_key or '${BEARER_TOKEN}'}"
                },
                "description": "Bearer token authentication"
            })
        
        elif auth_type == "custom":
            auth_config.update({
                "enabled": True,
                "headers": custom_headers or {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "OpenWebUI-LocationFinder/1.0"
                },
                "description": "Custom authentication headers"
            })
        
        return auth_config
    
    def save_auth_config(self, config: Dict[str, Any]) -> str:
        """
        Save authentication configuration to file.
        
        Args:
            config: Authentication configuration dictionary
            
        Returns:
            Path to saved configuration file
        """
        with open(self.auth_config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        return str(self.auth_config_file)
    
    def load_auth_config(self) -> Dict[str, Any]:
        """
        Load authentication configuration from file.
        
        Returns:
            Authentication configuration dictionary
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
        """
        if not self.auth_config_file.exists():
            # Return default configuration if file doesn't exist
            return self.create_auth_config()
        
        with open(self.auth_config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_request_headers(self) -> Dict[str, str]:
        """
        Get headers for API requests based on authentication configuration.
        
        Returns:
            Dictionary of headers to include in API requests
        """
        config = self.load_auth_config()
        headers = config.get("headers", {})
        
        # Replace environment variable placeholders
        resolved_headers = {}
        for key, value in headers.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]  # Remove ${ and }
                env_value = os.getenv(env_var)
                if env_value:
                    resolved_headers[key] = env_value
                else:
                    # Skip headers with unresolved environment variables
                    continue
            else:
                resolved_headers[key] = value
        
        return resolved_headers
    
    def validate_auth_config(self) -> Dict[str, Any]:
        """
        Validate the authentication configuration.
        
        Returns:
            Validation result with status and any issues
        """
        issues = []
        warnings = []
        
        try:
            config = self.load_auth_config()
        except Exception as e:
            return {
                "status": "invalid",
                "issues": [f"Failed to load auth config: {e}"],
                "warnings": []
            }
        
        # Check required fields
        if "auth_type" not in config:
            issues.append("Missing auth_type in configuration")
        
        auth_type = config.get("auth_type", "none")
        
        # Validate based on auth type
        if auth_type == "api_key":
            if "api_key" not in config and "X-API-Key" not in config.get("headers", {}):
                warnings.append("API key not configured - requests may fail")
        
        elif auth_type == "bearer":
            if "token" not in config and "Authorization" not in config.get("headers", {}):
                warnings.append("Bearer token not configured - requests may fail")
        
        # Check if headers are properly formatted
        headers = config.get("headers", {})
        if not isinstance(headers, dict):
            issues.append("Headers must be a dictionary")
        
        # Check for environment variable resolution
        unresolved_vars = []
        for key, value in headers.items():
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                if not os.getenv(env_var):
                    unresolved_vars.append(env_var)
        
        if unresolved_vars:
            warnings.append(f"Unresolved environment variables: {', '.join(unresolved_vars)}")
        
        # Determine status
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
            "auth_type": auth_type,
            "headers_count": len(headers)
        }
    
    def create_openwebui_auth_example(self) -> Dict[str, Any]:
        """
        Create an example authentication configuration for Open WebUI documentation.
        
        Returns:
            Example configuration with different auth scenarios
        """
        return {
            "examples": {
                "no_auth": {
                    "description": "No authentication required (local development)",
                    "config": self.create_auth_config(auth_type="none")
                },
                "api_key": {
                    "description": "API key authentication",
                    "config": self.create_auth_config(
                        auth_type="api_key",
                        api_key="your-api-key-here"
                    ),
                    "environment_setup": {
                        "API_KEY": "your-actual-api-key"
                    }
                },
                "bearer_token": {
                    "description": "Bearer token authentication",
                    "config": self.create_auth_config(
                        auth_type="bearer",
                        api_key="your-bearer-token"
                    ),
                    "environment_setup": {
                        "BEARER_TOKEN": "your-actual-bearer-token"
                    }
                },
                "custom_headers": {
                    "description": "Custom authentication headers",
                    "config": self.create_auth_config(
                        auth_type="custom",
                        custom_headers={
                            "Content-Type": "application/json",
                            "Accept": "application/json",
                            "X-Custom-Auth": "custom-value",
                            "X-Client-ID": "openwebui-client"
                        }
                    )
                }
            },
            "setup_instructions": {
                "step_1": "Choose the appropriate authentication type for your setup",
                "step_2": "Set required environment variables if using placeholders",
                "step_3": "Update the auth_config.json file with your configuration",
                "step_4": "Validate the configuration using the validation function",
                "step_5": "Test the authentication with a sample API request"
            }
        }


def create_default_auth_config() -> str:
    """
    Create a default authentication configuration file.
    
    Returns:
        Path to created configuration file
    """
    auth_config = AuthConfig()
    default_config = auth_config.create_auth_config(auth_type="none")
    return auth_config.save_auth_config(default_config)


def setup_api_key_auth(api_key: str) -> str:
    """
    Set up API key authentication configuration.
    
    Args:
        api_key: The API key to use for authentication
        
    Returns:
        Path to saved configuration file
    """
    auth_config = AuthConfig()
    config = auth_config.create_auth_config(auth_type="api_key", api_key=api_key)
    return auth_config.save_auth_config(config)


if __name__ == "__main__":
    """CLI interface for authentication configuration."""
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description="Authentication configuration manager")
    parser.add_argument("--create", choices=["none", "api_key", "bearer", "custom"], 
                       help="Create authentication configuration")
    parser.add_argument("--api-key", help="API key for authentication")
    parser.add_argument("--validate", action="store_true", help="Validate authentication configuration")
    parser.add_argument("--example", action="store_true", help="Show example configurations")
    
    args = parser.parse_args()
    
    auth_config = AuthConfig()
    
    if args.create:
        config = auth_config.create_auth_config(
            auth_type=args.create,
            api_key=args.api_key
        )
        config_path = auth_config.save_auth_config(config)
        print(f"Created authentication configuration: {config_path}")
    
    if args.validate:
        result = auth_config.validate_auth_config()
        print(f"Validation Status: {result['status']}")
        
        if result['issues']:
            print("\nIssues:")
            for issue in result['issues']:
                print(f"  - {issue}")
        
        if result['warnings']:
            print("\nWarnings:")
            for warning in result['warnings']:
                print(f"  - {warning}")
    
    if args.example:
        examples = auth_config.create_openwebui_auth_example()
        print(json.dumps(examples, indent=2))