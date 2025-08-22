from __future__ import annotations
import time
from typing import Dict, List, Callable, Optional
from .schema import BackendJobsConfig, JobExecutionResult, BackendJob
from .registry import get_runner
from .context import ExecutionContext

class WorkflowExecutor:
    def __init__(self, config: BackendJobsConfig, job_callback: Optional[Callable[[str, Dict], None]] = None):
        self.config = config
        self.jobs: Dict[str, BackendJob] = {j.job_node_id: j for j in config.jobs}
        self.results: Dict[str, JobExecutionResult] = {
            jid: JobExecutionResult(
                jobId=jid,
                type=job.type,
                label=job.attributes.get("label"),
                jobType=job.type
            )
            for jid, job in self.jobs.items()
        }
        self.executed: set[str] = set()
        self.ctx = ExecutionContext()
        self.job_callback = job_callback  # Callback for job status updates

    def run(self) -> Dict[str, JobExecutionResult]:
        self._exec_from(self.config.executionFlow.startNode)
        progressed = True
        while progressed:
            progressed = False
            for jid, job in list(self.jobs.items()):
                if jid in self.executed and self.results[jid].status != "pending":
                    continue
                if self._deps_ready(job):
                    self._exec_from(jid)
                    progressed = True
        return self.results

    def _deps_ready(self, job: BackendJob) -> bool:
        for dep in job.dependencies:
            if dep.sourceJobId not in self.executed:
                return False
            if self.results[dep.sourceJobId].status in ("pending", "running"):
                return False
        return True  # allow even if failed

    def _exec_from(self, node_id: str):
        if node_id in self.executed and self.results[node_id].status != "pending":
            return
        job = self.jobs[node_id]
        jr = self.results[node_id]
        jr.status = "running"; jr.startTime = time.time()

        # Send job started callback
        if self.job_callback:
            self.job_callback(node_id, {
                "event": "job_started",
                "job_id": node_id,
                "job_type": job.type,
                "job_label": job.attributes.get("label", node_id),
                "status": "running",
                "started_at": jr.startTime
            })

        # Update context with current results before running each job
        self.ctx.set_workflow_results(self.results)

        runner_cls = get_runner(job.type)
        if runner_cls is None:
            jr.status = "failed"; jr.endTime = time.time()
            jr.error = f"No runner for tool '{job.type}'"
            self.executed.add(node_id)
            
            # Send job failed callback
            if self.job_callback:
                self.job_callback(node_id, {
                    "event": "job_completed",
                    "job_id": node_id,
                    "job_type": job.type,
                    "job_label": job.attributes.get("label", node_id),
                    "status": "failed",
                    "success": False,
                    "error": jr.error,
                    "started_at": jr.startTime,
                    "completed_at": jr.endTime,
                    "duration": jr.endTime - jr.startTime if jr.startTime else 0
                })
            return

        runner = runner_cls(job, self.ctx)
        try:
            runner.run(jr)
            jr.status = "completed"; jr.endTime = time.time()
            if jr.result is not None:
                self.ctx.job_results[job.job_node_id] = jr.result
                
            # Send job completed callback
            if self.job_callback:
                self.job_callback(node_id, {
                    "event": "job_completed",
                    "job_id": node_id,
                    "job_type": job.type,
                    "job_label": job.attributes.get("label", node_id),
                    "status": "completed",
                    "success": True,
                    "result": jr.result,
                    "logs": getattr(jr, 'logs', []),
                    "started_at": jr.startTime,
                    "completed_at": jr.endTime,
                    "duration": jr.endTime - jr.startTime if jr.startTime and jr.endTime else 0
                })
        except Exception as e:
            jr.status = "failed"; jr.endTime = time.time(); jr.error = str(e)
            
            # Send job failed callback
            if self.job_callback:
                self.job_callback(node_id, {
                    "event": "job_completed",
                    "job_id": node_id,
                    "job_type": job.type,
                    "job_label": job.attributes.get("label", node_id),
                    "status": "failed",
                    "success": False,
                    "error": str(e),
                    "logs": getattr(jr, 'logs', []),
                    "started_at": jr.startTime,
                    "completed_at": jr.endTime,
                    "duration": jr.endTime - jr.startTime if jr.startTime and jr.endTime else 0
                })
        finally:
            self.executed.add(node_id)

        for nxt in self._next_jobs(job, jr):
            self._exec_from(nxt)

    def _next_jobs(self, job: BackendJob, jr: JobExecutionResult) -> List[str]:
        if job.isConditional and isinstance(jr.result, dict) and "conditionResult" in jr.result:
            branch = "true" if jr.result["conditionResult"] else "false"
            return [c.targetJobId for c in job.connections if c.condition == branch]
        return [c.targetJobId for c in job.connections if c.condition in ("out", "default")]
