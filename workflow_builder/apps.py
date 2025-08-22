# workflow_builder/apps.py
from django.apps import AppConfig


class WorkflowBuilderConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'workflow_builder'
    
    def ready(self):
        # wfcore runners are auto-registered via the @register decorator
        pass
