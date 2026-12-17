# @Time    : 2026/12/15 21:48
# @Author  : weiyucheng
# @File    : urls.py
from django.urls import path
from .views import SummaryTaskCreateView, SummaryTaskDetailView

urlpatterns = [
    path('summaries/', SummaryTaskCreateView.as_view(), name='summary-create'),
    path('summaries/<int:pk>/', SummaryTaskDetailView.as_view(), name='summary-detail'),
]