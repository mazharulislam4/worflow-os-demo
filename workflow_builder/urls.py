# workflow_builder/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .health import health_check

router = DefaultRouter()
router.register(r'workflows', views.WorkflowViewSet, basename='workflow')
router.register(r'executions', views.WorkflowExecutionViewSet, basename='execution')
router.register(r'jobs', views.JobExecutionViewSet, basename='job')

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/execute/', views.create_workflow_from_json, name='execute_workflow'),
    path('api/health/', health_check, name='health_check'),
]
