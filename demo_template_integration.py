#!/usr/bin/env python
"""
Demo script for service request template integration
"""

import sys
import os
import django
import json
import uuid

# Add the project root to the Python path
sys.path.append('/Users/mazharuislam/works/Python project/wf-builder')

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from sm.models import ScRequests
from workflow_builder.models import Workflow

def create_demo_service_request():
    """Create a demo service request with sample data"""
    
    request_data = {
        "customer_name": "Acme Corporation",
        "project_code": "ACME-2025-001",
        "contact_email": "admin@acme.com",
        "vm_config": {
            "name": "acme-prod-web-01",
            "image": "ubuntu:22.04",
            "ram": "8GB",
            "cpu": "4",
            "disk": "100GB"
        },
        "application": {
            "name": "acme-portal",
            "type": "nodejs",
            "version": "18",
            "port": "3000",
            "repo": "https://github.com/acme/portal.git",
            "branch": "main"
        },
        "deployment": {
            "environment": "production",
            "ssl_enabled": True,
            "domain": "portal.acme.com",
            "backup_enabled": True
        },
        "team_members": [
            {
                "name": "Alice Johnson",
                "email": "alice@acme.com",
                "role": "DevOps Lead",
                "access_level": "admin"
            },
            {
                "name": "Bob Smith", 
                "email": "bob@acme.com",
                "role": "Developer",
                "access_level": "user"
            }
        ],
        "compliance": {
            "gdpr": True,
            "iso27001": True,
            "data_classification": "confidential"
        }
    }
    
    # Create the service request
    sc_request = ScRequests.objects.create(
        status='approved',
        request_data=request_data,
        notes="Demo service request for template testing"
    )
    
    print(f"✅ Created service request with ID: {sc_request.id}")
    print(f"📋 Request data keys: {list(request_data.keys())}")
    
    return sc_request

def create_demo_workflow():
    """Create a demo workflow with template strings"""
    
    workflow_data = {
        "jobs": {
            "start": {
                "type": "start",
                "attributes": {
                    "nodeId": "start"
                },
                "connections": [{"targetJobId": "create_vm", "condition": "out"}],
                "dependencies": []
            },
            "create_vm": {
                "type": "runVM",
                "attributes": {
                    "nodeId": "vm1",
                    "name": "{{vm_config.name}}",
                    "image": "{{vm_config.image}}",
                    "ram": "{{vm_config.ram}}",
                    "cpu": "{{vm_config.cpu}}",
                    "ssd": "{{vm_config.disk}}",
                    "description": "VM for {{customer_name}} - {{project_code}}",
                    "ports": {
                        "80": "80",
                        "443": "443", 
                        "{{application.port}}": "{{application.port}}"
                    },
                    "environment": {
                        "APP_NAME": "{{application.name}}",
                        "ENVIRONMENT": "{{deployment.environment}}",
                        "CUSTOMER": "{{customer_name}}",
                        "CONTACT": "{{contact_email}}"
                    }
                },
                "connections": [{"targetJobId": "deploy_app", "condition": "out"}],
                "dependencies": [{"sourceJobId": "start", "condition": "out"}]
            },
            "deploy_app": {
                "type": "runServer",
                "attributes": {
                    "nodeId": "server1",
                    "app_name": "{{application.name}}",
                    "app_type": "{{application.type}}",
                    "port": "{{application.port}}",
                    "vm_name": "{{vm_config.name}}",
                    "server_type": "{{deployment.environment}}"
                },
                "connections": [{"targetJobId": "setup_access", "condition": "out"}],
                "dependencies": [{"sourceJobId": "create_vm", "condition": "out"}]
            },
            "setup_access": {
                "type": "script",
                "attributes": {
                    "nodeId": "script1",
                    "language": "python",
                    "script": """# Setup access for team members
print('=== Setting up access for {{customer_name}} ===')
print('Project: {{project_code}}')
print('Environment: {{deployment.environment}}')
print()

# Team access setup
print('Team Members:')
admin_name = '{{team_members[0].name}}'
admin_email = '{{team_members[0].email}}'
admin_role = '{{team_members[0].role}}'
print(f'  Admin: {admin_name} ({admin_email}) - {admin_role}')

dev_name = '{{team_members[1].name}}'
dev_email = '{{team_members[1].email}}'
dev_role = '{{team_members[1].role}}'
print(f'  Developer: {dev_name} ({dev_email}) - {dev_role}')
print()

# Application info
print('Application Details:')
print(f'  Name: {{application.name}}')
print(f'  Type: {{application.type}} v{{application.version}}')
print(f'  Port: {{application.port}}')
print(f'  Repository: {{application.repo}}')
print()

# Deployment info
ssl_status = '{{deployment.ssl_enabled}}'
domain = '{{deployment.domain}}'
print(f'Deployment: https://{domain}' if ssl_status == 'True' else f'http://{domain}')
print(f'SSL Enabled: {ssl_status}')
print(f'Backup Enabled: {{deployment.backup_enabled}}')
print()

# Compliance
print('Compliance Requirements:')
print(f'  GDPR: {{compliance.gdpr}}')
print(f'  ISO27001: {{compliance.iso27001}}')
print(f'  Data Classification: {{compliance.data_classification}}')
"""
                },
                "connections": [{"targetJobId": "send_notification", "condition": "out"}],
                "dependencies": [{"sourceJobId": "deploy_app", "condition": "out"}]
            },
            "send_notification": {
                "type": "api_call",
                "attributes": {
                    "nodeId": "api1",
                    "url": "https://hooks.slack.com/services/demo/webhook",
                    "method": "POST",
                    "headers": {
                        "Content-Type": "application/json"
                    },
                    "body": {
                        "text": "🚀 Deployment completed for {{customer_name}}",
                        "blocks": [
                            {
                                "type": "section",
                                "text": {
                                    "type": "mrkdwn",
                                    "text": "*Deployment Completed*\\n*Customer:* {{customer_name}}\\n*Project:* {{project_code}}\\n*Application:* {{application.name}}\\n*Environment:* {{deployment.environment}}\\n*URL:* https://{{deployment.domain}}"
                                }
                            }
                        ]
                    }
                },
                "connections": [{"targetJobId": "end", "condition": "out"}],
                "dependencies": [{"sourceJobId": "setup_access", "condition": "out"}]
            },
            "end": {
                "type": "end",
                "attributes": {
                    "nodeId": "end"
                },
                "connections": [],
                "dependencies": [{"sourceJobId": "send_notification", "condition": "out"}]
            }
        }
    }
    
    # Create the workflow
    workflow = Workflow.objects.create(
        name="VM Deployment with Service Request Templates",
        description="Demo workflow that uses service request data via template strings",
        workflow_data=workflow_data
    )
    
    print(f"✅ Created workflow with ID: {workflow.id}")
    print(f"📊 Jobs defined: {list(workflow_data['jobs'].keys())}")
    
    return workflow

