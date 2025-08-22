# wfcore/runner/apicall.py
from pydantic import BaseModel, HttpUrl
from typing import Any, Dict, Optional, Union
import requests
import json
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class APICallConfig(BaseModel):
    url: HttpUrl
    method: str = "GET"
    headers: Dict[str, str] = {}
    body: Optional[Union[str, Dict[str, Any]]] = None
    timeout: int = 30000
    retries: int = 3
    continueOnError: bool = False

@register
class APICallRunner(BaseRunner):
    tool_name = "APICall"
    
    def run(self, jr: JobExecutionResult) -> None:
        cfg = APICallConfig(**self.job.attributes)
        
        # Convert timeout from milliseconds to seconds
        timeout_seconds = max(1, cfg.timeout // 1000)
        
        self.log(jr, f"Making {cfg.method.upper()} request to {cfg.url}")
        self.log(jr, f"Headers: {cfg.headers}")
        if cfg.body:
            self.log(jr, f"Body: {cfg.body}")
        
        last_error = None
        
        # Retry logic
        for attempt in range(cfg.retries + 1):
            try:
                if attempt > 0:
                    self.log(jr, f"Retry attempt {attempt}/{cfg.retries}")
                
                # Prepare request data
                request_kwargs = {
                    'method': cfg.method.upper(),
                    'url': str(cfg.url),
                    'headers': cfg.headers,
                    'timeout': timeout_seconds
                }
                
                # Handle request body
                if cfg.body:
                    if isinstance(cfg.body, str):
                        # Try to parse as JSON first
                        try:
                            parsed_body = json.loads(cfg.body)
                            request_kwargs['json'] = parsed_body
                        except json.JSONDecodeError:
                            # If not JSON, send as text
                            request_kwargs['data'] = cfg.body
                    elif isinstance(cfg.body, dict):
                        request_kwargs['json'] = cfg.body
                    else:
                        request_kwargs['data'] = str(cfg.body)
                
                # Make the request
                response = requests.request(**request_kwargs)
                
                # Log response
                self.log(jr, f"Response: {response.status_code} {response.reason}")
                self.log(jr, f"Response headers: {dict(response.headers)}")
                
                # Parse response data
                response_data = self._parse_response(response)
                
                # Check if request was successful
                if response.ok:
                    jr.result = {
                        "statusCode": response.status_code,
                        "status": "success",
                        "data": response_data,
                        "headers": dict(response.headers),
                        "url": str(cfg.url),
                        "method": cfg.method.upper(),
                        "attempts": attempt + 1
                    }
                    self.log(jr, f"API call successful after {attempt + 1} attempt(s)")
                    return
                else:
                    error_msg = f"HTTP {response.status_code}: {response.reason}"
                    self.log(jr, error_msg)
                    
                    if not cfg.continueOnError and attempt >= cfg.retries:
                        jr.result = {
                            "statusCode": response.status_code,
                            "status": "error",
                            "error": error_msg,
                            "data": response_data,
                            "headers": dict(response.headers),
                            "url": str(cfg.url),
                            "method": cfg.method.upper(),
                            "attempts": attempt + 1
                        }
                        raise RuntimeError(f"API call failed: {error_msg}")
                
            except requests.exceptions.Timeout as e:
                last_error = f"Request timed out after {timeout_seconds} seconds"
                self.log(jr, last_error)
            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection error: {str(e)}"
                self.log(jr, last_error)
            except requests.exceptions.RequestException as e:
                last_error = f"Request error: {str(e)}"
                self.log(jr, last_error)
            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                self.log(jr, last_error)
        
        # If we get here, all retries failed
        jr.result = {
            "statusCode": 0,
            "status": "error",
            "error": last_error or "API call failed after all retries",
            "data": None,
            "headers": {},
            "url": str(cfg.url),
            "method": cfg.method.upper(),
            "attempts": cfg.retries + 1
        }
        
        if not cfg.continueOnError:
            raise RuntimeError(f"API call failed after {cfg.retries + 1} attempts: {last_error}")
    
    def _parse_response(self, response: requests.Response) -> Any:
        """Parse response data based on content type"""
        content_type = response.headers.get("content-type", "").lower()
        
        try:
            if "application/json" in content_type:
                return response.json()
            elif "text/" in content_type or "application/xml" in content_type:
                return response.text
            else:
                # For binary content, return basic info
                return {
                    "content_type": content_type,
                    "content_length": len(response.content),
                    "text_preview": response.text[:200] if response.text else None
                }
        except Exception as e:
            # Fallback to text if parsing fails
            return response.text or f"Failed to parse response: {str(e)}"
