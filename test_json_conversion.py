#!/usr/bin/env python3

import json
import sys
import os

# Add the parent directory to the path so we can import wfcore
sys.path.insert(0, '/Users/mazharuislam/works/Python project/wf-builder')

from wfcore.schema import BackendJobsConfig

# Test JSON structure
test_json = {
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
                    "targetJobId": "csharp_analyzer"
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

try:
    print("🔍 Testing JSON conversion to BackendJobsConfig...")
    print(f"JSON structure: {json.dumps(test_json, indent=2)}")
    
    # Try to parse the JSON
    config = BackendJobsConfig.parse_obj(test_json)
    print("✅ Successfully parsed BackendJobsConfig!")
    
    print(f"Number of jobs: {len(config.jobs)}")
    print(f"Execution flow: {config.executionFlow}")
    
    # Test job_node_id property
    for job in config.jobs:
        print(f"Job: {job.type}, node_id: {job.node_id}, job_node_id: {job.job_node_id}")
        print(f"  Attributes: {job.attributes}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
