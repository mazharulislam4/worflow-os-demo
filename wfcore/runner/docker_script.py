from pydantic import BaseModel
from typing import Literal, Dict, Any
import subprocess, tempfile, os, json
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class DockerScriptConfig(BaseModel):
    language: Literal["python", "javascript", "bash", "node", "csharp"] = "python"
    code: str
    timeout: int = 60000
    environment: Dict[str, str] = {}
    docker_image: str = None  # Optional custom Docker image
    docker_options: Dict[str, Any] = {}  # Additional Docker options

@register
class DockerScriptRunner(BaseRunner):
    tool_name = "Script"
    
    # Default Docker images for each language
    DEFAULT_IMAGES = {
        "python": "python:3.11-slim",
        "javascript": "node:18-alpine", 
        "node": "node:18-alpine",
        "bash": "alpine:3.18",
        "csharp": "mcr.microsoft.com/dotnet/sdk:8.0"
    }
    
    def run(self, jr: JobExecutionResult) -> None:
        cfg = DockerScriptConfig(**self.job.attributes)
        
        # Normalize language names
        language = cfg.language.lower()
        if language in ["node", "js"]:
            language = "javascript"
        
        self.log(jr, f"Executing {language} script in Docker container...")
        
        try:
            if language == "python":
                result = self._run_python_docker_script(cfg, jr)
            elif language == "javascript":
                result = self._run_javascript_docker_script(cfg, jr)
            elif language == "bash":
                result = self._run_bash_docker_script(cfg, jr)
            elif language == "csharp":
                result = self._run_csharp_docker_script(cfg, jr)
            else:
                raise ValueError(f"Unsupported language: {cfg.language}")
            
            jr.result = result
            self.log(jr, f"Docker script executed successfully")
            
        except Exception as e:
            self.log(jr, f"Docker script execution failed: {str(e)}")
            raise
    
    def _run_python_docker_script(self, cfg: DockerScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute Python script in Docker container"""
        # Get context data for injection
        context_results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Prepare Python code with context injection
        python_code = f"""
import json
import sys
import traceback

# Context data from workflow
context_data = {json.dumps(context_results, default=str)}

def getResult(job_id):
    \"\"\"Get result from previous job\"\"\"
    return context_data.get(job_id)

def getAllResults():
    \"\"\"Get all workflow results\"\"\"
    return context_data

# Common imports
import datetime
import re
import os
import math
import random
from typing import Dict, List, Optional, Union, Any

try:
    # User script
{self._indent_code(cfg.code, 4)}
except Exception as e:
    print(f"Error: {{e}}", file=sys.stderr)
    traceback.print_exc()
    sys.exit(1)
"""
        
        docker_image = cfg.docker_image or self.DEFAULT_IMAGES["python"]
        return self._execute_docker_script(python_code, docker_image, "python", cfg, "python")
    
    def _run_javascript_docker_script(self, cfg: DockerScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute JavaScript script in Docker container"""
        # Get context data for injection
        context_results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Prepare JavaScript code with context injection
        js_code = f"""
// Context data from workflow
const contextData = {json.dumps(context_results, default=str)};

// Helper functions
function getResult(jobId) {{
    return contextData[jobId] || null;
}}

function getAllResults() {{
    return contextData;
}}

console.log('Available job results:', Object.keys(contextData));

try {{
    // User script
{self._indent_code(cfg.code, 4)}
}} catch (error) {{
    console.error('Error:', error.message);
    process.exit(1);
}}
"""
        
        docker_image = cfg.docker_image or self.DEFAULT_IMAGES["javascript"]
        return self._execute_docker_script(js_code, docker_image, "node", cfg, "javascript")
    
    def _run_bash_docker_script(self, cfg: DockerScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute Bash script in Docker container"""
        # Get context data for injection
        context_results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Prepare bash script with context helpers
        bash_code = f"""#!/bin/bash
set -e

# Context data from workflow (as JSON string)
export WF_CONTEXT='{json.dumps(context_results, default=str)}'

# Helper function to get job result
get_result() {{
    echo "$WF_CONTEXT" | jq -r ".$1 // null"
}}

# Install jq if not available (Alpine Linux)
if ! command -v jq &> /dev/null; then
    apk add --no-cache jq bash
fi

# User script
{cfg.code}
"""
        
        docker_image = cfg.docker_image or self.DEFAULT_IMAGES["bash"]
        return self._execute_docker_script(bash_code, docker_image, "bash", cfg, "bash")
    
    def _run_csharp_docker_script(self, cfg: DockerScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute C# script in Docker container"""
        # Get context data for injection
        context_results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Extract using statements from user code
        user_code_lines = cfg.code.split('\n')
        using_statements = []
        other_code_lines = []
        
        for line in user_code_lines:
            stripped_line = line.strip()
            if stripped_line.startswith('using ') and not stripped_line.startswith('using ('):
                using_statements.append(line)
            else:
                other_code_lines.append(line)
        
        user_code_without_usings = '\n'.join(other_code_lines)
        
        # Remove duplicate using statements
        default_usings = ['using System;', 'using System.Collections.Generic;', 'using Newtonsoft.Json;']
        filtered_user_usings = []
        for using in using_statements:
            if using.strip() not in default_usings:
                filtered_user_usings.append(using)
        
        user_using_statements = '\n'.join(filtered_user_usings)
        context_json = json.dumps(context_results, default=str)
        
        # Prepare C# script
        csharp_code = f"""#!/usr/bin/env dotnet-script
#r "nuget: Newtonsoft.Json, 13.0.3"

using System;
using System.Collections.Generic;
using Newtonsoft.Json;
{user_using_statements}

try {{
    // Context data from workflow
    var contextJson = @"{context_json.replace('"', '""')}";
    dynamic context = JsonConvert.DeserializeObject(contextJson);
    
    // Helper function to get results from previous jobs
    dynamic GetResult(string jobId) {{
        try {{
            return context[jobId];
        }} catch {{
            return null;
        }}
    }}
    
    // User script
{self._indent_code(user_code_without_usings, 4)}
}} catch (Exception ex) {{
    Console.Error.WriteLine($"Error: {{ex.Message}}");
    Environment.Exit(1);
}}
"""
        
        docker_image = cfg.docker_image or self.DEFAULT_IMAGES["csharp"]
        return self._execute_docker_script(csharp_code, docker_image, "dotnet-script", cfg, "csharp")
    
    def _execute_docker_script(self, code: str, docker_image: str, interpreter: str, 
                              cfg: DockerScriptConfig, language: str) -> Dict[str, Any]:
        """Execute script in Docker container"""
        
        # File extensions
        extensions = {
            "python": ".py",
            "node": ".js", 
            "bash": ".sh",
            "dotnet-script": ".csx"
        }
        
        try:
            # Create temporary file for the script in current directory to avoid macOS Docker mounting issues
            import tempfile
            import os
            
            # Use current working directory for temp files (better Docker compatibility on macOS)
            temp_dir = os.getcwd()
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix=extensions.get(interpreter, ".txt"),
                dir=temp_dir,
                delete=False
            ) as temp_file:
                temp_file.write(code)
                temp_file_path = temp_file.name
            
            # Debug: Log file contents and path
            print(f"DEBUG: Created temp file: {temp_file_path}")
            print(f"DEBUG: File size: {os.path.getsize(temp_file_path)} bytes")
            with open(temp_file_path, 'r') as f:
                content = f.read()
                print(f"DEBUG: File content (first 200 chars): {content[:200]}...")
            
            # Make script executable for bash
            if interpreter == "bash":
                os.chmod(temp_file_path, 0o755)
            
            # Prepare Docker command
            timeout_seconds = max(1, cfg.timeout // 1000)
            container_script_path = f"/tmp/script{extensions.get(interpreter, '.txt')}"
            
            # Build Docker run command
            docker_cmd = [
                "docker", "run", "--rm",
                "-v", f"{temp_file_path}:{container_script_path}",
                "--memory", "512m",   # Memory limit
                "--cpus", "1.0",      # CPU limit
            ]
            
            # Add network restrictions (except for C# which needs NuGet access)
            if language != "csharp":
                docker_cmd.extend(["--network", "none"])  # No network access for security
            
            # Add environment variables
            for key, value in cfg.environment.items():
                docker_cmd.extend(["-e", f"{key}={value}"])
            
            # Add any custom Docker options
            if cfg.docker_options:
                for key, value in cfg.docker_options.items():
                    if isinstance(value, bool) and value:
                        docker_cmd.append(f"--{key}")
                    elif not isinstance(value, bool):
                        docker_cmd.extend([f"--{key}", str(value)])
            
            # Add image and command
            docker_cmd.append(docker_image)
            
            # Determine execution command based on language
            if interpreter == "python":
                docker_cmd.extend(["python", container_script_path])
            elif interpreter == "node":
                docker_cmd.extend(["node", container_script_path])
            elif interpreter == "bash":
                docker_cmd.extend(["bash", container_script_path])
            elif interpreter == "dotnet-script":
                # Install dotnet-script tool and run
                docker_cmd.extend(["sh", "-c", 
                    f"dotnet tool install -g dotnet-script && "
                    f"export PATH=\"$PATH:/root/.dotnet/tools\" && "
                    f"dotnet-script {container_script_path}"])
            
            # Execute Docker container
            result = subprocess.run(
                docker_cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds
            )
            
            return {
                "language": language,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
                "docker_image": docker_image,
                "command": " ".join(docker_cmd[:10]) + "..." if len(docker_cmd) > 10 else " ".join(docker_cmd)
            }
            
        except subprocess.TimeoutExpired:
            # Kill any running containers
            try:
                subprocess.run(["docker", "ps", "-q", "--filter", f"ancestor={docker_image}"], 
                             capture_output=True, timeout=5)
            except:
                pass
                
            return {
                "language": language,
                "stdout": "",
                "stderr": f"Docker script execution timed out after {timeout_seconds} seconds",
                "exit_code": 124,
                "docker_image": docker_image,
                "error": "Timeout"
            }
        except FileNotFoundError:
            return {
                "language": language,
                "stdout": "",
                "stderr": "Docker not found. Please install Docker to use DockerScript runner.",
                "exit_code": 127,
                "docker_image": docker_image,
                "error": "Docker not found"
            }
        except Exception as e:
            return {
                "language": language,
                "stdout": "",
                "stderr": f"Docker execution error: {str(e)}",
                "exit_code": 1,
                "docker_image": docker_image,
                "error": str(e)
            }
        finally:
            # Clean up temporary file
            try:
                if 'temp_file_path' in locals():
                    os.unlink(temp_file_path)
            except:
                pass
    
    def _indent_code(self, code: str, spaces: int) -> str:
        """Indent code by specified number of spaces"""
        indent = " " * spaces
        return "\n".join(indent + line if line.strip() else line for line in code.split("\n"))
