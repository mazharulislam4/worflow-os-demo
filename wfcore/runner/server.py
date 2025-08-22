import docker
from docker.errors import NotFound, APIError
import json
import logging
import time
import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

logger = logging.getLogger(__name__)

class ServerConfig(BaseModel):
    vm_name: str = "default-vm"
    server_type: str = "web"
    app_name: str = "default-app"
    app_type: str = "node"  # node, python, nginx, simple
    port: int = 3000
    environment: Dict[str, str] = {}
    auto_restart: bool = True
    max_memory: str = "256m"

@register
class ServerRunner(BaseRunner):
    """
    Server Runner for deploying applications to VMs
    Manages application deployment, configuration, and monitoring
    """
    tool_name = "runServer"
    
    def run(self, jr: JobExecutionResult) -> None:
        """
        Deploy and run server applications on VMs using Docker
        """
        # Parse configuration
        cfg = ServerConfig(**self.job.attributes)
        
        self.log(jr, f"🚀 Deploying {cfg.server_type} server: {cfg.app_name}")
        self.log(jr, f"🎯 Target VM: {cfg.vm_name}")
        self.log(jr, f"🔧 Application type: {cfg.app_type}")
        
        # Get VM information from context
        vm_info = self.ctx.job_results.get(f"vm_{cfg.vm_name}")
        if not vm_info:
            self.log(jr, f"❌ VM '{cfg.vm_name}' not found in context. Please create VM first.")
            jr.error = f"VM '{cfg.vm_name}' not found"
            jr.status = 'failed'
            return
        
        try:
            self.log(jr, f"🔍 Initializing Docker client...")
            docker_client = docker.from_env()
            docker_client.ping()
            self.log(jr, f"✅ Docker daemon is running")
            
            # Get the target container
            self.log(jr, f"🔍 Looking for VM container: {vm_info['vm_id']}")
            try:
                target_container = docker_client.containers.get(vm_info['vm_id'])
                self.log(jr, f"✅ Found VM container: {target_container.name}")
                
                if target_container.status != 'running':
                    self.log(jr, f"⚠️ VM container is {target_container.status}, starting it...")
                    target_container.start()
                    # Wait for container to start
                    import time
                    time.sleep(2)
                    target_container.reload()
                
                if target_container.status != 'running':
                    self.log(jr, f"❌ VM '{cfg.vm_name}' failed to start")
                    jr.error = f"VM '{cfg.vm_name}' is not running"
                    jr.status = 'failed'
                    return
                    
            except NotFound:
                self.log(jr, f"❌ VM container '{cfg.vm_name}' not found")
                jr.error = f"VM container '{cfg.vm_name}' not found"
                jr.status = 'failed'
                return
            
            # Deploy based on application type
            deployment_result = self._deploy_application(target_container, cfg, jr)
            
            # Store server info in context
            import time
            server_info = {
                'server_id': f"{cfg.vm_name}_{cfg.app_name}",
                'vm_name': cfg.vm_name,
                'app_name': cfg.app_name,
                'server_type': cfg.server_type,
                'app_type': cfg.app_type,
                'port': cfg.port,
                'status': 'running',
                'deployment_info': deployment_result,
                'created_at': time.time(),
                'mode': 'docker'
            }
            
            self.ctx.job_results[f"server_{cfg.app_name}"] = server_info
            
            self.log(jr, f"✅ Server '{cfg.app_name}' deployed successfully!")
            
            jr.result = {
                'success': True,
                'mode': 'docker',
                'server_info': server_info,
                'message': f"Server '{cfg.app_name}' deployed successfully on VM '{cfg.vm_name}' using Docker",
                'deployment_details': deployment_result
            }
            jr.status = 'completed'
            
        except ImportError:
            self.log(jr, "❌ Docker library not installed")
            jr.error = "Docker library (docker) is required but not installed"
            jr.status = 'failed'
            
        except Exception as e:
            error_msg = f"Server deployment failed: {e}"
            self.log(jr, f"❌ {error_msg}")
            jr.error = error_msg
            jr.status = 'failed'
    
    def _deploy_application(self, container, cfg: ServerConfig, jr: JobExecutionResult):
        """Deploy application based on type and configuration"""
        deployment_info = {
            'method': 'docker',
            'app_type': cfg.app_type,
            'commands_executed': [],
            'files_created': [],
            'services_started': []
        }
        
        try:
            if cfg.app_type == 'node':
                return self._create_node_app(container, cfg, deployment_info, jr)
            elif cfg.app_type == 'python':
                return self._create_python_app(container, cfg, deployment_info, jr)
            elif cfg.app_type == 'nginx':
                return self._create_nginx_server(container, cfg, deployment_info, jr)
            else:
                return self._create_simple_server(container, cfg, deployment_info, jr)
                
        except Exception as e:
            deployment_info['error'] = str(e)
            raise e
    
    def _create_node_app(self, container, cfg: ServerConfig, deployment_info, jr):
        """Create a simple Node.js application"""
        self.log(jr, f"📦 Installing Node.js and creating app...")
        
        # Install Node.js
        setup_commands = [
            'apt-get update',
            'curl -fsSL https://deb.nodesource.com/setup_18.x | bash -',
            'apt-get install -y nodejs'
        ]
        
        for cmd in setup_commands:
            container.exec_run(cmd)
            deployment_info['commands_executed'].append(cmd)
        
        # Create app directory
        container.exec_run(['mkdir', '-p', f'/app/{cfg.app_name}'])
        
        # Create package.json
        package_json = {
            "name": cfg.app_name,
            "version": "1.0.0",
            "description": f"Auto-generated {cfg.app_name} application",
            "main": "server.js",
            "scripts": {"start": "node server.js"},
            "dependencies": {"express": "^4.18.0"}
        }
        
        # Create server.js
        server_js = f'''
const express = require('express');
const app = express();
const port = {cfg.port};

app.get('/', (req, res) => {{
    res.json({{
        message: 'Hello from {cfg.app_name}!',
        timestamp: new Date().toISOString(),
        app: '{cfg.app_name}',
        type: 'Node.js Express Server',
        status: 'running',
        port: {cfg.port}
    }});
}});

app.get('/health', (req, res) => {{
    res.json({{ status: 'healthy', uptime: process.uptime() }});
}});

app.listen(port, '0.0.0.0', () => {{
    console.log(`🚀 {cfg.app_name} server running on port ${{port}}`);
}});
'''
        
        # Write files to container
        container.exec_run(['bash', '-c', f'echo \'{json.dumps(package_json)}\' > /app/{cfg.app_name}/package.json'])
        container.exec_run(['bash', '-c', f'cat > /app/{cfg.app_name}/server.js << \'EOF\'\n{server_js}\nEOF'])
        
        deployment_info['files_created'].extend([
            f'/app/{cfg.app_name}/package.json',
            f'/app/{cfg.app_name}/server.js'
        ])
        
        # Install dependencies and start
        self.log(jr, f"📦 Installing npm dependencies...")
        container.exec_run(['bash', '-c', f'cd /app/{cfg.app_name} && npm install'])
        
        self.log(jr, f"🚀 Starting Node.js server on port {cfg.port}...")
        container.exec_run(['bash', '-c', f'cd /app/{cfg.app_name} && nohup npm start > app.log 2>&1 &'])
        
        deployment_info['commands_executed'].extend([
            f'cd /app/{cfg.app_name} && npm install',
            f'cd /app/{cfg.app_name} && npm start'
        ])
        deployment_info['services_started'].append(f'{cfg.app_name}-node-server')
        deployment_info['endpoints'] = [
            f'http://localhost:{cfg.port}/',
            f'http://localhost:{cfg.port}/health'
        ]
        
        return deployment_info
    
    def _create_python_app(self, container, cfg: ServerConfig, deployment_info, jr):
        """Create a simple Python Flask application"""
        self.log(jr, f"🐍 Installing Python and creating Flask app...")
        
        # Install Python and Flask
        setup_commands = [
            'apt-get update',
            'apt-get install -y python3 python3-pip',
            'pip3 install flask'
        ]
        
        for cmd in setup_commands:
            container.exec_run(cmd)
            deployment_info['commands_executed'].append(cmd)
        
        # Create app directory
        container.exec_run(['mkdir', '-p', f'/app/{cfg.app_name}'])
        
        # Create Flask app
        flask_app = f'''
from flask import Flask, jsonify
import time

app = Flask(__name__)

@app.route('/')
def hello():
    return jsonify({{
        'message': 'Hello from {cfg.app_name}!',
        'timestamp': time.time(),
        'app': '{cfg.app_name}',
        'type': 'Python Flask Server',
        'status': 'running',
        'port': {cfg.port}
    }})

@app.route('/health')
def health():
    return jsonify({{'status': 'healthy', 'uptime': time.time()}})

if __name__ == '__main__':
    print(f"🚀 {cfg.app_name} server starting on port {cfg.port}")
    app.run(host='0.0.0.0', port={cfg.port}, debug=False)
'''
        
        # Write Flask app to container
        container.exec_run(['bash', '-c', f'cat > /app/{cfg.app_name}/app.py << \'EOF\'\n{flask_app}\nEOF'])
        
        deployment_info['files_created'].append(f'/app/{cfg.app_name}/app.py')
        
        # Start Flask app
        self.log(jr, f"🚀 Starting Flask server on port {cfg.port}...")
        container.exec_run(['bash', '-c', f'cd /app/{cfg.app_name} && nohup python3 app.py > app.log 2>&1 &'])
        
        deployment_info['services_started'].append(f'{cfg.app_name}-flask-server')
        deployment_info['endpoints'] = [
            f'http://localhost:{cfg.port}/',
            f'http://localhost:{cfg.port}/health'
        ]
        
        return deployment_info
    
    def _create_nginx_server(self, container, cfg: ServerConfig, deployment_info, jr):
        """Create and configure Nginx server"""
        self.log(jr, f"🌐 Installing and configuring Nginx...")
        
        # Install Nginx
        setup_commands = [
            'apt-get update',
            'apt-get install -y nginx'
        ]
        
        for cmd in setup_commands:
            container.exec_run(cmd)
            deployment_info['commands_executed'].append(cmd)
        
        # Create custom index page
        index_html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>{cfg.app_name}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f4f4f4; }}
        .container {{ background: white; padding: 20px; border-radius: 8px; }}
        .header {{ color: #333; border-bottom: 3px solid #4CAF50; }}
        .status {{ color: #4CAF50; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <h1 class="header">🌐 {cfg.app_name}</h1>
        <p><strong>Server Type:</strong> Nginx Web Server</p>
        <p><strong>Status:</strong> <span class="status">Running</span></p>
        <p><strong>Port:</strong> {cfg.port}</p>
        <p>✅ Your Nginx server is successfully running!</p>
    </div>
</body>
</html>
'''
        
        # Write custom page and start Nginx
        container.exec_run(['bash', '-c', f'cat > /var/www/html/index.html << \'EOF\'\n{index_html}\nEOF'])
        container.exec_run(['nginx', '-g', 'daemon off;'], detach=True)
        
        self.log(jr, f"🚀 Nginx server started on port {cfg.port}")
        
        deployment_info['files_created'].append('/var/www/html/index.html')
        deployment_info['services_started'].append('nginx')
        deployment_info['endpoints'] = [f'http://localhost:{cfg.port}/']
        
        return deployment_info
    
    def _create_simple_server(self, container, cfg: ServerConfig, deployment_info, jr):
        """Create a simple HTTP server"""
        self.log(jr, f"🔧 Creating simple HTTP server...")
        
        # Create simple Python HTTP server
        server_script = f'''
import http.server
import socketserver
import json
from datetime import datetime

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {{
                'message': 'Hello from {cfg.app_name}!',
                'timestamp': datetime.now().isoformat(),
                'app': '{cfg.app_name}',
                'type': 'Simple HTTP Server',
                'status': 'running',
                'port': {cfg.port}
            }}
            self.wfile.write(json.dumps(response).encode())
        else:
            super().do_GET()

PORT = {cfg.port}
with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
    print(f"🚀 {cfg.app_name} serving on port {{PORT}}")
    httpd.serve_forever()
'''
        
        # Write and start server
        container.exec_run(['mkdir', '-p', f'/app/{cfg.app_name}'])
        container.exec_run(['bash', '-c', f'cat > /app/{cfg.app_name}/server.py << \'EOF\'\n{server_script}\nEOF'])
        container.exec_run(['bash', '-c', f'cd /app/{cfg.app_name} && nohup python3 server.py > app.log 2>&1 &'])
        
        self.log(jr, f"🚀 Simple server started on port {cfg.port}")
        
        deployment_info['files_created'].append(f'/app/{cfg.app_name}/server.py')
        deployment_info['services_started'].append(f'{cfg.app_name}-http-server')
        deployment_info['endpoints'] = [f'http://localhost:{cfg.port}/']
        
        return deployment_info
