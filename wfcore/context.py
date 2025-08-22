from typing import Any, Dict

class ExecutionContext:
    def __init__(self):
        self.variables: Dict[str, Any] = {}
        self.job_results: Dict[str, Any] = {}
        self._workflow_results: Dict[str, Any] = {}

    def as_script_context(self) -> Dict[str, Any]:
        return {
            "variables": self.variables, 
            "jobResults": self.job_results,
            "getResult": self.get_result
        }

    def set_workflow_results(self, results: Dict[str, Any]) -> None:
        """Set the workflow results for script access"""
        self._workflow_results = results

    def get_results(self) -> Dict[str, Any]:
        """Get all workflow results"""
        return self._workflow_results

    def get_result(self, job_id: str) -> Any:
        """Get result for a specific job"""
        job_result = self._workflow_results.get(job_id)
        if job_result and hasattr(job_result, 'result'):
            return job_result.result
        elif job_result and isinstance(job_result, dict):
            return job_result.get('result')
        return None
