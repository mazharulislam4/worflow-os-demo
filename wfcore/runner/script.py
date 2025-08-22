from pydantic import BaseModel
from typing import Literal, Dict, Any
import contextlib, io, subprocess, tempfile, os, json
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class ScriptConfig(BaseModel):
    language: Literal["python", "javascript", "bash", "node", "csharp"] = "python"
    code: str
    timeout: int = 60000
    environment: Dict[str, str] = {}

@register
class ScriptRunner(BaseRunner):
    tool_name = "Script"
    
    def run(self, jr: JobExecutionResult) -> None:
        cfg = ScriptConfig(**self.job.attributes)
        
        # Normalize language names
        language = cfg.language.lower()
        if language in ["node", "js"]:
            language = "javascript"
        
        self.log(jr, f"Executing {language} script...")
        
        try:
            if language == "python":
                result = self._run_python_script(cfg, jr)
            elif language == "javascript":
                result = self._run_javascript_script(cfg, jr)
            elif language == "bash":
                result = self._run_bash_script(cfg, jr)
            elif language == "csharp":
                result = self._run_csharp_script(cfg, jr)
            else:
                raise ValueError(f"Unsupported language: {cfg.language}")
            
            jr.result = result
            self.log(jr, f"Script executed successfully")
            
        except Exception as e:
            self.log(jr, f"Script execution failed: {str(e)}")
            raise
    
    def _run_python_script(self, cfg: ScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute Python script with context access"""
        buf = io.StringIO()
        error_buf = io.StringIO()
        
        # Enhanced context for Python scripts
        import builtins
        safe_globals = {
            "__builtins__": builtins.__dict__,  # Use full builtins for complete Python support
            "getResult": self.ctx.get_result,
            "json": json,
        }
        
        # Add commonly used modules without direct reference
        safe_globals["datetime"] = __import__("datetime")
        safe_globals["re"] = __import__("re")
        safe_globals["os"] = __import__("os")
        safe_globals["sys"] = __import__("sys")
        safe_globals["math"] = __import__("math")
        safe_globals["random"] = __import__("random")
        safe_globals["typing"] = __import__("typing")
        
        # Add common typing imports for convenience
        typing_module = __import__("typing")
        safe_globals["Dict"] = getattr(typing_module, "Dict", dict)
        safe_globals["List"] = getattr(typing_module, "List", list)
        safe_globals["Optional"] = getattr(typing_module, "Optional", None)
        safe_globals["Union"] = getattr(typing_module, "Union", None)
        safe_globals["Any"] = getattr(typing_module, "Any", None)
        
        safe_locals = {}
        
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(error_buf):
                exec(cfg.code, safe_globals, safe_locals)
            
            # Filter locals to exclude non-serializable objects
            serializable_locals = {}
            for k, v in safe_locals.items():
                if not k.startswith("_"):
                    try:
                        json.dumps(v)  # Test if serializable
                        serializable_locals[k] = v
                    except (TypeError, ValueError):
                        # Skip non-serializable objects
                        serializable_locals[k] = f"<non-serializable: {type(v).__name__}>"
            
            return {
                "language": "python",
                "stdout": buf.getvalue(),
                "stderr": error_buf.getvalue(),
                "locals": serializable_locals,
                "exit_code": 0
            }
        except Exception as e:
            return {
                "language": "python",
                "stdout": buf.getvalue(),
                "stderr": error_buf.getvalue() + str(e),
                "locals": {},
                "exit_code": 1,
                "error": str(e)
            }
    
    def _run_javascript_script(self, cfg: ScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute JavaScript script using Node.js"""
        # Get results from context safely
        results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Create safe context data for JavaScript (only serializable data)
        safe_context_data = {}
        for job_id, result in results.items():
            try:
                # Only include serializable data
                if result and hasattr(result, 'result') and result.result:
                    json.dumps(result.result)  # Test serialization
                    safe_context_data[job_id] = result.result
                else:
                    safe_context_data[job_id] = None
            except (TypeError, ValueError, AttributeError):
                # Skip non-serializable results
                safe_context_data[job_id] = None
        
        # Prepare JavaScript code with context injection
        js_code = f"""
// Context data from workflow
const context = {{
    results: {json.dumps(safe_context_data, default=str)}
}};

// Helper function to get results from previous jobs
function getResult(jobId) {{
    return context.results[jobId] || null;
}}

// Helper function to get all results
function getAllResults() {{
    return context.results;
}}

// Debug logging
console.log('Available job results:', Object.keys(context.results));

// User script
{cfg.code}
"""
        
        return self._execute_external_script(js_code, "node", cfg, "javascript")
    
    def _run_bash_script(self, cfg: ScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute Bash script"""
        # Prepare environment variables with context
        env_vars = os.environ.copy()
        env_vars.update(cfg.environment)
        
        # Add context as environment variables (JSON encoded)
        context_results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        env_vars["WF_CONTEXT"] = json.dumps(context_results, default=str)
        
        # Prepare bash script with context helpers
        bash_code = f"""#!/bin/bash
# Workflow context available in WF_CONTEXT environment variable
# Example: echo $WF_CONTEXT | jq '.some_job_id.result'

{cfg.code}
"""
        
        return self._execute_external_script(bash_code, "bash", cfg, "bash", env_vars)
    
    def _run_csharp_script(self, cfg: ScriptConfig, jr: JobExecutionResult) -> Dict[str, Any]:
        """Execute C# script using dotnet script"""
        # Get results from context safely
        results = self.ctx.get_results() if hasattr(self.ctx, 'get_results') else {}
        
        # Create safe context data for C# (only serializable data)
        safe_context_data = {}
        for job_id, result in results.items():
            try:
                # Only include serializable data
                if result and hasattr(result, 'result') and result.result:
                    json.dumps(result.result)  # Test serialization
                    safe_context_data[job_id] = result.result
                else:
                    safe_context_data[job_id] = None
            except (TypeError, ValueError, AttributeError):
                # Skip non-serializable results
                safe_context_data[job_id] = None
        
        # Prepare C# code with context injection
        context_json = json.dumps(safe_context_data, default=str)
        
        # Extract using statements from user code and move them to top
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
        user_using_statements = '\n'.join(using_statements)
        
        # Remove duplicate using statements
        default_usings = ['using System;', 'using System.Collections.Generic;', 'using Newtonsoft.Json;']
        filtered_user_usings = []
        for using in using_statements:
            if using.strip() not in default_usings:
                filtered_user_usings.append(using)
        
        user_using_statements = '\n'.join(filtered_user_usings)
        
        csharp_code = f"""#r "nuget: Newtonsoft.Json"

using System;
using System.Collections.Generic;
using Newtonsoft.Json;
{user_using_statements}

// Context data from workflow
var contextJson = @"{context_json.replace('"', '""')}";
dynamic context = JsonConvert.DeserializeObject(contextJson);

// Helper function to get results from previous jobs
static dynamic GetResult(dynamic context, string jobId) {{
    try {{
        return context[jobId];
    }} catch {{
        return null;
    }}
}}

// User script starts here
{user_code_without_usings}
"""
        
        return self._execute_external_script(csharp_code, "dotnet", cfg, "csharp")
    
    def _execute_external_script(self, code: str, interpreter: str, cfg: ScriptConfig, 
                                language: str, env_vars: Dict[str, str] = None) -> Dict[str, Any]:
        """Execute script using external interpreter"""
        
        # Determine file extension
        extensions = {
            "node": ".js",
            "bash": ".sh",
            "python": ".py",
            "dotnet": ".csx"
        }
        
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(
                mode='w', 
                suffix=extensions.get(interpreter, ".txt"), 
                delete=False
            ) as temp_file:
                temp_file.write(code)
                temp_file_path = temp_file.name
            
            # Make bash scripts executable
            if interpreter == "bash":
                os.chmod(temp_file_path, 0o755)
            
            # Set up environment
            env = os.environ.copy()
            # Add .NET tools to PATH for C# scripts
            if interpreter == "dotnet":
                dotnet_tools_path = "/Users/mazharuislam/.dotnet/tools"
                if "PATH" in env:
                    env["PATH"] = f"{env['PATH']}:{dotnet_tools_path}"
                else:
                    env["PATH"] = dotnet_tools_path
            
            if env_vars:
                env.update(env_vars)
            env.update(cfg.environment)
            
            # Execute script
            timeout_seconds = max(1, cfg.timeout // 1000)
            
            if interpreter == "bash":
                cmd = ["bash", temp_file_path]
            elif interpreter == "node":
                cmd = ["node", temp_file_path]
            elif interpreter == "dotnet":
                cmd = ["/Users/mazharuislam/.dotnet/tools/dotnet-script", temp_file_path]
            else:
                cmd = [interpreter, temp_file_path]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=env
            )
            
            return {
                "language": language,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
                "command": " ".join(cmd)
            }
            
        except subprocess.TimeoutExpired:
            return {
                "language": language,
                "stdout": "",
                "stderr": f"Script execution timed out after {timeout_seconds} seconds",
                "exit_code": 124,  # Standard timeout exit code
                "error": "Timeout"
            }
        except FileNotFoundError as e:
            return {
                "language": language,
                "stdout": "",
                "stderr": f"Interpreter '{interpreter}' not found: {str(e)}",
                "exit_code": 127,  # Command not found
                "error": f"Interpreter not found: {interpreter}"
            }
        except Exception as e:
            return {
                "language": language,
                "stdout": "",
                "stderr": str(e),
                "exit_code": 1,
                "error": str(e)
            }
        finally:
            # Clean up temporary file
            try:
                if 'temp_file_path' in locals():
                    os.unlink(temp_file_path)
            except:
                pass
