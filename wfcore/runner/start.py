from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from ..base_runner import BaseRunner
from ..registry import register
from ..schema import JobExecutionResult

class StartConfig(BaseModel):
    triggerOnStart: bool = True
    label: str = "Start"
    description: Optional[str] = None
    continueOnError: bool = False

@register
class StartRunner(BaseRunner):
    tool_name = "Start"
    
    def run(self, jr: JobExecutionResult) -> None:
        cfg = StartConfig(**self.job.attributes)
        
        self.log(jr, f"🚀 Starting workflow: {cfg.label}")
        if cfg.description:
            self.log(jr, f"Description: {cfg.description}")
        
        self.log(jr, f"Trigger on start: {cfg.triggerOnStart}")
        
        # Initialize workflow context
        workflow_start_time = datetime.now().isoformat()
        
        jr.result = {
            "status": "started",
            "started_at": workflow_start_time,
            "trigger_on_start": cfg.triggerOnStart,
            "label": cfg.label,
            "description": cfg.description,
            "node_id": self.job.node_id
        }
        
        self.log(jr, "✅ Workflow initialization completed")
