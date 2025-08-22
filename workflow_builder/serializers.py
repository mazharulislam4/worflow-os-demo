# workflow_builder/serializers.py
from rest_framework import serializers
from .models import Workflow, WorkflowExecution, JobExecution


class WorkflowSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workflow
        fields = ['id', 'name', 'description', 'workflow_data', 'created_by', 'created_at', 'updated_at', 'is_active']
        read_only_fields = ['created_by', 'created_at', 'updated_at']

    def create(self, validated_data):
        # For demo purposes, allow anonymous workflow creation
        if self.context['request'].user.is_authenticated:
            validated_data['created_by'] = self.context['request'].user
        else:
            validated_data['created_by'] = None
        return super().create(validated_data)


class JobExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobExecution
        fields = ['id', 'job_id', 'job_type', 'job_label', 'status', 'started_at', 'completed_at', 'result', 'error_message', 'logs']


class WorkflowExecutionSerializer(serializers.ModelSerializer):
    job_executions = JobExecutionSerializer(many=True, read_only=True)
    workflow_name = serializers.CharField(source='workflow.name', read_only=True)
    
    class Meta:
        model = WorkflowExecution
        fields = ['id', 'workflow', 'workflow_name', 'execution_id', 'status', 'started_at', 'completed_at', 'error_message', 'results', 'job_executions']


class WorkflowExecutionCreateSerializer(serializers.Serializer):
    workflow_id = serializers.IntegerField()
    input_data = serializers.JSONField(required=False, default=dict)

    def validate_workflow_id(self, value):
        try:
            workflow = Workflow.objects.get(id=value, is_active=True)
            return value
        except Workflow.DoesNotExist:
            raise serializers.ValidationError("Workflow not found or inactive")
