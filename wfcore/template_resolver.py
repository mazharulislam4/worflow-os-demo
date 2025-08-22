"""
Template string resolver for workflow execution
Supports nested field access and array indexing
"""

import re
import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class TemplateResolver:
    """
    Resolves template strings in workflow job attributes using request data
    
    Supports:
    - Simple fields: {{name}}
    - Nested fields: {{user.name}} 
    - Array access: {{items[0].name}}
    - Complex paths: {{data.users[1].profile.email}}
    """
    
    def __init__(self, request_data: Optional[Dict[str, Any]] = None):
        self.request_data = request_data or {}
        self.template_pattern = re.compile(r'\{\{([^}]+)\}\}')
    
    def resolve_job_attributes(self, job_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Recursively resolve template strings in job attributes
        """
        if not self.request_data:
            return job_dict
        
        return self._resolve_recursive(job_dict)
    
    def _resolve_recursive(self, obj: Any) -> Any:
        """Recursively resolve templates in nested structures"""
        if isinstance(obj, dict):
            return {key: self._resolve_recursive(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._resolve_recursive(item) for item in obj]
        elif isinstance(obj, str):
            return self._resolve_template_string(obj)
        else:
            return obj
    
    def _resolve_template_string(self, template_str: str) -> str:
        """
        Resolve a single template string
        """
        def replace_template(match):
            field_path = match.group(1).strip()
            try:
                value = self._get_nested_value(self.request_data, field_path)
                # Convert to string if not already
                if value is None:
                    logger.warning(f"Template field '{field_path}' not found in request data")
                    return f"{{MISSING:{field_path}}}"
                return str(value)
            except Exception as e:
                logger.error(f"Error resolving template '{field_path}': {str(e)}")
                return f"{{ERROR:{field_path}}}"
        
        return self.template_pattern.sub(replace_template, template_str)
    
    def _get_nested_value(self, data: Any, path: str) -> Any:
        """
        Get value from nested data using dot notation and array indexing
        
        Examples:
        - "name" -> data["name"]
        - "user.email" -> data["user"]["email"] 
        - "items[0].name" -> data["items"][0]["name"]
        - "data.users[1].profile.email" -> data["data"]["users"][1]["profile"]["email"]
        """
        # Split path into segments, handling array indexing
        segments = self._parse_path(path)
        
        current = data
        for segment in segments:
            if isinstance(segment, str):
                # Dictionary key access
                if isinstance(current, dict):
                    current = current.get(segment)
                else:
                    return None
            elif isinstance(segment, int):
                # Array index access
                if isinstance(current, (list, tuple)) and 0 <= segment < len(current):
                    current = current[segment]
                else:
                    return None
            
            if current is None:
                return None
        
        return current
    
    def _parse_path(self, path: str) -> list:
        """
        Parse a path string into segments for nested access
        
        Examples:
        - "name" -> ["name"]
        - "user.email" -> ["user", "email"]
        - "items[0].name" -> ["items", 0, "name"]
        - "data.users[1].profile.email" -> ["data", "users", 1, "profile", "email"]
        """
        segments = []
        
        # Split by dots, but handle array indexing
        parts = path.split('.')
        for part in parts:
            # Check if this part contains array indexing
            if '[' in part and ']' in part:
                # Extract the base name and indices
                base_match = re.match(r'^([^[]+)', part)
                if base_match:
                    segments.append(base_match.group(1))
                
                # Extract all array indices
                indices = re.findall(r'\[(\d+)\]', part)
                for index in indices:
                    segments.append(int(index))
            else:
                segments.append(part)
        
        return segments

def resolve_workflow_templates(backend_config: Dict[str, Any], request_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Convenience function to resolve templates in entire workflow config
    """
    resolver = TemplateResolver(request_data)
    return resolver.resolve_job_attributes(backend_config)
