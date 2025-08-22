# workflow_builder/routing.py
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'workflow/ws/execution/(?P<execution_id>[^/]+)/$', consumers.WorkflowConsumer.as_asgi()),
]
