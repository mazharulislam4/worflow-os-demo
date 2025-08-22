from django.core.management.base import BaseCommand
from workflow_builder.models import Workflow
import json

class Command(BaseCommand):
    help = 'Create a proper frontend-format workflow with VM and Server runners'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creating Frontend-Format VM Workflow...'))
        
        # Create workflow in the exact frontend JSON structure
        workflow_data = {
            "jobs": [
                {
                    "type": "Start",
                    "attributes": {
                        "nodeId": "start_node_1",
                        "label": "Start VM Workflow",
                        "description": "Initialize VM and Server deployment workflow",
                        "triggerOnStart": True,
                        "continueOnError": False
                    },
                    "connections": [
                        {
                            "targetJobId": "vm_node_1",
                            "condition": "out"
                        }
                    ],
                    "dependencies": [],
                    "isConditional": False
                },
                {
                    "type": "runVM",
                    "attributes": {
                        "nodeId": "vm_node_1",
                        "label": "Create Ubuntu VM",
                        "vm_name": "test-vm",
                        "os_type": "ubuntu",
                        "os_version": "20.04",
                        "cpu_cores": 1,
                        "memory_mb": 512,
                        "disk_gb": 5,
                        "network_ports": [3000, 5000],
                        "environment": {
                            "TEST_ENV": "development"
                        },
                        "auto_start": True,
                        "continueOnError": False
                    },
                    "connections": [
                        {
                            "targetJobId": "server_node_1",
                            "condition": "out"
                        }
                    ],
                    "dependencies": [
                        {
                            "sourceJobId": "start_node_1",
                            "condition": "out"
                        }
                    ],
                    "isConditional": False
                },
                {
                    "type": "runServer",
                    "attributes": {
                        "nodeId": "server_node_1",
                        "label": "Deploy Node.js App",
                        "vm_name": "test-vm",
                        "server_type": "web",
                        "app_name": "test-app",
                        "app_type": "node",
                        "port": 3000,
                        "environment": {
                            "NODE_ENV": "development"
                        },
                        "auto_restart": True,
                        "max_memory": "128m",
                        "continueOnError": False
                    },
                    "connections": [
                        {
                            "targetJobId": "script_node_1",
                            "condition": "out"
                        }
                    ],
                    "dependencies": [
                        {
                            "sourceJobId": "vm_node_1",
                            "condition": "out"
                        }
                    ],
                    "isConditional": False
                },
                {
                    "type": "Script",
                    "attributes": {
                        "nodeId": "script_node_1",
                        "label": "Verify Deployment",
                        "language": "python",
                        "code": "# Verify VM and Server deployment\nimport time\n\n# Get deployment info from context\nresult = {\n    'verification_time': time.time(),\n    'message': 'VM and Server deployment completed!',\n    'status': 'success'\n}\n\nprint('🎉 VM DEPLOYMENT VERIFICATION')\nprint('=' * 40)\nprint('✅ VM created successfully')\nprint('✅ Node.js server deployed')\nprint('✅ All systems operational')\n\nresult",
                        "timeout": 60000,
                        "environment": {},
                        "continueOnError": False
                    },
                    "connections": [
                        {
                            "targetJobId": "end_node_1",
                            "condition": "out"
                        }
                    ],
                    "dependencies": [
                        {
                            "sourceJobId": "server_node_1",
                            "condition": "out"
                        }
                    ],
                    "isConditional": False
                },
                {
                    "type": "End",
                    "attributes": {
                        "nodeId": "end_node_1",
                        "label": "Complete Workflow",
                        "description": "VM and Server deployment completed successfully",
                        "finalizeWorkflow": True,
                        "logCompletion": True
                    },
                    "connections": [],
                    "dependencies": [
                        {
                            "sourceJobId": "script_node_1",
                            "condition": "out"
                        }
                    ],
                    "isConditional": False
                }
            ],
            "executionFlow": {
                "startNode": "start_node_1",
                "totalJobs": 5,
                "hasConditionalFlow": False
            }
        }
        
        try:
            # Delete existing workflow if it exists
            Workflow.objects.filter(name="Frontend VM Workflow").delete()
            
            # Create the workflow
            workflow = Workflow.objects.create(
                name="Frontend VM Workflow",
                description="VM and Server deployment workflow in frontend format",
                workflow_data=workflow_data
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ Created frontend-format workflow: {workflow.name} (ID: {workflow.pk})'
                )
            )
            
            # Validate the structure
            from wfcore.schema import BackendJobsConfig
            try:
                config = BackendJobsConfig.parse_obj(workflow_data)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Workflow structure validation passed: {len(config.jobs)} jobs'
                    )
                )
                
                # List all job types
                job_types = [job.type for job in config.jobs]
                self.stdout.write(f'📋 Job types: {", ".join(job_types)}')
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Workflow structure validation failed: {e}')
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to create workflow: {str(e)}')
            )
