from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class EndConfig(BaseModel):
    finalizeWorkflow: bool = True
    logCompletion: bool = True
    label: str = "End"
    description: Optional[str] = None

@register
class EndRunner(BaseRunner):
    tool_name = "End"
    
    def run(self, jr: JobExecutionResult) -> None:
        cfg = EndConfig(**self.job.attributes)
        
        self.log(jr, f"🏁 Finalizing workflow: {cfg.label}")
        if cfg.description:
            self.log(jr, f"Description: {cfg.description}")
        
        # Collect workflow summary
        workflow_results = {}
        total_jobs = 0
        successful_jobs = 0
        failed_jobs = 0
        
        # Note: For this runner, we'll log completion without accessing other job results
        # as they might not be in the expected format
        try:
            # Try to access job results if available
            if hasattr(self.ctx, 'job_results') and self.ctx.job_results:
                total_jobs = len(self.ctx.job_results)
                self.log(jr, f"📊 Workflow Summary:")
                self.log(jr, f"   Processed jobs: {total_jobs}")
                
                for job_id, result in self.ctx.job_results.items():
                    self.log(jr, f"   Job {job_id}: {type(result)}")
            else:
                self.log(jr, "📊 Workflow Summary: No job results available in context")
        except Exception as e:
            self.log(jr, f"Note: Could not access full workflow results: {str(e)}")
        
        completion_time = datetime.now().isoformat()
        
        if cfg.logCompletion:
            self.log(jr, f"   Completion time: {completion_time}")
        
        jr.result = {
            "status": "finalized" if cfg.finalizeWorkflow else "completed",
            "finalized": cfg.finalizeWorkflow,
            "completion_logged": cfg.logCompletion,
            "completed_at": completion_time,
            "label": cfg.label,
            "description": cfg.description,
            "summary": {
                "total_jobs": total_jobs,
                "successful_jobs": successful_jobs,
                "failed_jobs": failed_jobs,
                "success_rate": f"{(successful_jobs/total_jobs*100):.1f}%" if total_jobs > 0 else "0%"
            },
            "workflow_results": workflow_results,
            "node_id": self.job.node_id
        }
        
        self.log(jr, "🎉 Workflow completed successfully!")
