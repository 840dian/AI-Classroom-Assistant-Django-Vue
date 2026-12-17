# @Time    : 2026/12/15 21:50
# @Author  : weiyucheng
# @File    : serializers.py
from rest_framework import serializers
from .models import Conversation, Message, DirectMessage

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ('id', 'role', 'content', 'created_at')
        read_only_fields = ('role', 'created_at')


class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = ('id', 'course', 'title', 'created_at', 'updated_at', 'messages')
        read_only_fields = ('created_at', 'updated_at', 'messages')



class DirectMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    receiver_name = serializers.CharField(source='receiver.username', read_only=True)

    class Meta:
        model = DirectMessage
        fields = (
            'id', 'sender', 'sender_name', 'receiver', 'receiver_name',
            'course', 'content', 'created_at', 'is_read'
        )
        read_only_fields = ('sender', 'created_at', 'is_read')