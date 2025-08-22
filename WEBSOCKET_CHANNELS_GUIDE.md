# WebSocket Channels Guide for Workflow Builder

This guide explains how to use WebSocket channels to receive real-time updates during workflow execution in the Workflow Builder API.

## Table of Contents

1. [Overview](#overview)
2. [API Endpoints](#api-endpoints)
3. [WebSocket Connection](#websocket-connection)
4. [Message Types](#message-types)
5. [Client Implementation Examples](#client-implementation-examples)
6. [Complete Workflow](#complete-workflow)
7. [Error Handling](#error-handling)
8. [Best Practices](#best-practices)

## Overview

The Workflow Builder supports real-time monitoring of workflow execution through WebSocket channels. When you execute a workflow, you can connect to a WebSocket channel to receive live updates about:

- Workflow execution status
- Individual job progress
- Job completion results
- Error messages
- Real-time logs

## API Endpoints

### 1. Execute Workflow with Real-time Updates

**Endpoint:** `POST /workflow/api/execute/`

**Description:** Creates and executes a workflow, returning an execution ID for WebSocket connection.

**Request Body:**
```json
{
  "name": "My Workflow",
  "description": "Example workflow description",
  "execute": true,
  "workflow": {
    "jobs": {
      "start": {
        "job_type": "start"
      },
      "fetch_data": {
        "job_type": "apicall",
        "url": "https://api.example.com/data",
        "method": "GET",
        "depends_on": ["start"]
      },
      "process_data": {
        "job_type": "script",
        "language": "python",
        "script": "print('Processing data:', context.get_result('fetch_data'))",
        "depends_on": ["fetch_data"]
      },
      "end": {
        "job_type": "end",
        "depends_on": ["process_data"]
      }
    }
  }
}
```

**Response:**
```json
{
  "workflow_id": "456e7890-e89b-12d3-a456-426614174111",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "started"
}
```

### 2. Execute Existing Workflow

**Endpoint:** `POST /workflow/api/workflows/{workflow_id}/execute/`

**Description:** Executes an existing workflow by ID.

**Response:**
```json
{
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "started",
  "workflow_id": "456e7890-e89b-12d3-a456-426614174111",
  "message": "Workflow execution started. Connect to WebSocket channel 'workflow_123e4567-e89b-12d3-a456-426614174000' for real-time updates."
}
```

### 3. Get Execution Status

**Endpoint:** `GET /workflow/api/executions/{execution_id}/status/`

**Description:** Get current execution status with job details.

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "running",
  "started_at": "2024-01-15T10:30:00Z",
  "completed_at": null,
  "result": null,
  "jobs": [
    {
      "id": "job-123",
      "job_id": "start_job",
      "status": "completed",
      "result": "Workflow started",
      "error": null,
      "started_at": "2024-01-15T10:30:00Z",
      "completed_at": "2024-01-15T10:30:15Z"
    }
  ]
}
```

## WebSocket Connection

### Connection URL

```
ws://localhost:8000/ws/workflow/{execution_id}/
```

### Channel Group Name

Each workflow execution creates a unique channel group:
```
workflow_{execution_id}
```

Example: `workflow_123e4567-e89b-12d3-a456-426614174000`

## Message Types

The WebSocket sends different types of messages during workflow execution:

### 1. Status Update
```json
{
  "type": "status_update",
  "message": "Initializing workflow executor...",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 2. Job Started
```json
{
  "type": "job_started",
  "job_id": "fetch_data",
  "message": "Starting job: fetch_data",
  "timestamp": "2024-01-15T10:30:15Z"
}
```

### 3. Job Progress
```json
{
  "type": "job_progress",
  "job_id": "fetch_data",
  "progress": 50,
  "message": "Downloading data...",
  "timestamp": "2024-01-15T10:30:30Z"
}
```

### 4. Job Completed
```json
{
  "type": "job_completed",
  "job_id": "fetch_data",
  "result": {
    "data": "API response data",
    "status_code": 200
  },
  "success": true,
  "message": "Job completed successfully",
  "timestamp": "2024-01-15T10:30:45Z"
}
```

### 5. Job Error
```json
{
  "type": "job_error",
  "job_id": "fetch_data",
  "error": "Connection timeout",
  "timestamp": "2024-01-15T10:30:45Z"
}
```

### 6. Execution Completed
```json
{
  "type": "execution_completed",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "result": {
    "success": true,
    "total_jobs": 4,
    "completed_jobs": 4,
    "failed_jobs": 0,
    "job_results": {
      "start": {"status": "completed", "result": "Started"},
      "fetch_data": {"status": "completed", "result": "Data fetched"},
      "process_data": {"status": "completed", "result": "Data processed"},
      "end": {"status": "completed", "result": "Completed"}
    }
  },
  "completed_at": "2024-01-15T10:35:00Z",
  "total_jobs": 4,
  "success": true,
  "message": "Workflow execution completed successfully!"
}
```

### 7. Execution Failed
```json
{
  "type": "execution_failed",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "error": "Script execution failed",
  "failed_at": "2024-01-15T10:32:00Z",
  "message": "Workflow execution failed: Script execution failed"
}
```

## Client Implementation Examples

### JavaScript (Browser)

```javascript
class WorkflowMonitor {
  constructor(executionId) {
    this.executionId = executionId;
    this.websocket = null;
    this.callbacks = {
      onStatusUpdate: [],
      onJobStarted: [],
      onJobCompleted: [],
      onJobError: [],
      onExecutionCompleted: [],
      onExecutionFailed: []
    };
  }

  connect() {
    const wsUrl = `ws://localhost:8000/ws/workflow/${this.executionId}/`;
    this.websocket = new WebSocket(wsUrl);

    this.websocket.onopen = () => {
      console.log('WebSocket connected');
    };

    this.websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleMessage(data);
    };

    this.websocket.onclose = () => {
      console.log('WebSocket disconnected');
    };

    this.websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }

  handleMessage(data) {
    console.log('Received message:', data);
    
    switch(data.type) {
      case 'status_update':
        this.callbacks.onStatusUpdate.forEach(cb => cb(data));
        break;
      case 'job_started':
        this.callbacks.onJobStarted.forEach(cb => cb(data));
        break;
      case 'job_completed':
        this.callbacks.onJobCompleted.forEach(cb => cb(data));
        break;
      case 'job_error':
        this.callbacks.onJobError.forEach(cb => cb(data));
        break;
      case 'execution_completed':
        this.callbacks.onExecutionCompleted.forEach(cb => cb(data));
        break;
      case 'execution_failed':
        this.callbacks.onExecutionFailed.forEach(cb => cb(data));
        break;
    }
  }

  // Event listeners
  onStatusUpdate(callback) {
    this.callbacks.onStatusUpdate.push(callback);
  }

  onJobStarted(callback) {
    this.callbacks.onJobStarted.push(callback);
  }

  onJobCompleted(callback) {
    this.callbacks.onJobCompleted.push(callback);
  }

  onJobError(callback) {
    this.callbacks.onJobError.push(callback);
  }

  onExecutionCompleted(callback) {
    this.callbacks.onExecutionCompleted.push(callback);
  }

  onExecutionFailed(callback) {
    this.callbacks.onExecutionFailed.push(callback);
  }

  disconnect() {
    if (this.websocket) {
      this.websocket.close();
    }
  }
}

// Usage Example
async function executeWorkflowWithMonitoring() {
  // 1. Execute workflow
  const response = await fetch('/workflow/api/execute/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      name: "Test Workflow",
      execute: true,
      workflow: {
        jobs: {
          start: { job_type: "start" },
          end: { job_type: "end", depends_on: ["start"] }
        }
      }
    })
  });

  const result = await response.json();
  const executionId = result.execution_id;

  // 2. Connect to WebSocket for real-time updates
  const monitor = new WorkflowMonitor(executionId);
  
  monitor.onStatusUpdate((data) => {
    console.log('Status:', data.message);
    updateStatusDisplay(data.message);
  });

  monitor.onJobStarted((data) => {
    console.log('Job started:', data.job_id);
    markJobAsStarted(data.job_id);
  });

  monitor.onJobCompleted((data) => {
    console.log('Job completed:', data.job_id, data.result);
    markJobAsCompleted(data.job_id, data.result);
  });

  monitor.onJobError((data) => {
    console.error('Job error:', data.job_id, data.error);
    markJobAsError(data.job_id, data.error);
  });

  monitor.onExecutionCompleted((data) => {
    console.log('Workflow completed:', data.result);
    showCompletionMessage(data.result);
    monitor.disconnect();
  });

  monitor.onExecutionFailed((data) => {
    console.error('Workflow failed:', data.error);
    showErrorMessage(data.error);
    monitor.disconnect();
  });

  monitor.connect();
}

// UI Helper Functions
function updateStatusDisplay(message) {
  document.getElementById('status').textContent = message;
}

function markJobAsStarted(jobId) {
  const element = document.getElementById(`job-${jobId}`);
  element.className = 'job running';
}

function markJobAsCompleted(jobId, result) {
  const element = document.getElementById(`job-${jobId}`);
  element.className = 'job completed';
  element.title = JSON.stringify(result);
}

function markJobAsError(jobId, error) {
  const element = document.getElementById(`job-${jobId}`);
  element.className = 'job error';
  element.title = error;
}

function showCompletionMessage(result) {
  alert(`Workflow completed! ${result.completed_jobs}/${result.total_jobs} jobs successful`);
}

function showErrorMessage(error) {
  alert(`Workflow failed: ${error}`);
}
```

### Python Client

```python
import asyncio
import websockets
import json
import requests

class WorkflowMonitor:
    def __init__(self, execution_id, base_url="ws://localhost:8000"):
        self.execution_id = execution_id
        self.base_url = base_url
        self.websocket = None
        
    async def connect(self):
        uri = f"{self.base_url}/ws/workflow/{self.execution_id}/"
        self.websocket = await websockets.connect(uri)
        print(f"Connected to WebSocket: {uri}")
        
    async def listen(self):
        if not self.websocket:
            raise Exception("Not connected. Call connect() first.")
            
        try:
            async for message in self.websocket:
                data = json.loads(message)
                await self.handle_message(data)
        except websockets.exceptions.ConnectionClosed:
            print("WebSocket connection closed")
        
    async def handle_message(self, data):
        message_type = data.get('type')
        print(f"Received {message_type}: {data}")
        
        if message_type == 'status_update':
            await self.on_status_update(data)
        elif message_type == 'job_started':
            await self.on_job_started(data)
        elif message_type == 'job_completed':
            await self.on_job_completed(data)
        elif message_type == 'job_error':
            await self.on_job_error(data)
        elif message_type == 'execution_completed':
            await self.on_execution_completed(data)
        elif message_type == 'execution_failed':
            await self.on_execution_failed(data)
    
    async def on_status_update(self, data):
        print(f"Status: {data['message']}")
    
    async def on_job_started(self, data):
        print(f"Job started: {data['job_id']}")
    
    async def on_job_completed(self, data):
        print(f"Job completed: {data['job_id']} - {data.get('result', 'No result')}")
    
    async def on_job_error(self, data):
        print(f"Job error: {data['job_id']} - {data['error']}")
    
    async def on_execution_completed(self, data):
        print(f"Workflow completed successfully!")
        print(f"Total jobs: {data['total_jobs']}")
        print(f"Success: {data['success']}")
        
    async def on_execution_failed(self, data):
        print(f"Workflow failed: {data['error']}")
        
    async def disconnect(self):
        if self.websocket:
            await self.websocket.close()

# Usage Example
async def execute_and_monitor_workflow():
    # 1. Execute workflow via HTTP API
    workflow_data = {
        "name": "Python Test Workflow",
        "execute": True,
        "workflow": {
            "jobs": {
                "start": {"job_type": "start"},
                "script_job": {
                    "job_type": "script",
                    "language": "python",
                    "script": "print('Hello from Python workflow!')",
                    "depends_on": ["start"]
                },
                "end": {"job_type": "end", "depends_on": ["script_job"]}
            }
        }
    }
    
    response = requests.post(
        'http://localhost:8000/workflow/api/execute/',
        json=workflow_data,
        headers={'Content-Type': 'application/json'}
    )
    
    if response.status_code == 200:
        result = response.json()
        execution_id = result['execution_id']
        print(f"Workflow started with execution ID: {execution_id}")
        
        # 2. Connect to WebSocket for monitoring
        monitor = WorkflowMonitor(execution_id)
        await monitor.connect()
        await monitor.listen()
        await monitor.disconnect()
    else:
        print(f"Failed to start workflow: {response.text}")

# Run the example
if __name__ == "__main__":
    asyncio.run(execute_and_monitor_workflow())
```

### React Hook Example

```javascript
import { useState, useEffect, useCallback } from 'react';

export const useWorkflowMonitor = (executionId) => {
  const [websocket, setWebsocket] = useState(null);
  const [status, setStatus] = useState('disconnected');
  const [messages, setMessages] = useState([]);
  const [jobs, setJobs] = useState({});
  const [executionStatus, setExecutionStatus] = useState(null);

  const connect = useCallback(() => {
    if (!executionId) return;

    const ws = new WebSocket(`ws://localhost:8000/ws/workflow/${executionId}/`);
    
    ws.onopen = () => {
      setStatus('connected');
      console.log('WebSocket connected');
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages(prev => [...prev, data]);
      
      switch(data.type) {
        case 'job_started':
          setJobs(prev => ({
            ...prev,
            [data.job_id]: { ...prev[data.job_id], status: 'running' }
          }));
          break;
        
        case 'job_completed':
          setJobs(prev => ({
            ...prev,
            [data.job_id]: { 
              ...prev[data.job_id], 
              status: 'completed',
              result: data.result 
            }
          }));
          break;
        
        case 'job_error':
          setJobs(prev => ({
            ...prev,
            [data.job_id]: { 
              ...prev[data.job_id], 
              status: 'error',
              error: data.error 
            }
          }));
          break;
        
        case 'execution_completed':
        case 'execution_failed':
          setExecutionStatus(data);
          break;
      }
    };

    ws.onclose = () => {
      setStatus('disconnected');
      console.log('WebSocket disconnected');
    };

    ws.onerror = (error) => {
      setStatus('error');
      console.error('WebSocket error:', error);
    };

    setWebsocket(ws);
  }, [executionId]);

  const disconnect = useCallback(() => {
    if (websocket) {
      websocket.close();
      setWebsocket(null);
    }
  }, [websocket]);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    status,
    messages,
    jobs,
    executionStatus,
    connect,
    disconnect
  };
};

// Component usage
const WorkflowMonitorComponent = ({ executionId }) => {
  const { status, messages, jobs, executionStatus } = useWorkflowMonitor(executionId);

  return (
    <div>
      <div>Connection Status: {status}</div>
      <div>Execution Status: {executionStatus?.status || 'Running'}</div>
      
      <div>
        <h3>Jobs</h3>
        {Object.entries(jobs).map(([jobId, job]) => (
          <div key={jobId} className={`job ${job.status}`}>
            {jobId}: {job.status}
            {job.error && <div className="error">{job.error}</div>}
          </div>
        ))}
      </div>
      
      <div>
        <h3>Messages</h3>
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.type}`}>
            [{msg.type}] {msg.message || JSON.stringify(msg)}
          </div>
        ))}
      </div>
    </div>
  );
};
```

## Complete Workflow

Here's a complete example of executing a workflow and monitoring it:

### 1. Create and Execute Workflow

```bash
curl -X POST http://localhost:8000/workflow/api/execute/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Data Processing Pipeline",
    "description": "Fetch and process data from external API",
    "execute": true,
    "workflow": {
      "jobs": {
        "start": {
          "job_type": "start"
        },
        "fetch_users": {
          "job_type": "apicall",
          "url": "https://jsonplaceholder.typicode.com/users",
          "method": "GET",
          "depends_on": ["start"]
        },
        "process_users": {
          "job_type": "script",
          "language": "python",
          "script": "users = context.get_result('\''fetch_users'\'')\nprint(f'\''Found {len(users)} users'\'')\nfor user in users[:3]:\n    print(f'\''User: {user[\"name\"]} - {user[\"email\"]}'\'')",
          "depends_on": ["fetch_users"]
        },
        "end": {
          "job_type": "end",
          "depends_on": ["process_users"]
        }
      }
    }
  }'
```

### 2. Expected Response

```json
{
  "workflow_id": "456e7890-e89b-12d3-a456-426614174111",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "started"
}
```

### 3. Connect to WebSocket

```javascript
const executionId = "123e4567-e89b-12d3-a456-426614174000";
const ws = new WebSocket(`ws://localhost:8000/ws/workflow/${executionId}/`);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log(data);
};
```

### 4. Expected WebSocket Messages

```javascript
// 1. Status update
{
  "type": "status_update",
  "message": "Initializing workflow executor..."
}

// 2. Job started
{
  "type": "job_started",
  "job_id": "start",
  "message": "Starting job: start"
}

// 3. Job completed
{
  "type": "job_completed",
  "job_id": "start",
  "result": "Started",
  "success": true
}

// 4. Next job started
{
  "type": "job_started",
  "job_id": "fetch_users",
  "message": "Starting job: fetch_users"
}

// 5. Job completed with data
{
  "type": "job_completed",
  "job_id": "fetch_users",
  "result": [
    {"id": 1, "name": "Leanne Graham", "email": "Sincere@april.biz"},
    // ... more users
  ],
  "success": true
}

// 6. Final completion
{
  "type": "execution_completed",
  "execution_id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "completed",
  "result": {
    "success": true,
    "total_jobs": 4,
    "completed_jobs": 4,
    "failed_jobs": 0
  },
  "message": "Workflow execution completed successfully!"
}
```

## Error Handling

### Connection Errors

```javascript
ws.onerror = (error) => {
  console.error('WebSocket error:', error);
  // Implement reconnection logic
  setTimeout(() => {
    connectWebSocket();
  }, 5000);
};

ws.onclose = (event) => {
  if (event.code !== 1000) {
    console.log('Connection lost, attempting to reconnect...');
    setTimeout(() => {
      connectWebSocket();
    }, 3000);
  }
};
```

### Execution Errors

```javascript
monitor.onExecutionFailed((data) => {
  console.error('Workflow execution failed:', data.error);
  
  // Show user-friendly error message
  showNotification('error', `Workflow failed: ${data.error}`);
  
  // Log detailed error for debugging
  console.error('Full error data:', data);
  
  // Optionally retry or allow manual retry
  showRetryButton(data.execution_id);
});
```

## Best Practices

### 1. Connection Management

- Always handle connection failures gracefully
- Implement reconnection logic with exponential backoff
- Close WebSocket connections when components unmount

### 2. Message Handling

- Parse and validate all incoming messages
- Handle unknown message types gracefully
- Store messages for debugging purposes

### 3. UI Updates

- Update UI incrementally based on job progress
- Show clear status indicators for each job
- Provide detailed error information when jobs fail

### 4. Performance

- Limit the number of stored messages to prevent memory leaks
- Debounce UI updates if receiving frequent messages
- Use efficient data structures for job tracking

### 5. Security

- Always validate execution IDs before connecting
- Implement proper authentication if required
- Use secure WebSocket connections (wss://) in production

### 6. Testing

```javascript
// Mock WebSocket for testing
class MockWebSocket {
  constructor(url) {
    this.url = url;
    this.readyState = WebSocket.CONNECTING;
    setTimeout(() => {
      this.readyState = WebSocket.OPEN;
      this.onopen?.();
    }, 100);
  }
  
  send(data) {
    // Mock sending
  }
  
  close() {
    this.readyState = WebSocket.CLOSED;
    this.onclose?.();
  }
  
  // Simulate receiving messages
  simulateMessage(data) {
    this.onmessage?.({ data: JSON.stringify(data) });
  }
}

// Use in tests
const mockWs = new MockWebSocket('ws://test');
mockWs.simulateMessage({
  type: 'job_completed',
  job_id: 'test_job',
  result: 'success'
});
```

## Troubleshooting

### Common Issues

1. **WebSocket connection fails**
   - Check if Django Channels is properly configured
   - Verify the WebSocket URL format
   - Ensure the execution ID exists

2. **No messages received**
   - Verify the workflow is actually executing
   - Check Django logs for errors
   - Confirm Redis is running (required for channels)

3. **Messages arrive out of order**
   - This is normal behavior; implement message queuing if order matters
   - Use timestamps to sort messages chronologically

4. **Connection drops frequently**
   - Check network stability
   - Implement robust reconnection logic
   - Consider using heartbeat/ping messages

### Debug Mode

Enable debug logging to see all WebSocket activity:

```javascript
const DEBUG = true;

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (DEBUG) {
    console.log('[WebSocket Debug]', {
      timestamp: new Date().toISOString(),
      type: data.type,
      data: data
    });
  }
  
  handleMessage(data);
};
```

This guide provides everything you need to implement real-time workflow monitoring using WebSocket channels. The examples show different client implementations and best practices for robust, production-ready applications.
