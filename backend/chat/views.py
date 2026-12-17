from django.shortcuts import render

# Create your views here.
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
import requests
from .models import Conversation, Message,DirectMessage
from .serializers import ConversationSerializer, MessageSerializer,DirectMessageSerializer
from .utils_time import get_user_schedule_context





class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ConversationDetailView(generics.RetrieveAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(user=self.request.user)




class SendMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            conv = Conversation.objects.get(pk=pk, user=request.user)
        except Conversation.DoesNotExist:
            return Response({'detail': '对话不存在'}, status=status.HTTP_404_NOT_FOUND)

        user_text = request.data.get('content', '').strip()
        if not user_text:
            return Response({'detail': '内容不能为空'}, status=status.HTTP_400_BAD_REQUEST)

        Message.objects.create(conversation=conv, role='user', content=user_text)

        history = list(conv.messages.order_by('-created_at')[:10])[::-1]

        # ===== 构建个人数据上下文 =====
        user = request.user
        if user.role == 'teacher':
            course_qs = user.taught_courses.all()
            role_desc = '教师'
        else:
            course_qs = user.enrolled_courses.all()
            role_desc = '学生'

        course_lines = []
        for c in course_qs:
            student_names = ', '.join(c.students.values_list('username', flat=True))
            course_lines.append(
                f"- {c.name}（代码 {c.code}）：{c.description}；"
                f"选课人数：{c.students.count()}；学生：{student_names or '暂无'}"
            )

        schedule_text = get_user_schedule_context(user)
        now_str = timezone.localtime().strftime('%Y-%m-%d %H:%M:%S')

        system_prompt = (
            f"你是一个智能教务 AI 助手。当前用户：{user.username}（{role_desc}），"
            f"当前时间：{now_str}。\n"
            f"该用户的课程信息：\n" + ('\n'.join(course_lines) or '暂无课程') + "\n"
            f"该用户的课表时间段：\n{schedule_text}\n"
            "请基于以上真实数据回答用户问题，不要编造不存在的课程。"
        )

        messages = [{"role": "system", "content": system_prompt}] + [
            {"role": m.role, "content": m.content}
            for m in history
        ]

        url = f"{settings.DEEPSEEK_BASE_URL}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-chat",
            "messages": messages,
        }

        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            ai_text = resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return Response({'detail': f'AI 调用失败: {str(e)}'}, status=status.HTTP_502_BAD_GATEWAY)

        ai_msg = Message.objects.create(conversation=conv, role='assistant', content=ai_text)
        conv.save(update_fields=['updated_at'])

        return Response({
            'reply': MessageSerializer(ai_msg).data
        }, status=status.HTTP_201_CREATED)





class SendDirectMessageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        receiver_id = request.data.get('receiver_id')
        content = (request.data.get('content') or '').strip()
        course_id = request.data.get('course_id')

        if not receiver_id or not content:
            return Response({'detail': '接收人和内容不能为空'}, status=400)
        if int(receiver_id) == request.user.id:
            return Response({'detail': '不能给自己发消息'}, status=400)

        msg = DirectMessage.objects.create(
            sender=request.user,
            receiver_id=receiver_id,
            course_id=course_id,
            content=content,
        )
        return Response(DirectMessageSerializer(msg).data, status=201)


class DirectMessageHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, user_id):
        qs = DirectMessage.objects.filter(
            Q(sender=request.user, receiver_id=user_id, deleted_by_sender=False)
            | Q(sender_id=user_id, receiver=request.user, deleted_by_receiver=False)
        ).order_by('created_at')

        DirectMessage.objects.filter(
            sender_id=user_id, receiver=request.user, is_read=False
        ).update(is_read=True)

        return Response(DirectMessageSerializer(qs, many=True).data)


class DirectConversationListView(APIView):
    """左侧会话列表：每个联系人一条，带最后一条消息、未读数"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        msgs = DirectMessage.objects.filter(
            Q(sender=user, deleted_by_sender=False)
            | Q(receiver=user, deleted_by_receiver=False)
        )

        contacts = {}
        for m in msgs.order_by('-created_at'):
            other = m.receiver if m.sender_id == user.id else m.sender
            if other.id not in contacts:
                contacts[other.id] = {
                    'user_id': other.id,
                    'username': other.username,
                    'student_no': other.student_no,
                    'role': other.role,
                    'last_message': m.content,
                    'last_time': m.created_at,
                    'unread': 0,
                }
            if m.receiver_id == user.id and not m.is_read:
                contacts[other.id]['unread'] += 1

        data = sorted(contacts.values(), key=lambda x: x['last_time'], reverse=True)
        for item in data:
            item['last_time'] = item['last_time'].strftime('%Y-%m-%d %H:%M:%S')
        return Response(data)


class DeleteDirectConversationView(APIView):
    """删除当前用户与某联系人的整个会话（软删）"""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, user_id):
        user = request.user
        DirectMessage.objects.filter(
            sender=user, receiver_id=user_id
        ).update(deleted_by_sender=True)
        DirectMessage.objects.filter(
            sender_id=user_id, receiver=user
        ).update(deleted_by_receiver=True)
        return Response({'detail': '会话已删除'}, status=200)


class DirectUnreadCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        count = DirectMessage.objects.filter(
            receiver=request.user, is_read=False, deleted_by_receiver=False
        ).count()
        return Response({'unread': count})