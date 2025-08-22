#!/usr/bin/env python
"""
Test script for template resolver functionality
"""

import sys
import os
import django

# Add the project root to the Python path
sys.path.append('/Users/mazharuislam/works/Python project/wf-builder')

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from wfcore.template_resolver import TemplateResolver, resolve_workflow_templates

def test_template_resolver():
    """Test the template resolver with various scenarios"""
    
    # Test data resembling service request data
    request_data = {
        "name": "John Doe",
        "email": "john@example.com",
        "vm_config": {
            "name": "test-vm",
            "image": "ubuntu:22.04",
            "ram": "2GB",
            "cpu": "2"
        },
        "application": {
            "name": "my-app",
            "type": "nodejs",
            "port": "3000"
        },
        "users": [
            {"name": "Alice", "role": "admin"},
            {"name": "Bob", "role": "user"}
        ],
        "nested": {
            "deep": {
                "value": "found_it"
            }
        }
    }
    
    # Test workflow configuration with templates
    workflow_config = {
        "jobs": {
            "start": {
                "type": "start",
                "attributes": {
                    "nodeId": "start"
                }
            },
            "create_vm": {
                "type": "runVM",
                "attributes": {
                    "nodeId": "vm1",
                    "name": "{{vm_config.name}}",
                    "image": "{{vm_config.image}}",
                    "ram": "{{vm_config.ram}}",
                    "cpu": "{{vm_config.cpu}}",
                    "description": "VM for {{name}}"
                }
            },
            "deploy_app": {
                "type": "runServer",
                "attributes": {
                    "nodeId": "server1",
                    "app_name": "{{application.name}}",
                    "app_type": "{{application.type}}",
                    "port": "{{application.port}}",
                    "vm_name": "{{vm_config.name}}",
                    "owner": "{{email}}"
                }
            },
            "script_test": {
                "type": "script",
                "attributes": {
                    "nodeId": "script1",
                    "language": "python",
                    "script": "print('Hello {{name}}!')\nprint('VM: {{vm_config.name}}')\nprint('Admin: {{users[0].name}}')\nprint('Deep value: {{nested.deep.value}}')"
                }
            }
        }
    }
    
    print("=== Template Resolver Test ===")
    print("\nOriginal request data:")
    print(request_data)
    
    print("\nOriginal workflow config:")
    import json
    print(json.dumps(workflow_config, indent=2))
    
    # Test template resolution
    resolver = TemplateResolver(request_data)
    resolved_config = resolver.resolve_job_attributes(workflow_config)
    
    print("\nResolved workflow config:")
    print(json.dumps(resolved_config, indent=2))
    
    # Test specific resolutions
    print("\nSpecific template resolutions:")
    test_templates = [
        "{{name}}",
        "{{vm_config.name}}",
        "{{users[0].name}}",
        "{{users[1].role}}",
        "{{nested.deep.value}}",
        "{{missing_field}}",  # Should show error
        "Hello {{name}}, your VM is {{vm_config.name}}",
        "{{users[2].name}}"  # Should show error (index out of range)
    ]
    
    for template in test_templates:
        resolved = resolver._resolve_template_string(template)
        print(f"  '{template}' -> '{resolved}'")
    
    # Test convenience function
    print("\n=== Testing convenience function ===")
    resolved_via_function = resolve_workflow_templates(workflow_config, request_data)
    print("Resolved via convenience function:")
    print(json.dumps(resolved_via_function, indent=2))
    
    print("\n=== Test completed successfully! ===")

if __name__ == "__main__":
    test_template_resolver()
