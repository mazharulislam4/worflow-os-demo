# VM and Server Runner Documentation

This documentation explains the new **VM** and **Server** runners that have been added to the workflow system, enabling you to create virtual machines and deploy applications within your workflows.

## Overview

The VM and Server runners provide infrastructure automation capabilities using Docker containers to simulate virtual machines. This allows you to:

- Create virtual machines with different operating systems
- Deploy various types of applications (Node.js, Python, Nginx, etc.)
- Manage multi-tier application deployments
- Test deployment scenarios in isolated environments

## VM Runner (`runVM`)

The VM Runner creates and manages virtual machines using Docker containers.

### Configuration

```json
{
  "id": "create-vm",
  "tool_name": "runVM",
  "attributes": {
    "vm_name": "my-server",
    "os_type": "ubuntu",
    "os_version": "20.04",
    "cpu_cores": 2,
    "memory_mb": 1024,
    "disk_gb": 10,
    "network_ports": [80, 443, 3000],
    "environment": {
      "CUSTOM_VAR": "value"
    },
    "auto_start": true
  }
}
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `vm_name` | string | "default-vm" | Unique name for the VM |
| `os_type` | string | "ubuntu" | Operating system (ubuntu, centos, alpine) |
| `os_version` | string | "20.04" | OS version |
| `cpu_cores` | integer | 2 | Number of CPU cores |
| `memory_mb` | integer | 1024 | Memory in megabytes |
| `disk_gb` | integer | 10 | Disk space in gigabytes |
| `network_ports` | array | [22, 80] | Ports to expose |
| `environment` | object | {} | Environment variables |
| `auto_start` | boolean | true | Start VM immediately |

### Supported Operating Systems

1. **Ubuntu**: Latest Ubuntu LTS versions
2. **CentOS**: CentOS 7 and 8
3. **Alpine**: Lightweight Alpine Linux

### VM Lifecycle

1. **Creation**: Docker container is created with specified configuration
2. **Configuration**: OS is set up with required packages
3. **Network Setup**: Ports are exposed and mapped
4. **Storage**: Volume mounting for persistent data
5. **Start**: VM is started and made available

## Server Runner (`runServer`)

The Server Runner deploys applications to existing virtual machines.

### Configuration

```json
{
  "id": "deploy-app",
  "tool_name": "runServer",
  "attributes": {
    "vm_name": "my-server",
    "server_type": "web",
    "app_name": "my-app",
    "app_type": "node",
    "port": 3000,
    "environment": {
      "NODE_ENV": "production"
    },
    "auto_restart": true,
    "max_memory": "256m"
  }
}
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `vm_name` | string | "default-vm" | Target VM name |
| `server_type` | string | "web" | Server type (web, api, database) |
| `app_name` | string | "default-app" | Application name |
| `app_type` | string | "node" | Application type |
| `port` | integer | 3000 | Port to run on |
| `environment` | object | {} | Environment variables |
| `auto_restart` | boolean | true | Auto-restart on failure |
| `max_memory` | string | "256m" | Memory limit |

### Supported Application Types

#### 1. Node.js (`node`)
- Creates Express.js application
- Installs Node.js and npm
- Provides health check endpoints
- Auto-starts with process management

**Example endpoints:**
- `http://localhost:3000/` - Main application
- `http://localhost:3000/health` - Health check
- `http://localhost:3000/info` - Application info

#### 2. Python (`python`)
- Creates Flask application
- Installs Python 3 and pip
- Provides health check endpoints
- Auto-starts with process management

**Example endpoints:**
- `http://localhost:5000/` - Main application
- `http://localhost:5000/health` - Health check
- `http://localhost:5000/info` - Application info

#### 3. Nginx (`nginx`)
- Installs and configures Nginx
- Creates custom index page
- Provides health check endpoint
- Auto-starts as service

**Example endpoints:**
- `http://localhost:80/` - Web server
- `http://localhost:80/health` - Health check

#### 4. Simple HTTP Server (`simple`)
- Creates Python HTTP server
- Minimal configuration
- JSON API responses
- Quick deployment option

