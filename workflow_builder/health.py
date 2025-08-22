from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json

@require_http_methods(["GET"])
@csrf_exempt
def health_check(request):
    """Health check endpoint for Docker"""
    return JsonResponse({
        "status": "healthy",
        "service": "workflow-builder",
        "version": "1.0.0"
    })
