from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', '学生'),
        ('teacher', '老师'),
        ('admin', '管理员'),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student', verbose_name='角色')
    phone = models.CharField(max_length=20, blank=True, verbose_name='手机号')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='头像')
    student_no = models.CharField(max_length=30, unique=True, verbose_name='学号/工号')

    # 重写 username，去掉 unique 约束
    username = models.CharField(max_length=150, unique=False, verbose_name='姓名/昵称')
    USERNAME_FIELD = 'student_no'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users_user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.student_no} - {self.username}'