**Example endpoints:**
- `http://localhost:8000/` - Main server
- `http://localhost:8000/health` - Health check

## Workflow Integration

### Sequential Deployment

```json
{
  "jobs": [
    {
      "id": "create-vm",
      "tool_name": "runVM",
      "attributes": {
        "vm_name": "web-server",
        "os_type": "ubuntu"
      },
      "next": ["deploy-app"]
    },
    {
      "id": "deploy-app",
      "tool_name": "runServer",
      "attributes": {
        "vm_name": "web-server",
        "app_type": "node",
        "port": 3000
      },
      "next": ["end"]
    }
  ]
}
```

### Multi-VM Deployment

```json
{
  "jobs": [
    {
      "id": "create-web-vm",
      "tool_name": "runVM",
      "attributes": {
        "vm_name": "web-tier"
      },
      "next": ["create-db-vm"]
    },
    {
      "id": "create-db-vm", 
      "tool_name": "runVM",
      "attributes": {
        "vm_name": "db-tier"
      },
      "next": ["deploy-web", "deploy-db"]
    }
  ]
}
```

## Context Integration

### VM Information Storage

When a VM is created, information is stored in the workflow context:

```python
context.job_results["vm_{vm_name}"] = {
    "vm_id": "container_id",
    "vm_name": "my-server",
    "status": "running",
    "ip_address": "172.17.0.2",
    "ports": [80, 443, 3000],
    "created_at": 1234567890
}
```

### Server Information Storage

When a server is deployed, information is stored:

```python
context.job_results["server_{app_name}"] = {
    "server_id": "vm_app",
    "vm_name": "my-server",
    "app_name": "my-app",
    "status": "running",
    "port": 3000,
    "deployment_info": {...}
}
```

### Cross-Reference Usage

Later jobs can access this information:

```python
# In a script job
web_vm = context.job_results.get("vm_web-server")
if web_vm and web_vm["status"] == "running":
    print(f"Web server VM {web_vm['vm_id']} is running")

app_server = context.job_results.get("server_my-app")
if app_server:
    print(f"App server running on port {app_server['port']}")
```

## Best Practices

### 1. Resource Management
- Specify appropriate memory and CPU limits
- Use smaller VMs for development/testing
- Clean up resources when workflows complete

### 2. Port Management
- Avoid port conflicts between applications
- Use standard ports (80, 443, 3000, 5000, 8000)
- Document port usage in workflow descriptions

### 3. Environment Configuration
- Use environment variables for configuration
- Keep sensitive data in environment variables
- Use meaningful environment variable names

### 4. Error Handling
- Check VM status before deploying servers
- Handle deployment failures gracefully
- Provide clear error messages

### 5. Monitoring
- Use health check endpoints
- Monitor resource usage
- Log deployment status

## Troubleshooting

### Common Issues

#### 1. Docker Not Available
```
Error: Docker client not available
```
**Solution**: Ensure Docker is installed and running

#### 2. VM Not Found
```
Error: VM 'my-vm' not found in context
```
**Solution**: Ensure VM is created before deploying servers

#### 3. Port Already in Use
```
Error: Port 3000 already in use
```
**Solution**: Use different ports or stop conflicting services

#### 4. Memory Limits
```
Error: Container killed due to memory limit
```
**Solution**: Increase memory allocation or optimize application

### Debugging Tips

1. **Check VM Status**:
   ```python
   vm_info = context.job_results.get("vm_my-server")
   print(f"VM Status: {vm_info.get('status', 'unknown')}")
   ```

2. **Verify Deployment**:
   ```python
   server_info = context.job_results.get("server_my-app")
   print(f"Server Status: {server_info.get('status', 'unknown')}")
   ```

3. **Monitor Logs**:
   - VM logs are available in the workflow execution logs
   - Application logs are stored in `/app/{app_name}/app.log`

## Example Workflows

See `sample_vm_workflow.json` for a complete example that demonstrates:
- Creating multiple VMs
- Deploying different application types
- Multi-tier architecture setup
- Status checking and reporting

This workflow creates a realistic multi-tier deployment with web servers, APIs, and monitoring.
