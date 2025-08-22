#!/usr/bin/env python3
"""
Test script for Service Catalog API endpoints
Run this after starting the Django server to test all endpoints
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000/api/sm"

def test_api_endpoints():
    print("🚀 Testing Service Catalog API Endpoints")
    print("=" * 50)
    
    # Test 1: Create Categories
    print("\n1. Testing Categories...")
    
    # Create categories
    categories_data = [
        {"name": "IT Services", "description": "Information Technology related services"},
        {"name": "HR Services", "description": "Human Resources services"},
        {"name": "Facilities", "description": "Facility management services"}
    ]
    
    created_categories = []
    for cat_data in categories_data:
        response = requests.post(f"{BASE_URL}/categories/", json=cat_data)
        if response.status_code == 201:
            created_categories.append(response.json())
            print(f"✅ Created category: {cat_data['name']}")
        else:
            print(f"❌ Failed to create category: {cat_data['name']} - {response.status_code}")
    
    # List categories
    response = requests.get(f"{BASE_URL}/categories/")
    if response.status_code == 200:
        print(f"✅ Listed categories: {len(response.json()['results'])} found")
    else:
        print(f"❌ Failed to list categories - {response.status_code}")
    
    # Test 2: Create Catalogs (requires existing workflows)
    print("\n2. Testing Catalogs...")
    
    if created_categories:
        # First check if we have any workflows
        try:
            workflows_response = requests.get("http://localhost:8000/workflow/workflows/")
            if workflows_response.status_code == 200:
                workflows = workflows_response.json()
                if workflows.get('results'):
                    workflow_id = workflows['results'][0]['id']
                    
                    catalog_data = {
                        "sc_category": created_categories[0]['id'],
                        "name": "Server Provisioning",
                        "description": "Provision a new server",
                        "wf_id": workflow_id,
                        "form_json": {
                            "fields": [
                                {"name": "server_type", "type": "select", "options": ["web", "database", "app"]},
                                {"name": "environment", "type": "select", "options": ["dev", "staging", "prod"]},
                                {"name": "cpu_cores", "type": "number", "min": 1, "max": 16},
                                {"name": "memory_gb", "type": "number", "min": 1, "max": 64}
                            ]
                        }
                    }
                    
                    response = requests.post(f"{BASE_URL}/catalogs/create/", json=catalog_data)
                    if response.status_code == 201:
                        created_catalog = response.json()
                        print(f"✅ Created catalog: {catalog_data['name']}")
                        
                        # Test 3: Create Requests
                        print("\n3. Testing Requests...")
                        
                        request_data = {
                            "catalog": created_catalog['id'],
                            "status": "pending",
                            "assigned_type": "auto",
                            "request_data": {
                                "server_type": "web",
                                "environment": "dev",
                                "cpu_cores": 4,
                                "memory_gb": 8
                            },
                            "notes": "Urgent request for new development environment"
                        }
                        
                        response = requests.post(f"{BASE_URL}/requests/create/", json=request_data)
                        if response.status_code == 201:
                            created_request = response.json()
                            print(f"✅ Created request: {created_request['id']}")
                            
                            # Test status update
                            status_update = {"status": "approved"}
                            response = requests.patch(
                                f"{BASE_URL}/requests/{created_request['id']}/status/",
                                json=status_update
                            )
                            if response.status_code == 200:
                                print("✅ Updated request status to approved")
                            else:
                                print(f"❌ Failed to update request status - {response.status_code}")
                        else:
                            print(f"❌ Failed to create request - {response.status_code}")
                    else:
                        print(f"❌ Failed to create catalog - {response.status_code}")
                        print(response.text)
                else:
                    print("⚠️  No workflows found. Please create a workflow first.")
            else:
                print("⚠️  Could not fetch workflows. Workflow service might not be running.")
        except requests.exceptions.ConnectionError:
            print("⚠️  Could not connect to workflow service. Skipping catalog creation.")
    
    # Test 4: Dashboard Stats
    print("\n4. Testing Dashboard Stats...")
    response = requests.get(f"{BASE_URL}/dashboard/stats/")
    if response.status_code == 200:
        stats = response.json()
        print("✅ Dashboard stats retrieved:")
        print(f"   📁 Categories: {stats['categories']['total']}")
        print(f"   📋 Catalogs: {stats['catalogs']['total']}")
        print(f"   📝 Requests: {stats['requests']['total']}")
    else:
        print(f"❌ Failed to get dashboard stats - {response.status_code}")
    
    # Test 5: List all data
    print("\n5. Testing List Endpoints...")
    
    endpoints = [
        ("categories", "Categories"),
        ("catalogs", "Catalogs"),
        ("requests", "Requests")
    ]
    
    for endpoint, name in endpoints:
        response = requests.get(f"{BASE_URL}/{endpoint}/")
        if response.status_code == 200:
            data = response.json()
            count = len(data.get('results', data))
            print(f"✅ {name}: {count} items")
        else:
            print(f"❌ Failed to list {name.lower()} - {response.status_code}")
    
    print("\n" + "=" * 50)
    print("🎉 API Testing Complete!")
    print("\nAPI Endpoints Available:")
    print("📁 Categories:")
    print("   GET/POST  /api/sm/categories/")
    print("   GET/PUT/DELETE  /api/sm/categories/{id}/")
    print("\n📋 Catalogs:")
    print("   GET  /api/sm/catalogs/")
    print("   POST  /api/sm/catalogs/create/")
    print("   GET/PUT/DELETE  /api/sm/catalogs/{id}/")
    print("   GET  /api/sm/catalogs/category/{category_id}/")
    print("\n📝 Requests:")
    print("   GET  /api/sm/requests/")
    print("   POST  /api/sm/requests/create/")
    print("   GET/PUT/DELETE  /api/sm/requests/{id}/")
    print("   PATCH  /api/sm/requests/{id}/status/")
    print("   GET  /api/sm/requests/status/{status}/")
    print("\n📊 Dashboard:")
    print("   GET  /api/sm/dashboard/stats/")


if __name__ == "__main__":
    try:
        test_api_endpoints()
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to Django server.")
        print("Please ensure the server is running with: python manage.py runserver")
    except Exception as e:
        print(f"❌ Error running tests: {e}")
