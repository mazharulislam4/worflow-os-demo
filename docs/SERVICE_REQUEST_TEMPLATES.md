# Service Request Template Integration Documentation

## Overview

The workflow execution system now supports **template strings** that can dynamically pull data from service requests (`sc_requests` model). This allows workflows to be data-driven and reusable across different service requests.

## Key Features

- ✅ **Template String Support**: Use `{{field_name}}` syntax in any job attribute
- ✅ **Nested Field Access**: Access nested data with `{{user.profile.email}}`
- ✅ **Array Indexing**: Access array elements with `{{items[0].name}}`
- ✅ **Complex Paths**: Support for `{{data.users[1].profile.settings.theme}}`
- ✅ **Error Handling**: Graceful handling of missing fields
- ✅ **Real-time Resolution**: Templates resolved before workflow execution

## How to Use

### 1. Create a Service Request with Data

First, create a service request through the SM app with request data:

```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "vm_config": {
    "name": "prod-server-01",
    "image": "ubuntu:22.04",
    "ram": "8GB",
    "cpu": "4"
  },
  "application": {
    "name": "my-web-app",
    "type": "nodejs",
    "port": "3000",
    "repo": "https://github.com/user/app.git"
  },
  "users": [
    {"name": "Alice", "role": "admin", "email": "alice@company.com"},
    {"name": "Bob", "role": "user", "email": "bob@company.com"}
  ],
  "deployment": {
    "environment": "production",
    "ssl": true,
    "domain": "myapp.company.com"
  }
}
```

### 2. Create Workflow with Template Strings

Create a workflow that uses template strings in job attributes:

```json
{
  "name": "VM Deployment with Templates",
  "description": "Deploy VM and application using service request data",
  "workflow": {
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
          "description": "VM for {{name}} - {{deployment.environment}}",
          "ports": {
            "80": "80",
            "443": "443",
            "{{application.port}}": "{{application.port}}"
          },
          "environment": {
            "APP_NAME": "{{application.name}}",
            "ENVIRONMENT": "{{deployment.environment}}",
            "OWNER_EMAIL": "{{email}}"
          }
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
          "server_type": "{{deployment.environment}}",
          "repo_url": "{{application.repo}}"
        }
      },
      "setup_users": {
        "type": "script",
        "attributes": {
          "nodeId": "script1",
          "language": "python",
          "script": "# Setup users from request data\nprint('Setting up users:')\nprint('Admin: {{users[0].name}} ({{users[0].email}})')\nprint('User: {{users[1].name}} ({{users[1].email}})')\nprint('App URL: https://{{deployment.domain}}')"
        }
      },
      "api_notification": {
        "type": "api_call",
        "attributes": {
          "nodeId": "api1",
          "url": "https://api.company.com/notifications",
          "method": "POST",
          "headers": {
            "Content-Type": "application/json"
          },
          "body": {
            "message": "Deployment completed for {{name}}",
            "app_name": "{{application.name}}",
            "environment": "{{deployment.environment}}",
            "url": "https://{{deployment.domain}}",
            "owner": "{{email}}"
          }
        }
      },
      "end": {
        "type": "end",
        "attributes": {
          "nodeId": "end"
        }
      }
    }
  }
}
```

### 3. Execute Workflow with Service Request ID

Execute the workflow by providing the `sc_request_id`:

#### Option A: Execute Existing Workflow

```bash
curl -X POST http://localhost:8000/api/workflows/{workflow_id}/execute/ \
  -H "Content-Type: application/json" \
  -d '{
    "sc_request_id": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

#### Option B: Create and Execute Workflow

```bash
curl -X POST http://localhost:8000/api/workflows/create-from-json/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "VM Deployment with Templates",
    "description": "Deploy VM and application using service request data",
    "execute": true,
    "sc_request_id": "550e8400-e29b-41d4-a716-446655440000",
    "workflow": {
      "jobs": {
        "start": {"type": "start", "attributes": {"nodeId": "start"}},
        "create_vm": {
          "type": "runVM",
          "attributes": {
            "nodeId": "vm1",
            "name": "{{vm_config.name}}",
            "image": "{{vm_config.image}}",
            "ram": "{{vm_config.ram}}"
          }
        }
      }
    }
  }'
