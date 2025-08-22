# workflow_builder/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
import uuid
import threading
import time
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Workflow, WorkflowExecution, JobExecution
from .serializers import (
    WorkflowSerializer, 
    WorkflowExecutionSerializer, 
    JobExecutionSerializer,
    WorkflowExecutionCreateSerializer
)

# Import wfcore
from wfcore.schema import BackendJobsConfig
from wfcore.executor import WorkflowExecutor
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from datetime import datetime


class WorkflowViewSet(viewsets.ModelViewSet):
    """
    Workflow Management API
    
    Comprehensive workflow management with execution capabilities and real-time monitoring.
    """
    queryset = Workflow.objects.all()
    serializer_class = WorkflowSerializer
    
    @swagger_auto_schema(
        operation_summary="List all workflows",
        operation_description="""
        Retrieve a list of all workflows in the system.
        
        **Features:**
        - View all available workflows
        - Each workflow contains job definitions
        - Supports filtering and pagination
        """,
        tags=['Workflows'],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get workflow details",
        operation_description="""
        Retrieve detailed information about a specific workflow including all job definitions.
        """,
        tags=['Workflows'],
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Create a new workflow",
        operation_description="""
        Create a new workflow with job definitions.
        
        **Required fields:** name, jobs
        **Optional fields:** description, created_by
        
        **Jobs format:** JSON array containing job definitions with types like 'script', 'api_call', 'condition', etc.
        """,
        tags=['Workflows'],
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Update workflow",
        operation_description="Update an existing workflow and its job definitions.",
        tags=['Workflows'],
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Delete workflow",
        operation_description="Delete a workflow and all its associated executions.",
        tags=['Workflows'],
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @swagger_auto_schema(
        method='post',
        operation_summary="Execute workflow",
        operation_description="""
        Execute a workflow with real-time WebSocket updates.
        
        **Process:**
        1. Creates a new execution record
        2. Parses workflow jobs using wfcore
        3. Executes jobs sequentially in a background thread
        4. Sends real-time updates via WebSocket
        5. Returns execution ID for tracking
        
        **WebSocket Channel:** `workflow_execution_{execution_id}`
        **Supported Job Types:**
        - **script**: Execute Python/Node.js/C# scripts in Docker containers
        - **api_call**: Make HTTP requests
        - **condition**: Conditional logic routing
        - **runVM**: Create and manage virtual machines via Docker
        - **runServer**: Deploy applications to virtual machines
        - **start/end**: Workflow control nodes
        
        **Request Data Integration:**
        - Provide `sc_request_id` to access service request data
        - Use template strings in job attributes: `"{{field_name}}"` 
        - Support nested data: `"{{nested.field}}"` or `"{{array[0].name}}"`
        - Available fields include all data from the service request form
        """,
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'input_data': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description='Input data for workflow execution (optional)'
                ),
                'sc_request_id': openapi.Schema(
                    type=openapi.TYPE_STRING, 
                    format=openapi.FORMAT_UUID,
                    description='Optional service request ID to provide data context for template strings'
                ),
            }
        ),
        responses={
            200: openapi.Response(
                description="Workflow execution started",
                examples={
                    "application/json": {
                        "execution_id": "550e8400-e29b-41d4-a716-446655440000",
                        "status": "running",
                        "message": "Workflow execution started",
                        "websocket_channel": "workflow_execution_550e8400-e29b-41d4-a716-446655440000"
                    }
                }
            ),
            400: openapi.Response(description="Invalid workflow or execution error"),
            404: openapi.Response(description="Workflow not found")
        },
        tags=['Workflow Execution'],
    )
    @action(detail=True, methods=['post'])
    def execute(self, request, pk=None):
        """Execute a workflow with real-time WebSocket updates"""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            workflow = self.get_object()
            logger.info(f"Executing workflow {workflow.id}: {workflow.name}")
            
            # Get optional sc_request_id from request body
            sc_request_id = request.data.get('sc_request_id') if hasattr(request, 'data') else None
            logger.info(f"sc_request_id provided: {sc_request_id}")
            
            # Create execution record
            execution_id = str(uuid.uuid4())
            execution = WorkflowExecution.objects.create(
                workflow=workflow,
                execution_id=execution_id,
                status='running'
            )
            logger.info(f"Created execution {execution.id}")
            
            # Parse workflow JSON to wfcore format
            logger.info(f"Parsing workflow data: {type(workflow.workflow_data)}")
            backend_config = BackendJobsConfig.model_validate(workflow.workflow_data)
            logger.info(f"Successfully parsed {len(backend_config.jobs)} jobs")
            
            # Start execution in background thread with WebSocket updates
            thread = threading.Thread(
                target=execute_workflow_with_websocket,
                args=(execution.execution_id, backend_config, sc_request_id),  # Pass sc_request_id
                daemon=True
            )
            thread.start()
            logger.info(f"Started execution thread for {execution.execution_id}")  # Log the UUID
            
            return Response({
                'execution_id': execution.execution_id,
                'status': 'started',
                'message': 'Workflow execution started successfully'
            })
            
        except Exception as e:
            logger.error(f"Error executing workflow {pk}: {str(e)}", exc_info=True)
            return Response({
                'error': f'Failed to start workflow execution: {str(e)}',
                'details': str(type(e).__name__)
            }, status=status.HTTP_400_BAD_REQUEST)


class WorkflowExecutionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing workflow executions
    """
    queryset = WorkflowExecution.objects.all()
    serializer_class = WorkflowExecutionSerializer
    
    @swagger_auto_schema(
        operation_summary="List workflow executions",
        operation_description="Retrieve a list of all workflow executions with pagination support.",
        responses={
            200: openapi.Response(
                description="List of workflow executions",
                examples={
                    "application/json": {
                        "count": 25,
                        "next": "http://localhost:8000/api/workflow-executions/?page=2",
                        "previous": None,
                        "results": [
                            {
                                "id": "123e4567-e89b-12d3-a456-426614174000",
                                "workflow": "456e7890-e89b-12d3-a456-426614174111",
                                "status": "completed",
                                "started_at": "2024-01-15T10:30:00Z",
                                "completed_at": "2024-01-15T10:35:00Z",
                                "result": {"success": True, "total_jobs": 3},
                                "created_at": "2024-01-15T10:30:00Z"
                            }
                        ]
                    }
                }
            )
        },
        tags=['Workflow Execution']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Create workflow execution",
        operation_description="Create a new workflow execution. This will start the execution process.",
        request_body=WorkflowExecutionSerializer,
        responses={
            201: openapi.Response(
                description="Workflow execution created successfully",
                examples={
                    "application/json": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "workflow": "456e7890-e89b-12d3-a456-426614174111",
                        "status": "running",
                        "started_at": "2024-01-15T10:30:00Z",
                        "completed_at": None,
                        "result": None,
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            ),
            400: "Invalid workflow data"
        },
        tags=['Workflow Execution']
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get workflow execution",
        operation_description="Retrieve detailed information about a specific workflow execution.",
        responses={
            200: openapi.Response(
                description="Workflow execution details",
                examples={
                    "application/json": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "workflow": "456e7890-e89b-12d3-a456-426614174111",
                        "status": "completed",
                        "started_at": "2024-01-15T10:30:00Z",
                        "completed_at": "2024-01-15T10:35:00Z",
                        "result": {
                            "success": True,
                            "total_jobs": 3,
                            "completed_jobs": 3,
                            "failed_jobs": 0,
                            "job_results": {
                                "job1": {"status": "completed", "result": "Task completed"},
                                "job2": {"status": "completed", "result": "API call successful"},
                                "job3": {"status": "completed", "result": "Data processed"}
                            }
                        },
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            ),
            404: "Workflow execution not found"
        },
        tags=['Workflow Execution']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Update workflow execution",
        operation_description="Update workflow execution details (limited fields).",
        request_body=WorkflowExecutionSerializer,
        responses={
            200: "Workflow execution updated successfully",
            400: "Invalid data",
            404: "Workflow execution not found"
        },
        tags=['Workflow Execution']
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Partially update workflow execution",
        operation_description="Partially update workflow execution details.",
        request_body=WorkflowExecutionSerializer,
        responses={
            200: "Workflow execution updated successfully",
            400: "Invalid data",
            404: "Workflow execution not found"
        },
        tags=['Workflow Execution']
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Delete workflow execution",
        operation_description="Delete a workflow execution and all associated job executions.",
        responses={
            204: "Workflow execution deleted successfully",
            404: "Workflow execution not found"
        },
        tags=['Workflow Execution']
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get execution status",
        operation_description="Get detailed execution status including all job executions and their current state.",
        responses={
            200: openapi.Response(
                description="Detailed execution status",
                examples={
                    "application/json": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "status": "running",
                        "started_at": "2024-01-15T10:30:00Z",
                        "completed_at": None,
                        "result": None,
                        "jobs": [
                            {
                                "id": "job-123",
                                "job_id": "start_job",
                                "status": "completed",
                                "result": "Workflow started",
                                "error": None,
                                "started_at": "2024-01-15T10:30:00Z",
                                "completed_at": "2024-01-15T10:30:15Z"
                            },
                            {
                                "id": "job-456",
                                "job_id": "process_data",
                                "status": "running",
                                "result": None,
                                "error": None,
                                "started_at": "2024-01-15T10:30:15Z",
                                "completed_at": None
                            }
                        ]
                    }
                }
            ),
            404: "Workflow execution not found"
        },
        tags=['Workflow Execution']
    )
    @action(detail=True, methods=['get'])
    def status(self, request, pk=None):
        """Get execution status with job details"""
        execution = self.get_object()
        jobs = JobExecution.objects.filter(execution=execution).order_by('created_at')
        
        return Response({
            'id': str(execution.id),
            'status': execution.status,
            'started_at': execution.started_at,
            'completed_at': execution.completed_at,
            'result': execution.result,
            'jobs': JobExecutionSerializer(jobs, many=True).data
        })


class JobExecutionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing individual job executions
    """
    queryset = JobExecution.objects.all()
    serializer_class = JobExecutionSerializer
    
    @swagger_auto_schema(
        operation_summary="List job executions",
        operation_description="Retrieve a list of all job executions with filtering and pagination support.",
        manual_parameters=[
            openapi.Parameter(
                'execution',
                openapi.IN_QUERY,
                description="Filter by workflow execution ID",
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID
            ),
            openapi.Parameter(
                'status',
                openapi.IN_QUERY,
                description="Filter by job execution status",
                type=openapi.TYPE_STRING,
                enum=['pending', 'running', 'completed', 'failed', 'cancelled']
            ),
            openapi.Parameter(
                'job_id',
                openapi.IN_QUERY,
                description="Filter by specific job ID within workflow",
                type=openapi.TYPE_STRING
            )
        ],
        responses={
            200: openapi.Response(
                description="List of job executions",
                examples={
                    "application/json": {
                        "count": 15,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "id": "job-123",
                                "execution": "123e4567-e89b-12d3-a456-426614174000",
                                "job_id": "data_processing",
                                "status": "completed",
                                "result": "Data processed successfully",
                                "error": None,
                                "started_at": "2024-01-15T10:30:00Z",
                                "completed_at": "2024-01-15T10:32:00Z",
                                "created_at": "2024-01-15T10:30:00Z"
                            },
                            {
                                "id": "job-456",
                                "execution": "123e4567-e89b-12d3-a456-426614174000",
                                "job_id": "api_call",
                                "status": "running",
                                "result": None,
                                "error": None,
                                "started_at": "2024-01-15T10:32:00Z",
                                "completed_at": None,
                                "created_at": "2024-01-15T10:32:00Z"
                            }
                        ]
                    }
                }
            )
        },
        tags=['Job Execution']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Create job execution",
        operation_description="Create a new job execution (typically done automatically during workflow execution).",
        request_body=JobExecutionSerializer,
        responses={
            201: openapi.Response(
                description="Job execution created successfully",
                examples={
                    "application/json": {
                        "id": "job-123",
                        "execution": "123e4567-e89b-12d3-a456-426614174000",
                        "job_id": "new_job",
                        "status": "pending",
                        "result": None,
                        "error": None,
                        "started_at": None,
                        "completed_at": None,
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            ),
            400: "Invalid job execution data"
        },
        tags=['Job Execution']
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Get job execution",
        operation_description="Retrieve detailed information about a specific job execution including logs and results.",
        responses={
            200: openapi.Response(
                description="Job execution details",
                examples={
                    "application/json": {
                        "id": "job-123",
                        "execution": "123e4567-e89b-12d3-a456-426614174000",
                        "job_id": "data_processing",
                        "status": "completed",
                        "result": {
                            "output": "Processing completed",
                            "processed_records": 1500,
                            "success_rate": 98.5
                        },
                        "error": None,
                        "started_at": "2024-01-15T10:30:00Z",
                        "completed_at": "2024-01-15T10:32:00Z",
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            ),
            404: "Job execution not found"
        },
        tags=['Job Execution']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Update job execution",
        operation_description="Update job execution details (status, result, error information).",
        request_body=JobExecutionSerializer,
        responses={
            200: "Job execution updated successfully",
            400: "Invalid data",
            404: "Job execution not found"
        },
        tags=['Job Execution']
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Partially update job execution",
        operation_description="Partially update job execution details.",
        request_body=JobExecutionSerializer,
        responses={
            200: "Job execution updated successfully",
            400: "Invalid data",
            404: "Job execution not found"
        },
        tags=['Job Execution']
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Delete job execution",
        operation_description="Delete a specific job execution record.",
        responses={
            204: "Job execution deleted successfully",
            404: "Job execution not found"
        },
        tags=['Job Execution']
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


def execute_workflow_with_websocket(execution_id, backend_config, sc_request_id=None):
    """
    Execute workflow with real-time WebSocket updates using wfcore
    """
    import logging
    logger = logging.getLogger(__name__)
    channel_layer = get_channel_layer()
    
    def send_update(event_type, data):
        """Send real-time update via WebSocket"""
        logger.info(f"Sending WebSocket update: {event_type}")
        async_to_sync(channel_layer.group_send)(
            f"workflow_{execution_id}",
            {
                "type": "workflow_update",
                "event_type": event_type,
                "data": data,
                "timestamp": datetime.now().isoformat()
            }
        )
    
    try:
        # Get execution record by execution_id (UUID)
        execution = WorkflowExecution.objects.get(execution_id=execution_id)
        logger.info(f"Starting workflow execution for execution_id: {execution_id}")
        
        # Fetch sc_request data if provided
        request_data = None
        if sc_request_id:
            try:
                from sm.models import ScRequests
                sc_request = ScRequests.objects.get(id=sc_request_id)
                request_data = sc_request.request_data
                logger.info(f"Loaded request data for sc_request_id: {sc_request_id}")
                logger.info(f"Request data keys: {list(request_data.keys()) if request_data else 'None'}")
            except ScRequests.DoesNotExist:
                logger.warning(f"ScRequest with id {sc_request_id} not found")
            except Exception as e:
                logger.error(f"Error loading sc_request data: {str(e)}")
        
        # Send start notification
        send_update("execution_started", {
            "execution_id": str(execution.execution_id),  # Use the UUID
            "status": "running",
            "started_at": datetime.now().isoformat(),
            "message": "Starting workflow execution..."
        })
        
        # Send jobs list
        jobs_info = []
        for job in backend_config.jobs:
            jobs_info.append({
                "id": job.job_node_id,
                "type": job.type,
                "label": job.attributes.get("label", job.job_node_id),
                "status": "pending"
            })
        
        send_update("jobs_list", {
            "jobs": jobs_info,
            "total_jobs": len(backend_config.jobs)
        })
        
        # Define enhanced callback for job updates
        def job_update_callback(job_id, result_data):
            """Callback for individual job status updates with detailed information"""
            logger.info(f"Job {job_id} callback: {result_data.get('event', 'unknown')} - {result_data.get('status', 'unknown')}")
            
            try:
                # Handle job started event
                if result_data.get('event') == 'job_started':
                    send_update("job_started", {
                        "job_id": job_id,
                        "job_label": result_data.get('job_label', job_id),
                        "job_type": result_data.get('job_type', 'unknown'),
                        "status": "running",
                        "started_at": datetime.fromtimestamp(result_data.get('started_at', time.time())).isoformat(),
                        "message": f"Starting {result_data.get('job_type', 'job')} job: {result_data.get('job_label', job_id)}"
                    })
                    return
                
                # Handle job completion event
                if result_data.get('event') == 'job_completed':
                    # Create or update job execution record
                    job_execution, created = JobExecution.objects.get_or_create(
                        workflow_execution=execution,
                        job_id=job_id,
                        defaults={
                            'status': result_data.get('status', 'failed'),
                            'result': result_data,
                            'started_at': datetime.fromtimestamp(result_data.get('started_at', time.time())),
                            'completed_at': datetime.fromtimestamp(result_data.get('completed_at', time.time()))
                        }
                    )
                    
                    if not created:
                        job_execution.status = result_data.get('status', 'failed')
                        job_execution.result = result_data
                        job_execution.completed_at = datetime.fromtimestamp(result_data.get('completed_at', time.time()))
                        job_execution.save()
                    
                    # Send detailed job update via WebSocket
                    send_update("job_completed", {
                        "job_id": job_id,
                        "job_label": result_data.get('job_label', job_id),
                        "job_type": result_data.get('job_type', 'unknown'),
                        "status": job_execution.status,
                        "result": result_data,
                        "started_at": job_execution.started_at.isoformat() if job_execution.started_at else None,
                        "completed_at": job_execution.completed_at.isoformat() if job_execution.completed_at else None,
                        "duration": result_data.get('duration', 0),
                        "details": result_data.get('logs', []),
                        "output": result_data.get('result', {}),
                        "success": result_data.get('success', False),
                        "error": result_data.get('error'),
                        "message": f"{'Completed' if result_data.get('success') else 'Failed'} {result_data.get('job_type', 'job')}: {result_data.get('job_label', job_id)}"
                    })
                
            except Exception as e:
                logger.error(f"Error in job callback for {job_id}: {str(e)}")
                send_update("job_error", {
                    "job_id": job_id,
                    "error": str(e)
                })
        
        # Execute workflow using wfcore with detailed logging
        logger.info("Starting wfcore executor...")
        send_update("status_update", {"message": "Initializing workflow executor..."})
        
        # Resolve template strings in workflow config if request data is available
        resolved_config = backend_config
        if request_data:
            logger.info("Resolving template strings with request data...")
            from wfcore.template_resolver import resolve_workflow_templates
            
            # Convert pydantic model to dict for template resolution
            config_dict = backend_config.dict()
            resolved_dict = resolve_workflow_templates(config_dict, request_data)
            
            # Convert back to pydantic model
            resolved_config = BackendJobsConfig.model_validate(resolved_dict)
            logger.info("Template resolution completed")
            send_update("status_update", {"message": "Template strings resolved with request data"})
        
        # Create executor with resolved config and callback
        executor = WorkflowExecutor(resolved_config, job_update_callback)
        logger.info("Executor created, starting execution...")
        send_update("status_update", {"message": "Executing workflow jobs..."})
        
        # Execute the workflow
        results = executor.run()
        
        logger.info(f"Workflow execution completed with {len(results)} job results")
        
        # Process all job results and send updates
        for job_id, job_result in results.items():
            result_data = {
                'success': job_result.status == 'completed',
                'status': job_result.status,
                'result': job_result.result,
                'error': job_result.error,
                'logs': getattr(job_result, 'logs', []),
                'startTime': getattr(job_result, 'startTime', None),
                'endTime': getattr(job_result, 'endTime', None)
            }
            
            # Call the callback for each job
            job_update_callback(job_id, result_data)
        
        # Determine overall success
        overall_success = all(jr.status == 'completed' for jr in results.values())
        final_result = {
            'success': overall_success,
            'job_results': {jid: {
                'status': jr.status,
                'result': jr.result,
                'error': jr.error
            } for jid, jr in results.items()},
            'total_jobs': len(results),
            'completed_jobs': sum(1 for jr in results.values() if jr.status == 'completed'),
            'failed_jobs': sum(1 for jr in results.values() if jr.status == 'failed')
        }
        
        logger.info(f"Workflow execution completed: {final_result}")
        
        # Update execution status
        execution.status = 'completed' if final_result.get('success', False) else 'failed'
        execution.results = final_result
        execution.completed_at = datetime.now()
        execution.save()
        
        # Send completion notification with detailed results
        send_update("execution_completed", {
            "execution_id": str(execution_id),
            "status": execution.status,
            "result": final_result,
            "completed_at": execution.completed_at.isoformat(),
            "total_jobs": len(backend_config.jobs),
            "success": final_result.get('success', False),
            "message": "Workflow execution completed successfully!" if final_result.get('success') else "Workflow execution failed."
        })
        
    except Exception as e:
        logger.error(f"Error in workflow execution: {str(e)}", exc_info=True)
        
        # Handle execution errors
        try:
            execution = WorkflowExecution.objects.get(execution_id=execution_id)
            execution.status = 'failed'
            execution.results = {'error': str(e)}
            execution.completed_at = datetime.now()
            execution.save()
        except:
            pass
        
        # Send error notification
        send_update("execution_failed", {
            "execution_id": str(execution_id),
            "error": str(e),
            "failed_at": datetime.now().isoformat(),
            "message": f"Workflow execution failed: {str(e)}"
        })


# API endpoint for creating and executing workflows
@swagger_auto_schema(
    method='post',
    operation_summary="Create and execute workflow from JSON",
    operation_description="""
    Create a workflow from JSON configuration and optionally execute it immediately. 
    This endpoint supports real-time execution with WebSocket updates and template string resolution.
    
    **Template String Support:**
    - Use `sc_request_id` to provide data context
    - Template syntax: `"{{field_name}}"` for simple fields
    - Nested access: `"{{user.profile.email}}"` 
    - Array access: `"{{items[0].name}}"` or `"{{data.users[1].email}}"`
    """,
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'name': openapi.Schema(type=openapi.TYPE_STRING, description='Workflow name'),
            'description': openapi.Schema(type=openapi.TYPE_STRING, description='Workflow description'),
            'execute': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Execute workflow immediately after creation'),
            'sc_request_id': openapi.Schema(
                type=openapi.TYPE_STRING, 
                format=openapi.FORMAT_UUID,
                description='Optional service request ID to provide data context for template strings'
            ),
            'workflow': openapi.Schema(
                type=openapi.TYPE_OBJECT,
                description='Workflow configuration in wfcore format',
                properties={
                    'jobs': openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        description='Job definitions',
                        additional_properties=openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'job_type': openapi.Schema(type=openapi.TYPE_STRING, enum=['start', 'end', 'script', 'apicall', 'condition', 'runVM', 'runServer']),
                                'script': openapi.Schema(type=openapi.TYPE_STRING, description='Script content for script jobs (supports templates: {{field_name}})'),
                                'language': openapi.Schema(type=openapi.TYPE_STRING, enum=['python', 'javascript', 'csharp'], description='Script language'),
                                'url': openapi.Schema(type=openapi.TYPE_STRING, description='API URL for apicall jobs (supports templates)'),
                                'method': openapi.Schema(type=openapi.TYPE_STRING, enum=['GET', 'POST', 'PUT', 'DELETE'], description='HTTP method for API calls'),
                                'condition': openapi.Schema(type=openapi.TYPE_STRING, description='Condition expression for condition jobs'),
                                'depends_on': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING), description='List of job dependencies')
                            }
                        )
                    )
                }
            )
        },
        required=['name', 'workflow'],
        example={
            "name": "VM Deployment with Request Data",
            "description": "Deploy VM and server using service request data",
            "execute": True,
            "sc_request_id": "550e8400-e29b-41d4-a716-446655440000",
            "workflow": {
                "jobs": {
                    "start": {
                        "job_type": "start"
                    },
                    "create_vm": {
                        "job_type": "runVM",
                        "name": "{{vm_name}}",
                        "image": "{{vm_config.image}}",
                        "ram": "{{vm_config.ram}}",
                        "depends_on": ["start"]
                    },
                    "deploy_app": {
                        "job_type": "runServer",
                        "app_name": "{{app_name}}",
                        "vm_name": "{{vm_name}}",
                        "app_type": "{{application.type}}",
                        "depends_on": ["create_vm"]
                    },
                    "end": {
                        "job_type": "end",
                        "depends_on": ["deploy_app"]
                    }
                }
            }
        }
    ),
    responses={
        200: openapi.Response(
            description="Workflow created and optionally executed",
            examples={
                "application/json": {
                    "workflow_id": "456e7890-e89b-12d3-a456-426614174111",
                    "execution_id": "123e4567-e89b-12d3-a456-426614174000",
                    "status": "started"
                }
            }
        ),
        400: openapi.Response(
            description="Invalid workflow configuration",
            examples={
                "application/json": {
                    "error": "Invalid workflow structure: missing required field 'jobs'"
                }
            }
        ),
        405: "Method not allowed"
    },
    tags=['Workflow Management']
)
@api_view(['POST'])
def create_workflow_from_json(request):
    """
    Create and optionally execute a workflow from JSON data
    """
    if request.method == 'POST':
        try:
            import json
            data = json.loads(request.body)
            
            # Get sc_request_id if provided
            sc_request_id = data.get('sc_request_id')
            
            # Create workflow
            workflow = Workflow.objects.create(
                name=data.get('name', 'Untitled Workflow'),
                description=data.get('description', ''),
                workflow_data=data.get('workflow', {})
            )
            
            # Execute if requested
            if data.get('execute', False):
                execution_id = str(uuid.uuid4())
                execution = WorkflowExecution.objects.create(
                    workflow=workflow,
                    execution_id=execution_id,
                    status='running'
                )
                
                backend_config = BackendJobsConfig.model_validate(workflow.workflow_data)
                
                thread = threading.Thread(
                    target=execute_workflow_with_websocket,
                    args=(execution.execution_id, backend_config, sc_request_id),  # Pass sc_request_id
                    daemon=True
                )
                thread.start()
                
                return JsonResponse({
                    'workflow_id': str(workflow.id),
                    'execution_id': execution.execution_id,
                    'status': 'started'
                })
            
            return JsonResponse({
                'workflow_id': str(workflow.id),
                'status': 'created'
            })
            
        except Exception as e:
            return JsonResponse({
                'error': str(e)
            }, status=400)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)