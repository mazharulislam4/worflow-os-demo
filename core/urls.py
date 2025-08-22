from django.contrib import admin # pyright: ignore[reportMissingModuleSource]
from django.urls import path, include, re_path # type: ignore
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# =============================================================================
# SWAGGER/OPENAPI SCHEMA CONFIGURATION
# =============================================================================

schema_view = get_schema_view(
    openapi.Info(
        title="Workflow Builder & Service Management API",
        default_version='v1',
        description="""
# Workflow Builder & Service Management API

This API provides comprehensive workflow automation and service catalog management capabilities.

## Features

### 🔄 Workflow Management
- Create and manage automated workflows
- Execute workflows with real-time monitoring
- Support for multiple execution environments (Docker, local)
- WebSocket-based real-time updates

### 📋 Service Catalog Management
- Organize services by categories
- Create service catalog items with form schemas
- Submit and track service requests
- Dashboard analytics and reporting

## Authentication
Currently, no authentication is required for API access.

## Real-time Features
- WebSocket connections for live workflow execution updates
- Real-time job status and output streaming
- Live dashboard metrics

## Supported Workflow Types
- **Script Execution**: Python, Node.js, C# scripts
- **API Calls**: HTTP requests with various methods
- **Conditional Logic**: Decision-based workflow routing
- **Docker Integration**: Containerized execution environments

## API Conventions
- All endpoints follow RESTful principles
- Pagination is available for list endpoints (page, page_size)
- Search and filtering supported on most list endpoints
- Consistent error response format
        """,
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="admin@example.com"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path("admin/", admin.site.urls),
    
    # =============================================================================
    # API DOCUMENTATION
    # =============================================================================
    
    # Swagger UI (interactive documentation)
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    
    # ReDoc (alternative documentation view)
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    
    # =============================================================================
    # APPLICATION APIs
    # =============================================================================
    
    path("workflow/", include("workflow_builder.urls")),
    path("api/sm/", include("sm.urls")),  # Service Management APIs
]
