# workflow_builder/tasks.py
from celery import shared_task
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import uuid
import time
import logging
from django.utils import timezone

from .models import Workflow, WorkflowExecution, JobExecution
from wfcore.executor import WorkflowExecutor
from wfcore.schema import BackendJobsConfig, JobExecutionResult


logger = logging.getLogger(__name__)
channel_layer = get_channel_layer()


def send_realtime_update(execution_id, event_type, data):
    try:
        async_to_sync(channel_layer.group_send)(
            f"workflow_{execution_id}",
            {
                "type": "workflow_update",
                "event_type": event_type,
                "data": data,
                "timestamp": timezone.now().isoformat()
            }
        )
    except Exception as e:
        logger.error(f"Failed to send realtime update: {e}")


@shared_task(bind=True)
def execute_workflow_task(self, workflow_id, execution_id, input_data=None):
    if input_data is None:
        input_data = {}
    
    workflow_execution = None
    try:
        workflow = Workflow.objects.get(id=workflow_id)
        
        workflow_execution, created = WorkflowExecution.objects.get_or_create(
            execution_id=execution_id,
            defaults={
                'workflow': workflow,
                'status': 'running'
            }
        )
        
        if not created:
            workflow_execution.status = 'running'
            workflow_execution.save()
        
        send_realtime_update(execution_id, "workflow_started", {
            "execution_id": execution_id,
            "workflow_name": workflow.name,
            "status": "running"
        })
        
        config = BackendJobsConfig(**workflow.workflow_data)
        
        job_executions = {}
        for job in config.jobs:
            job_exec = JobExecution.objects.create(
                workflow_execution=workflow_execution,
                job_id=job.node_id,
                job_type=job.type,
                job_label=job.attributes.get('label', ''),
                status='pending'
            )
            job_executions[job.node_id] = job_exec
        
        executor = RealtimeWorkflowExecutor(config, execution_id, job_executions)
        
        results = executor.run()
        
        has_failed = any(r.status == 'failed' for r in results.values())
        workflow_execution.status = 'failed' if has_failed else 'completed'
        workflow_execution.completed_at = timezone.now()
        workflow_execution.results = {k: v.model_dump() for k, v in results.items()}
        workflow_execution.save()
        
        send_realtime_update(execution_id, "workflow_completed", {
            "execution_id": execution_id,
            "status": workflow_execution.status,
            "results": workflow_execution.results
        })
        
        return {
            "execution_id": execution_id,
            "status": workflow_execution.status,
            "results": workflow_execution.results
        }
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {e}", exc_info=True)
        
        if workflow_execution:
            workflow_execution.status = 'failed'
            workflow_execution.error_message = str(e)
            workflow_execution.completed_at = timezone.now()
            workflow_execution.save()
        
        send_realtime_update(execution_id, "workflow_failed", {
            "execution_id": execution_id,
            "error": str(e)
        })
        
        raise


class RealtimeWorkflowExecutor(WorkflowExecutor):
    
    def __init__(self, config, execution_id, job_executions):
        super().__init__(config)
        self.execution_id = execution_id
        self.job_executions = job_executions
    
    def _exec_from(self, node_id):
        if node_id in self.executed and self.results[node_id].status != "pending":
            return
            
        job = self.jobs[node_id]
        jr = self.results[node_id]
        job_exec = self.job_executions[node_id]
        
        jr.status = "running"
        jr.startTime = time.time()
        job_exec.status = 'running'
        job_exec.started_at = timezone.now()
        job_exec.save()
        
        send_realtime_update(self.execution_id, "job_started", {
            "job_id": node_id,
            "job_type": job.type,
            "job_label": job.attributes.get('label', ''),
            "status": "running"
        })
        
        from wfcore.registry import get_runner
        runner_cls = get_runner(job.type)
        if runner_cls is None:
            jr.status = "failed"
            jr.endTime = time.time()
            jr.error = f"No runner for tool '{job.type}'"
            job_exec.status = 'failed'
            job_exec.error_message = jr.error
            job_exec.completed_at = timezone.now()
            job_exec.save()
            self.executed.add(node_id)
            
            send_realtime_update(self.execution_id, "job_failed", {
                "job_id": node_id,
                "error": jr.error
            })
            return

        runner = runner_cls(job, self.ctx)
        try:
            runner.run(jr)
            jr.status = "completed"
            jr.endTime = time.time()
            if jr.result is not None:
                self.ctx.job_results[job.node_id] = jr.result
                
            job_exec.status = 'completed'
            job_exec.result = jr.result
            job_exec.logs = jr.logs
            job_exec.completed_at = timezone.now()
            job_exec.save()
            
            send_realtime_update(self.execution_id, "job_completed", {
                "job_id": node_id,
                "status": "completed",
                "result": jr.result,
                "logs": jr.logs
            })
            
        except Exception as e:
            jr.status = "failed"
            jr.endTime = time.time()
            jr.error = str(e)
            job_exec.status = 'failed'
            job_exec.error_message = str(e)
            job_exec.logs = jr.logs
            job_exec.completed_at = timezone.now()
            job_exec.save()
            
            send_realtime_update(self.execution_id, "job_failed", {
                "job_id": node_id,
                "error": str(e),
                "logs": jr.logs
            })
        finally:
            self.executed.add(node_id)

        for nxt in self._next_jobs(job, jr):
            self._exec_from(nxt)
