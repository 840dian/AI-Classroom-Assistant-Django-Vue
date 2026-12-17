from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from rest_framework import serializers

class Course(models.Model):
    name = models.CharField(max_length=100, verbose_name='课程/班级名称')
    code = models.CharField(max_length=20, unique=True, verbose_name='课程代码')
    description = models.TextField(blank=True, verbose_name='简介')
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='taught_courses',
        verbose_name='授课老师'
    )
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='enrolled_courses',
        blank=True,
        verbose_name='选课学生'
    )
    invite_code = models.CharField(max_length=10, unique=True, verbose_name='邀请码')
    is_open = models.BooleanField(default=True, verbose_name='是否开放邀请码/抢课')
    max_students = models.PositiveIntegerField(default=50, verbose_name='容量上限')
    ai_summary = models.TextField(blank=True, verbose_name='教材摘要')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'courses_course'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class CourseSchedule(models.Model):
    DAY_CHOICES = (
        (1, '周一'), (2, '周二'), (3, '周三'),
        (4, '周四'), (5, '周五'), (6, '周六'), (7, '周日'),
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='schedules', verbose_name='课程'
    )
    weekday = models.IntegerField(choices=DAY_CHOICES, verbose_name='星期几')
    start_period = models.IntegerField(verbose_name='开始节次(1-10)')
    duration = models.IntegerField(verbose_name='持续节数(1-3)')

    class Meta:
        db_table = 'courses_schedule'

    def clean(self):
        if not (1 <= self.start_period <= 10):
            raise ValidationError('开始节次必须在1-10之间')
        if not (1 <= self.duration <= 3):
            raise ValidationError('持续节数必须在1-3之间')
        if self.start_period + self.duration - 1 > 10:
            raise ValidationError('结束节次不能超过第10节')

    @property
    def end_period(self):
        return self.start_period + self.duration - 1

class CourseScheduleSerializer(serializers.ModelSerializer):
    end_period = serializers.IntegerField(read_only=True)

    class Meta:
        model = CourseSchedule
        fields = ('id', 'weekday', 'start_period', 'duration', 'end_period')

    def validate(self, attrs):
        start = attrs.get('start_period')
        duration = attrs.get('duration')
        if start is None or duration is None:
            return attrs
        if not (1 <= start <= 10):
            raise serializers.ValidationError('开始节次必须在1-10之间')
        if not (1 <= duration <= 3):
            raise serializers.ValidationError('持续节数必须在1-3之间')
        if start + duration - 1 > 10:
            raise serializers.ValidationError('结束节次不能超过第10节')
        return attrs


class CourseMaterial(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name='materials', verbose_name='课程'
    )
    title = models.CharField(max_length=200, verbose_name='资料标题')
    file = models.FileField(upload_to='materials/', verbose_name='文件')
    extracted_text = models.TextField(blank=True, verbose_name='解析出的纯文本')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'courses_material'