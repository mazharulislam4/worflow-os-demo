# workflow_builder/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async


class WorkflowConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.execution_id = self.scope['url_route']['kwargs']['execution_id']
        self.room_group_name = f'workflow_{self.execution_id}'

        # Allow all connections for demo
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()
        
        # Send connection confirmation
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'event_type': 'websocket_connected',
            'data': {
                'execution_id': self.execution_id,
                'message': 'WebSocket connected successfully'
            },
            'timestamp': None
        }))

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get('type', '')
        
        if message_type == 'ping':
            await self.send(text_data=json.dumps({
                'type': 'pong',
                'timestamp': text_data_json.get('timestamp')
            }))

    async def workflow_update(self, event):
        from datetime import datetime
        await self.send(text_data=json.dumps({
            'type': 'workflow_update',
            'event_type': event['event_type'],
            'data': event['data'],
            'timestamp': event.get('timestamp', datetime.now().isoformat())
        }))
