from django.core.management.base import BaseCommand
from workflow_builder.models import Workflow
import json
import os

class Command(BaseCommand):
    help = 'Load Docker deployment workflow'

    def handle(self, *args, **options):
        workflow_file = os.path.join(os.getcwd(), 'docker_deployment_workflow.json')
        
        try:
            with open(workflow_file, 'r') as f:
                workflow_data = json.load(f)
            
            # Delete existing workflow with same name if exists
            existing = Workflow.objects.filter(name=workflow_data['name'])
            if existing.exists():
                existing.delete()
                self.stdout.write(self.style.WARNING(f'Deleted existing workflow: {workflow_data["name"]}'))
            
            # Create new workflow
            workflow = Workflow.objects.create(
                name=workflow_data['name'],
                description=workflow_data['description'],
                workflow_data=workflow_data
            )
            
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created workflow: {workflow.name} (ID: {workflow.pk})')
            )
            
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f'Workflow file not found: {workflow_file}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error loading workflow: {str(e)}')
            )
