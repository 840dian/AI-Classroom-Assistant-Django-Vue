# @Time    : 2026/12/15 19:58
# @Author  : weiyucheng
# @File    : celery.py
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bakend.settings')

app = Celery('bakend')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()