# @Time    : 2026/12/15 21:52
# @Author  : weiyucheng
# @File    : urls.py
from django.urls import path
from .views import (
    ConversationListCreateView,
    ConversationDetailView,
    SendMessageView,
    SendDirectMessageView,
    DirectMessageHistoryView,
    DirectConversationListView,
    DeleteDirectConversationView,
    DirectUnreadCountView,
)

urlpatterns = [
    path('conversations/', ConversationListCreateView.as_view(), name='conversation-list'),
    path('conversations/<int:pk>/', ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<int:pk>/send/', SendMessageView.as_view(), name='conversation-send'),
    path('direct/send/', SendDirectMessageView.as_view(), name='direct-send'),
    path('direct/history/<int:user_id>/', DirectMessageHistoryView.as_view(), name='direct-history'),
    path('direct/send/', SendDirectMessageView.as_view(), name='direct-send'),
    path('direct/history/<int:user_id>/', DirectMessageHistoryView.as_view(), name='direct-history'),
    path('direct/conversations/', DirectConversationListView.as_view(), name='direct-conversations'),
    path('direct/conversations/<int:user_id>/', DeleteDirectConversationView.as_view(), name='direct-delete'),
    path('direct/unread/', DirectUnreadCountView.as_view(), name='direct-unread'),
]