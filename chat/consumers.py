import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from .models import Room, Message
from django.contrib.auth.models import User

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'chat_{self.room_name}'

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        username = data['username']
        room = data['room']
        message = data['message']

        # Text message (Save to DB)
        await self.save_message(username, room, message)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'username': username
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'text',
            'message': event['message'],
            'username': event['username']
        }))

    @sync_to_async
    def save_message(self, username, room, message):
        user, _ = User.objects.get_or_create(username=username)
        room_obj, _ = Room.objects.get_or_create(name=room)
        Message.objects.create(user=user, room=room_obj, content=message)
