# @Time    : 2026/12/15 21:47
# @Author  : weiyucheng
# @File    : serializers.py
from rest_framework import serializers
from .models import SummaryTask


class SummaryTaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SummaryTask
        fields = ('id', 'course', 'prompt')


class SummaryTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = SummaryTask
        fields = (
            'id', 'course', 'user', 'prompt', 'status',
            'result', 'celery_task_id', 'created_at'
        )
        read_only_fields = ('user', 'status', 'result', 'celery_task_id', 'created_at')