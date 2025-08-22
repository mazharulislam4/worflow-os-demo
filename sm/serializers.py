from rest_framework import serializers
from .models import ScCategory, ScCatalog, ScRequests
from workflow_builder.models import Workflow


class ScCategorySerializer(serializers.ModelSerializer):
    """Serializer for Service Catalog Categories"""
    
    class Meta:
        model = ScCategory
        fields = [
            'id', 
            'name', 
            'description', 
            'is_active', 
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class WorkflowSimpleSerializer(serializers.ModelSerializer):
    """Simple workflow serializer for nested representation"""
    
    class Meta:
        model = Workflow
        fields = ['id', 'name', 'description']


class ScCatalogSerializer(serializers.ModelSerializer):
    """Serializer for Service Catalog Items"""
    
    # Nested representation for read operations
    sc_category_detail = ScCategorySerializer(source='sc_category', read_only=True)
    wf_detail = WorkflowSimpleSerializer(source='wf_id', read_only=True)
    
    class Meta:
        model = ScCatalog
        fields = [
            'id',
            'sc_category',
            'sc_category_detail',
            'name',
            'description',
            'form_json',
            'wf_id',
            'wf_detail',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_form_json(self, value):
        """Validate form_json structure"""
        if value is not None:
            if not isinstance(value, dict):
                raise serializers.ValidationError("form_json must be a valid JSON object")
        return value

    def validate_sc_category(self, value):
        if value is None:
            return value  # Allow null values
        return value

    def validate_wf_id(self, value):
        if value is None:
            return value  # Allow null values
        return value


class ScRequestsSerializer(serializers.ModelSerializer):
    """Serializer for Service Catalog Requests"""
    
    # Nested representation for read operations
    catalog_detail = ScCatalogSerializer(source='catalog', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assigned_type_display = serializers.CharField(source='get_assigned_type_display', read_only=True)
    
    class Meta:
        model = ScRequests
        fields = [
            'id',
            'catalog',
            'catalog_detail',
            'status',
            'status_display',
            'assigned_type',
            'assigned_type_display',
            'request_data',
            'notes',
            'created_at',
            'updated_at',
            'completed_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'completed_at']

    def validate_catalog(self, value):
        if value is None:
            return value  # Allow null values
        return value


class ScRequestsCreateSerializer(serializers.ModelSerializer):
    """Simplified serializer for creating requests"""
    
    class Meta:
        model = ScRequests
        fields = [
            'catalog',
            'status',
            'assigned_type',
            'request_data',
            'notes'
        ]


class ScCatalogListSerializer(serializers.ModelSerializer):
    """Simplified serializer for catalog listing"""
    
    sc_category_name = serializers.CharField(source='sc_category.name', read_only=True)
    wf_name = serializers.CharField(source='wf_id.name', read_only=True)
    request_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ScCatalog
        fields = [
            'id',
            'name',
            'description',
            'sc_category_name',
            'wf_name',
            'request_count',
            'is_active',
            'created_at'
        ]
    
    def get_request_count(self, obj):
        """Get the number of requests for this catalog item"""
        return obj.requests.count()


class ScRequestsListSerializer(serializers.ModelSerializer):
    """Simplified serializer for requests listing"""
    
    catalog_name = serializers.CharField(source='catalog.name', read_only=True)
    category_name = serializers.CharField(source='catalog.sc_category.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ScRequests
        fields = [
            'id',
            'catalog_name',
            'category_name',
            'status',
            'status_display',
            'assigned_type',
            'created_at',
            'updated_at'
        ]