```

## Template Syntax Reference

### Basic Field Access
```json
{
  "name": "{{field_name}}",
  "email": "{{user_email}}"
}
```

### Nested Object Access
```json
{
  "vm_name": "{{vm_config.name}}",
  "app_port": "{{application.settings.port}}",
  "theme": "{{user.profile.preferences.theme}}"
}
```

### Array Access
```json
{
  "admin_name": "{{users[0].name}}",
  "second_user_email": "{{users[1].email}}",
  "first_server_ip": "{{servers[0].ip_address}}"
}
```

### Complex Nested Arrays
```json
{
  "nested_value": "{{data.environments[0].servers[1].config.ssl}}"
}
```

### Mixed Content
```json
{
  "description": "VM {{vm_config.name}} for user {{name}} in {{deployment.environment}}",
  "url": "https://{{deployment.domain}}/{{application.name}}"
}
```

## Supported Job Types

All job types support template strings in their attributes:

### runVM (Virtual Machine)
```json
{
  "type": "runVM",
  "attributes": {
    "name": "{{vm_config.name}}",
    "image": "{{vm_config.image}}",
    "ram": "{{vm_config.ram}}",
    "cpu": "{{vm_config.cpu}}",
    "environment": {
      "OWNER": "{{email}}",
      "PROJECT": "{{project.name}}"
    }
  }
}
```

### runServer (Application Deployment)
```json
{
  "type": "runServer",
  "attributes": {
    "app_name": "{{application.name}}",
    "app_type": "{{application.type}}",
    "port": "{{application.port}}",
    "vm_name": "{{vm_config.name}}",
    "repo_url": "{{application.repo}}"
  }
}
```

### script (Script Execution)
```json
{
  "type": "script",
  "attributes": {
    "language": "python",
    "script": "print('Hello {{name}}!')\napp_name = '{{application.name}}'\nprint(f'Deploying {app_name}')"
  }
}
```

### api_call (API Requests)
```json
{
  "type": "api_call",
  "attributes": {
    "url": "{{api.base_url}}/{{api.endpoint}}",
    "method": "POST",
    "headers": {
      "Authorization": "Bearer {{api.token}}"
    },
    "body": {
      "user": "{{name}}",
      "email": "{{email}}",
      "app": "{{application.name}}"
    }
  }
}
```

## Error Handling

### Missing Fields
If a template field is not found in the request data:
```
{{missing_field}} → {MISSING:missing_field}
```

### Array Index Out of Bounds
If accessing an array index that doesn't exist:
```
{{users[5].name}} → {MISSING:users[5].name}
```

### Syntax Errors
If there's an error in template resolution:
```
{{invalid.path}} → {ERROR:invalid.path}
```

## WebSocket Real-time Updates

When executing workflows with templates:

1. **Template Resolution Status**: Get notified when templates are being resolved
2. **Detailed Job Results**: See resolved values in job execution results
3. **Error Reporting**: Real-time errors for template resolution issues

### WebSocket Events
```json
{
  "event_type": "status_update",
  "data": {
    "message": "Template strings resolved with request data"
  }
}
```

## Best Practices

### 1. Data Structure Design
```json
{
  "config": {
    "vm": {"name": "server-01", "ram": "8GB"},
    "app": {"name": "web-app", "port": "3000"}
  },
  "users": [
    {"name": "Admin", "role": "admin"},
    {"name": "User", "role": "user"}
  ]
}
```

### 2. Defensive Template Usage
Always provide fallback values in scripts:
```python
vm_name = "{{vm_config.name}}" or "default-vm"
port = "{{application.port}}" or "8080"
```

### 3. Validation in Workflows
Add validation steps to check resolved values:
```json
{
  "type": "script",
  "attributes": {
    "language": "python",
    "script": "vm_name = '{{vm_config.name}}'\nif vm_name.startswith('{MISSING:'):\n    raise ValueError('VM name not provided in request data')"
  }
}
```

### 4. Complex Data Structures
For complex nested data, use clear naming:
```json
{
  "infrastructure": {
    "production": {
      "vms": [
        {"name": "web-01", "type": "web"},
        {"name": "db-01", "type": "database"}
      ]
    }
  }
}
```

Access with: `{{infrastructure.production.vms[0].name}}`

## API Endpoints

### Execute Existing Workflow
```
POST /api/workflows/{id}/execute/
Content-Type: application/json

{
  "sc_request_id": "uuid-here"
}
```

### Create and Execute Workflow
```
POST /api/workflows/create-from-json/
Content-Type: application/json

{
  "name": "Workflow Name",
  "execute": true,
  "sc_request_id": "uuid-here",
  "workflow": { ... }
}
```

## Example: Complete VM Deployment Flow

1. **Service Request Data**:
```json
{
  "customer": "Acme Corp",
  "environment": "production",
  "vm_specs": {
    "name": "acme-prod-web",
    "image": "ubuntu:22.04",
    "ram": "16GB",
    "cpu": "8"
  },
  "application": {
    "name": "acme-portal",
    "type": "nodejs",
    "version": "18",
    "port": "3000"
  }
}
```

2. **Workflow Execution**:
- VM created with name: `acme-prod-web`
- Application deployed: `acme-portal`
- Environment variables set with customer data
- Real-time updates via WebSocket

3. **Result**:
- Fully deployed VM with customer-specific configuration
- Application running with resolved parameters
- Detailed execution logs with actual values
