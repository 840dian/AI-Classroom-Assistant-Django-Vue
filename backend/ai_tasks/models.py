from django.db import models

# Create your models here.
from django.db import models
from django.conf import settings
from courses.models import Course


class SummaryTask(models.Model):
    STATUS_CHOICES = (
        ('pending', '等待中'),
        ('running', '执行中'),
        ('done', '已完成'),
        ('failed', '失败'),
    )

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='ai_tasks', verbose_name='关联课程'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='发起人'
    )
    prompt = models.TextField(verbose_name='输入内容')
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态'
    )
    result = models.TextField(blank=True, verbose_name='AI 结果')
    celery_task_id = models.CharField(max_length=100, blank=True, verbose_name='Celery任务ID')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ai_tasks_summarytask'
        ordering = ['-created_at']