def print_execution_instructions(sc_request, workflow):
    """Print instructions for executing the workflow"""
    
    print("\n" + "="*60)
    print("🚀 EXECUTION INSTRUCTIONS")
    print("="*60)
    
    print(f"\n1. Execute via API:")
    print(f"   curl -X POST http://localhost:8000/api/workflows/{workflow.id}/execute/ \\")
    print(f"     -H 'Content-Type: application/json' \\")
    print(f"     -d '{{\"sc_request_id\": \"{sc_request.id}\"}}'")
    
    print(f"\n2. Or create and execute in one call:")
    print(f"   curl -X POST http://localhost:8000/api/workflows/create-from-json/ \\")
    print(f"     -H 'Content-Type: application/json' \\")
    print(f"     -d '{{")
    print(f"       \"name\": \"Demo Workflow\",")
    print(f"       \"execute\": true,")
    print(f"       \"sc_request_id\": \"{sc_request.id}\",")
    print(f"       \"workflow\": {{ ... }}")
    print(f"     }}'")
    
    print(f"\n3. WebSocket connection for real-time updates:")
    print(f"   ws://localhost:8000/ws/workflow/EXECUTION_ID/")
    
    print(f"\n4. View in browser:")
    print(f"   - Swagger UI: http://localhost:8000/swagger/")
    print(f"   - Frontend: http://localhost:3000/")
    
    print(f"\n📋 Service Request ID: {sc_request.id}")
    print(f"🔧 Workflow ID: {workflow.id}")

def main():
    """Main demo function"""
    
    print("🎬 Service Request Template Integration Demo")
    print("=" * 50)
    
    # Create demo service request
    print("\n📝 Creating demo service request...")
    sc_request = create_demo_service_request()
    
    # Create demo workflow
    print("\n🔧 Creating demo workflow with templates...")
    workflow = create_demo_workflow()
    
    # Show sample template resolution
    print("\n🔍 Sample template resolutions:")
    from wfcore.template_resolver import TemplateResolver
    
    resolver = TemplateResolver(sc_request.request_data)
    samples = [
        "{{customer_name}}",
        "{{vm_config.name}}",
        "{{application.name}}",
        "{{team_members[0].name}}",
        "{{deployment.domain}}"
    ]
    
    for template in samples:
        resolved = resolver._resolve_template_string(template)
        print(f"  {template:<25} → {resolved}")
    
    # Print execution instructions
    print_execution_instructions(sc_request, workflow)
    
    print(f"\n✅ Demo setup completed!")
    print(f"💡 The workflow will create a VM named '{sc_request.request_data['vm_config']['name']}'")
    print(f"💡 And deploy application '{sc_request.request_data['application']['name']}'")
    print(f"💡 All using data from service request {sc_request.id}")

if __name__ == "__main__":
    main()
