from django.urls import path
from . import views

app_name = 'sm'

urlpatterns = [
    # =============================================================================
    # CATEGORY URLS
    # =============================================================================
    path('categories/', views.ScCategoryListCreateView.as_view(), name='category-list-create'),
    path('categories/<int:pk>/', views.ScCategoryDetailView.as_view(), name='category-detail'),
    
    # =============================================================================
    # CATALOG URLS
    # =============================================================================
    path('catalogs/', views.ScCatalogListView.as_view(), name='catalog-list'),
    path('catalogs/create/', views.ScCatalogCreateView.as_view(), name='catalog-create'),
    path('catalogs/<int:pk>/', views.ScCatalogDetailView.as_view(), name='catalog-detail'),
    path('catalogs/category/<int:category_id>/', views.catalog_by_category, name='catalog-by-category'),
    
    # =============================================================================
    # REQUESTS URLS
    # =============================================================================
    path('requests/', views.ScRequestsListView.as_view(), name='requests-list'),
    path('requests/create/', views.ScRequestsCreateView.as_view(), name='requests-create'),
    path('requests/<uuid:pk>/', views.ScRequestsDetailView.as_view(), name='requests-detail'),
    path('requests/<uuid:pk>/status/', views.update_request_status, name='update-request-status'),
    path('requests/status/<str:status_filter>/', views.requests_by_status, name='requests-by-status'),
    
    # =============================================================================
    # DASHBOARD/STATS URLS
    # =============================================================================
    path('dashboard/stats/', views.dashboard_stats, name='dashboard-stats'),
]
