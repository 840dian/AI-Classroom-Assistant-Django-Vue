from django.shortcuts import render

# Create your views here.
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import SummaryTask
from .serializers import SummaryTaskCreateSerializer, SummaryTaskSerializer
from .tasks import generate_summary


class SummaryTaskCreateView(generics.CreateAPIView):
    queryset = SummaryTask.objects.all()
    serializer_class = SummaryTaskCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(user=request.user, status='pending')

        async_result = generate_summary.delay(task.id)
        task.celery_task_id = async_result.id
        task.save(update_fields=['celery_task_id'])

        return Response(
            SummaryTaskSerializer(task).data,
            status=status.HTTP_201_CREATED
        )


class SummaryTaskDetailView(generics.RetrieveAPIView):
    queryset = SummaryTask.objects.all()
    serializer_class = SummaryTaskSerializer
    permission_classes = [permissions.IsAuthenticated]