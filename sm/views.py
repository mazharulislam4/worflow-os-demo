from rest_framework import generics, status, filters
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import ScCategory, ScCatalog, ScRequests
from .serializers import (
    ScCategorySerializer,
    ScCatalogSerializer,
    ScCatalogListSerializer,
    ScRequestsSerializer,
    ScRequestsCreateSerializer,
    ScRequestsListSerializer
)


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for all list views"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# =============================================================================
# CATEGORY VIEWS
# =============================================================================

class ScCategoryListCreateView(generics.ListCreateAPIView):
    """
    Service Catalog Categories Management
    
    Manages service catalog categories that organize different types of services.
    """
    queryset = ScCategory.objects.filter(is_active=True).order_by('-created_at')
    serializer_class = ScCategorySerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']
    
    @swagger_auto_schema(
        operation_summary="List all service categories",
        operation_description="""
        Retrieve a paginated list of all active service catalog categories.
        
        **Features:**
        - Search by name or description
        - Order by name or creation date
        - Pagination support
        """,
        manual_parameters=[
            openapi.Parameter('search', openapi.IN_QUERY, description="Search categories by name or description", type=openapi.TYPE_STRING),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Order by: name, -name, created_at, -created_at", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="Page number", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="Number of results per page (max 100)", type=openapi.TYPE_INTEGER),
        ],
        tags=['Service Categories'],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Create a new service category",
        operation_description="""
        Create a new service catalog category.
        
        **Required fields:** name
        **Optional fields:** description, is_active
        """,
        tags=['Service Categories'],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ScCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Service Category Detail Management
    
    Manage individual service catalog categories.
    """
    queryset = ScCategory.objects.all()
    serializer_class = ScCategorySerializer
    
    @swagger_auto_schema(
        operation_summary="Get category details",
        operation_description="Retrieve detailed information about a specific service category.",
        tags=['Service Categories'],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Update category",
        operation_description="Update an existing service category. Supports both full update (PUT) and partial update (PATCH).",
        tags=['Service Categories'],
    )
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Partial update category",
        operation_description="Partially update an existing service category.",
        tags=['Service Categories'],
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="Deactivate category",
        operation_description="""
        Soft delete a category by setting is_active=False.
        This preserves data integrity while hiding the category from listings.
        """,
        tags=['Service Categories'],
    )
    def delete(self, request, *args, **kwargs):
        """Soft delete by setting is_active=False"""
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(
            {"message": "Category deactivated successfully"}, 
            status=status.HTTP_200_OK
        )


# =============================================================================
# CATALOG VIEWS
# =============================================================================

class ScCatalogListView(generics.ListAPIView):
    """
    List all service catalog items with optional filtering by category.
    """
    queryset = ScCatalog.objects.filter(is_active=True).order_by('-created_at')
    serializer_class = ScCatalogSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']

    @swagger_auto_schema(
        operation_summary="List all catalog items",
        operation_description="Retrieve a paginated list of all active catalog items. Optionally filter by category.",
        manual_parameters=[
            openapi.Parameter('sc_category', openapi.IN_QUERY, description="Filter by category ID", type=openapi.TYPE_STRING),
            openapi.Parameter('search', openapi.IN_QUERY, description="Search catalog items by name or description", type=openapi.TYPE_STRING),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Order by: name, -name, created_at, -created_at", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="Page number", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="Number of results per page (max 100)", type=openapi.TYPE_INTEGER),
        ],
        tags=['Catalog Items'],
    )
    def get(self, request, *args, **kwargs):
        sc_category = request.query_params.get('sc_category')
        if sc_category:
            self.queryset = self.queryset.filter(sc_category_id=sc_category)
        return super().get(request, *args, **kwargs)


class ScCatalogCreateView(generics.CreateAPIView):
    """
    Create New Catalog Item
    
    Add a new service catalog item to the system.
    """
    queryset = ScCatalog.objects.all()
    serializer_class = ScCatalogSerializer
    
    @swagger_auto_schema(
        operation_summary="Create a new catalog item",
        operation_description="""
        Create a new service catalog item linked to a workflow.
        
        **Required fields:** sc_category, name, wf_id
        **Optional fields:** description, form_json, is_active
        
        **form_json** should contain the JSON schema for the request form that users will fill out.
        """,
        tags=['Service Catalog'],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ScCatalogDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve a specific catalog item with full details
    PUT/PATCH: Update a catalog item
    DELETE: Soft delete (set is_active=False)
    """
    queryset = ScCatalog.objects.select_related('sc_category', 'wf_id')
    serializer_class = ScCatalogSerializer
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete by setting is_active=False"""
        instance = self.get_object()
        instance.is_active = False
        instance.save()
        return Response(
            {"message": "Catalog item deactivated successfully"}, 
            status=status.HTTP_200_OK
        )


@swagger_auto_schema(
    method='get',
    operation_summary="Get catalog items by category",
    operation_description="""
    Retrieve all catalog items belonging to a specific category.
    
    **Returns:**
    - Category information
    - List of catalog items in that category
    """,
    manual_parameters=[
        openapi.Parameter('category_id', openapi.IN_PATH, description="ID of the category", type=openapi.TYPE_INTEGER, required=True),
    ],
    responses={
        200: openapi.Response(
            description="Category and its catalog items",
            examples={
                "application/json": {
                    "category": {
                        "id": 1,
                        "name": "IT Services",
                        "description": "Information Technology services"
                    },
                    "catalogs": [
                        {
                            "id": 1,
                            "name": "Server Provisioning",
                            "sc_category_name": "IT Services",
                            "wf_name": "Provision Server Workflow"
                        }
                    ]
                }
            }
        ),
        404: openapi.Response(description="Category not found")
    },
    tags=['Service Catalog'],
)
@api_view(['GET'])
def catalog_by_category(request, category_id):
    """Get all catalog items for a specific category"""
    try:
        category = get_object_or_404(ScCategory, id=category_id, is_active=True)
        catalogs = ScCatalog.objects.filter(
            sc_category=category, 
            is_active=True
        ).select_related('wf_id')
        
        serializer = ScCatalogListSerializer(catalogs, many=True)
        return Response({
            'category': ScCategorySerializer(category).data,
            'catalogs': serializer.data
        })
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_400_BAD_REQUEST
        )


# =============================================================================
# REQUESTS VIEWS
# =============================================================================

class ScRequestsListView(generics.ListAPIView):
    """GET: List all requests"""
    queryset = ScRequests.objects.all().order_by('-created_at')
    serializer_class = ScRequestsSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['notes']
    ordering_fields = ['created_at', 'status']
    ordering = ['-created_at']

    @swagger_auto_schema(
        operation_summary="List all service requests",
        operation_description="Retrieve a paginated list of all service requests. Optionally filter by catalog.",
        manual_parameters=[
            openapi.Parameter('catalog', openapi.IN_QUERY, description="Filter by catalog ID", type=openapi.TYPE_STRING),
            openapi.Parameter('status', openapi.IN_QUERY, description="Filter by request status", type=openapi.TYPE_STRING),
            openapi.Parameter('search', openapi.IN_QUERY, description="Search requests by notes", type=openapi.TYPE_STRING),
            openapi.Parameter('ordering', openapi.IN_QUERY, description="Order by: created_at, -created_at, status", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="Page number", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="Number of results per page (max 100)", type=openapi.TYPE_INTEGER),
        ],
        tags=['Service Requests'],
    )
    def get(self, request, *args, **kwargs):
        catalog = request.query_params.get('catalog')
        if catalog:
            self.queryset = self.queryset.filter(catalog_id=catalog)
        return super().get(request, *args, **kwargs)


class ScRequestsCreateView(generics.CreateAPIView):
    """POST: Create a new request"""
    queryset = ScRequests.objects.all()
    serializer_class = ScRequestsCreateSerializer


class ScRequestsDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: Retrieve a specific request
    PUT/PATCH: Update a request
    DELETE: Delete a request
    """
    queryset = ScRequests.objects.select_related('catalog', 'catalog__sc_category')
    serializer_class = ScRequestsSerializer


@api_view(['PATCH'])
def update_request_status(request, pk):
    """Update only the status of a request"""
    try:
        request_obj = get_object_or_404(ScRequests, pk=pk)
        new_status = request.data.get('status')
        
        if not new_status:
            return Response(
                {'error': 'Status is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate status
        valid_statuses = ['draft', 'pending', 'approved', 'rejected', 'in_progress', 'completed', 'cancelled']
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        request_obj.status = new_status
        request_obj.save()
        
        serializer = ScRequestsSerializer(request_obj)
        return Response(serializer.data)
        
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['GET'])
def requests_by_status(request, status_filter):
    """Get all requests by status"""
    try:
        requests = ScRequests.objects.filter(
            status=status_filter
        ).select_related('catalog', 'catalog__sc_category').order_by('-created_at')
        
        # Apply pagination
        paginator = StandardResultsSetPagination()
        page = paginator.paginate_queryset(requests, request)
        
        if page is not None:
            serializer = ScRequestsSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = ScRequestsSerializer(requests, many=True)
        return Response(serializer.data)
        
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_400_BAD_REQUEST
        )


# =============================================================================
# DASHBOARD/STATS VIEWS
# =============================================================================

@swagger_auto_schema(
    method='get',
    operation_summary="Get dashboard statistics",
    operation_description="""
    Retrieve comprehensive statistics for the service catalog dashboard.
    
    **Provides:**
    - Category counts (total, active)
    - Catalog item counts (total, active)  
    - Request counts by status (draft, pending, approved, etc.)
    """,
    responses={
        200: openapi.Response(
            description="Dashboard statistics",
            examples={
                "application/json": {
                    "categories": {
                        "total": 5,
                        "active": 4
                    },
                    "catalogs": {
                        "total": 15,
                        "active": 12
                    },
                    "requests": {
                        "total": 50,
                        "draft": 5,
                        "pending": 10,
                        "approved": 8,
                        "rejected": 2,
                        "in_progress": 15,
                        "completed": 8,
                        "cancelled": 2
                    }
                }
            }
        )
    },
    tags=['Dashboard'],
)
@api_view(['GET'])
def dashboard_stats(request):
    """Get dashboard statistics"""
    try:
        stats = {
            'categories': {
                'total': ScCategory.objects.filter(is_active=True).count(),
                'active': ScCategory.objects.filter(is_active=True).count()
            },
            'catalogs': {
                'total': ScCatalog.objects.filter(is_active=True).count(),
                'active': ScCatalog.objects.filter(is_active=True).count()
            },
            'requests': {
                'total': ScRequests.objects.count(),
                'draft': ScRequests.objects.filter(status='draft').count(),
                'pending': ScRequests.objects.filter(status='pending').count(),
                'approved': ScRequests.objects.filter(status='approved').count(),
                'rejected': ScRequests.objects.filter(status='rejected').count(),
                'in_progress': ScRequests.objects.filter(status='in_progress').count(),
                'completed': ScRequests.objects.filter(status='completed').count(),
                'cancelled': ScRequests.objects.filter(status='cancelled').count(),
            }
        }
        
        return Response(stats)
        
    except Exception as e:
        return Response(
            {'error': str(e)}, 
            status=status.HTTP_400_BAD_REQUEST
        )
