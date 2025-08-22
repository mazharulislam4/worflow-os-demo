#!/usr/bin/env python3

import json
import requests
import time
from typing import Dict, Any, Optional

# Test JSON structure - simplified version for testing
test_workflow_data: Dict[str, Any] = {
    "jobs": [
        {
            "type": "Start",
            "attributes": {
                "label": "💎 Start Crypto Analysis",
                "nodeId": "start_crypto",
                "description": "Initialize cryptocurrency market analysis",
                "triggerOnStart": True
            },
            "connections": [
                {
                    "targetJobId": "crypto_api"
                }
            ],
            "dependencies": [],
            "isConditional": False
        },
        {
            "type": "APICall",
            "attributes": {
                "url": "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,dogecoin&vs_currencies=usd&include_24hr_change=true",
                "label": "💰 Fetch Crypto Prices",
                "method": "GET",
                "nodeId": "crypto_api",
                "headers": {
                    "Accept": "application/json",
                    "Content-Type": "application/json"
                },
                "retries": 3,
                "timeout": 30000,
                "description": "Get cryptocurrency prices from CoinGecko API"
            },
            "connections": [
                {
                    "targetJobId": "end_crypto"
                }
            ],
            "dependencies": [
                {
                    "sourceJobId": "start_crypto"
                }
            ],
            "isConditional": False
        },
        {
            "type": "End",
            "attributes": {
                "label": "🏆 Analysis Complete",
                "nodeId": "end_crypto",
                "description": "Cryptocurrency analysis workflow completed with AI insights"
            },
            "connections": [],
            "dependencies": [
                {
                    "sourceJobId": "crypto_api"
                }
            ],
            "isConditional": False
        }
    ],
    "executionFlow": {
        "startNode": "start_crypto",
        "totalJobs": 3,
        "hasConditionalFlow": False
    }
}

# Test workflow creation and execution
def test_workflow() -> Optional[str]:
    print("🚀 Testing workflow creation and execution...")
    
    # Create workflow
    create_data = {
        "name": "Test Crypto Analysis Workflow",
        "description": "Test workflow with fixed JSON structure",
        "execute": True,
        "workflow": test_workflow_data
    }
    
    try:
        print("📝 Creating and executing workflow...")
        response = requests.post(
            "http://localhost:8000/workflow/api/execute/",
            json=create_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Workflow created and executed successfully!")
            print(f"   Workflow ID: {result.get('workflow_id')}")
            print(f"   Execution ID: {result.get('execution_id')}")
            print(f"   Status: {result.get('status')}")
            return result.get('execution_id')
        else:
            print(f"❌ Error creating workflow: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None

if __name__ == "__main__":
    execution_id = test_workflow()
    if execution_id:
        print(f"🔍 Check execution status at: http://localhost:8000/workflow/api/executions/{execution_id}/status/")
        print("🌐 Monitor real-time updates via WebSocket on channel: workflow_{execution_id}")
