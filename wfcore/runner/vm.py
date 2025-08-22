import docker
from docker.errors import NotFound, APIError, ImageNotFound
import json
import logging
import time
import uuid
from typing import Dict, Any, Optional
from pydantic import BaseModel
from ..base_runner import BaseRunner
from ..context import ExecutionContext
from ..registry import register
from ..schema import JobExecutionResult

logger = logging.getLogger(__name__)

class VMConfig(BaseModel):
    name: str = "default-vm"
    description: str = "Auto-generated VM"
    image: str = "ubuntu:22.04"
    ram: str = "512m"
    cpu: str = "1"
    ssd: str = "10g"
    ports: Dict[str, str] = {}
    environment: Dict[str, str] = {}
    volumes: Dict[str, str] = {}
    network: str = "bridge"
    command: list = ["sleep", "infinity"]
    host: str = "localhost"

@register
class VMRunner(BaseRunner):
    """
    Virtual Machine Runner using Docker containers
    Creates and manages virtual environments for applications
    """
    tool_name = "runVM"
    
    def run(self, jr: JobExecutionResult):
        """Run a Docker container as a VM simulation"""
        cfg = VMConfig(**self.job.attributes)
        self.log(jr, f"🚀 Starting VM: {cfg.name}")
        
        try:
            self.log(jr, f"🔍 Initializing Docker client...")
            import docker
            client = docker.from_env()
            
            # Test Docker connection
            client.ping()
            self.log(jr, f"✅ Docker daemon is running")
            
            # Pull image if not exists locally
            self.log(jr, f"📥 Pulling Docker image: {cfg.image}")
            try:
                # Check if image exists locally
                try:
                    local_image = client.images.get(cfg.image)
                    self.log(jr, f"✅ Image {cfg.image} found locally")
                except ImageNotFound:
                    self.log(jr, f"📥 Image not found locally, pulling from registry...")
                    client.images.pull(cfg.image)
                    self.log(jr, f"✅ Image {cfg.image} pulled successfully")
                    
            except Exception as pull_error:
                self.log(jr, f"❌ Failed to pull image {cfg.image}: {pull_error}")
                raise Exception(f"Cannot pull required Docker image: {cfg.image}")
            
            # Convert port mapping to correct format for Docker
            port_mapping = {}
            if cfg.ports:
                for host_port, container_port in cfg.ports.items():
                    port_mapping[container_port] = host_port
                self.log(jr, f"🔗 Port mapping: {port_mapping}")
            
            # Remove existing container with same name if exists
            try:
                existing_container = client.containers.get(cfg.name)
                self.log(jr, f"🗑️ Removing existing container: {cfg.name}")
                existing_container.remove(force=True)
            except NotFound:
                pass  # Container doesn't exist, which is fine
            
            self.log(jr, f"🐳 Creating Docker container with image: {cfg.image}")
            
            # Create container with VM configuration
            container = client.containers.run(
                cfg.image,
                name=cfg.name,
                detach=True,
                ports=port_mapping if port_mapping else None,
                environment=cfg.environment,
                remove=False,  # Keep container for server deployment
                command=cfg.command if cfg.command else None
            )
            
            # Wait a moment for container to start
            import time
            time.sleep(2)
            
            # Get container details
            container.reload()
            container_id = container.id
            if not container_id:
                raise Exception("Failed to get container ID")
            
            # Get network information
            network_settings = container.attrs.get('NetworkSettings', {})
            ip_address = network_settings.get('IPAddress', 'N/A')
            
            vm_data = {
                "vm_id": container_id,  # Full container ID for server runner
                "container_id": container_id[:12],  # Short container ID for display
                "container_name": cfg.name,
                "image": cfg.image,
                "ports": cfg.ports,
                "environment": cfg.environment,
                "status": container.status,
                "created": container.attrs.get('Created', ''),
                "ip_address": ip_address,
                "mode": "docker"
            }
            
            # Store VM data in context for other jobs to use
            self.ctx.job_results[f"vm_{cfg.name}"] = vm_data
            
            # Set detailed result for WebSocket transmission
            jr.result = {
                "success": True,
                "mode": "docker",
                "vm_name": cfg.name,
                "container_id": container_id[:12],
                "full_container_id": container_id,
                "image": cfg.image,
                "status": container.status,
                "ports_mapped": cfg.ports,
                "environment_vars": len(cfg.environment),
                "ip_address": ip_address,
                "created_at": vm_data["created"],
                "message": f"VM {cfg.name} created successfully with Docker container {container_id[:12]}"
            }
            
            self.log(jr, f"✅ VM {cfg.name} started successfully with container ID: {container_id[:12]}")
            self.log(jr, f"🌐 Container IP: {ip_address}")
            
        except ImportError:
            self.log(jr, "❌ Docker library not installed")
            raise Exception("Docker library (docker) is required but not installed")
            
        except Exception as e:
            error_msg = str(e)
            self.log(jr, f"❌ Failed to create VM: {error_msg}")
            raise Exception(f"VM creation failed: {error_msg}")
