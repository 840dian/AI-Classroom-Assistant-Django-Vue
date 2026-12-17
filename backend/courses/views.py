from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from django.core.files.base import ContentFile
import requests
import traceback
import json
from .models import Course, CourseMaterial
from .serializers import (
    CourseSerializer,
    CourseCreateSerializer,
    JoinCourseSerializer,
)
from .utils import has_schedule_conflict
from .parsers import extract_text
from django.http import StreamingHttpResponse, JsonResponse
from django.core.cache import cache
from .rag_engine import embed_course_material, ask_course, ask_course_stream


class CourseListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'teacher':
            return Course.objects.filter(teacher=user)
        return user.enrolled_courses.all()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CourseCreateSerializer
        return CourseSerializer

    def perform_create(self, serializer):
        if self.request.user.role != 'teacher':
            raise permissions.PermissionDenied('只有老师可以创建课程')
        serializer.save(teacher=self.request.user)


class CourseDetailView(generics.RetrieveAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]


class AllCoursesView(generics.ListAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]


class JoinCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        course_id = request.data.get('course_id')
        code = str(request.data.get('invite_code', '')).strip()

        course = None

        if course_id:
            try:
                course = Course.objects.get(id=course_id)
            except Course.DoesNotExist:
                return Response({'detail': '课程不存在'}, status=404)
            if not course.is_open:
                return Response({'detail': '该课程未开放抢课，请输入邀请码'}, status=400)
        elif code:
            try:
                course = Course.objects.get(invite_code=code)
            except Course.DoesNotExist:
                return Response({'detail': '邀请码无效'}, status=404)
        else:
            return Response({'detail': '请提供邀请码或课程ID'}, status=400)

        if course.teacher_id == request.user.id:
            return Response({'detail': '不能加入自己开设的课程'}, status=400)

        if course.students.count() >= course.max_students:
            return Response({'detail': '课程人数已满'}, status=400)

        if course.students.filter(id=request.user.id).exists():
            return Response({'detail': '已加入该课程'}, status=400)

        if has_schedule_conflict(request.user, course):
            return Response({'detail': '与已选课程时间冲突，无法加入'}, status=400)

        course.students.add(request.user)
        return Response({'detail': '加入成功', 'course_id': course.id})

class ToggleOpenView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        try:
            course = Course.objects.get(pk=pk, teacher=request.user)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在或无权限'}, status=404)

        is_open = request.data.get('is_open')
        if is_open is None:
            return Response({'detail': '缺少 is_open'}, status=400)

        course.is_open = bool(is_open)
        course.save(update_fields=['is_open'])
        return Response({'detail': '已更新', 'is_open': course.is_open})


class MaterialUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            course = Course.objects.get(pk=pk, teacher=request.user)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在或无权限'}, status=404)

        file = request.FILES.get('file')
        title = request.data.get('title') or (file.name if file else '未命名')
        if not file:
            return Response({'detail': '请上传文件'}, status=400)

        material = CourseMaterial(course=course, title=title)
        material.file.save(file.name, file, save=True)

        text = extract_text(material.file.path)
        material.extracted_text = text
        material.save(update_fields=['extracted_text'])

        # 解析结果为空时，明确报错——避免向量化空串
        if not text or not text.strip():
            return Response(
                {'detail': '教材解析失败：文件可能为空、格式不支持或无法读取，请检查后重试'},
                status=400,
            )

        # 【RAG 向量化入库】LangChain 版
        chunk_count = 0
        try:
            res = embed_course_material(
                course_id=course.id,
                course_name=course.name,
                materials=[(material.title or file.name, text)],
            )
            chunk_count = res.get("chunks", 0)
            # 清掉该课程问答的缓存
            cache.delete_pattern(f"course_qa:{course.id}:*")
        except Exception as e:
            print(f"[RAG] 向量化失败（不影响上传本身）: {e}")
            traceback.print_exc()

        return Response({
            'detail': '上传并解析成功',
            'material_id': material.id,
            'chunk_count': chunk_count,
        })


class AskCourseView(APIView):
    """同步 RAG 问答（保留兼容，前端默认走这个）"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        course_id = request.data.get('course_id')
        question = request.data.get('question', '').strip()
        if not question:
            return Response({'detail': '问题不能为空'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在'}, status=status.HTTP_404_NOT_FOUND)

        # ---------- 改进版语义缓存 ----------
        import hashlib
        q_hash = hashlib.md5(question.encode('utf-8')).hexdigest()
        cache_key = f"course_qa:{course.id}:{q_hash}"
        cached = cache.get(cache_key)
        if cached:
            cached['from_cache'] = True
            return Response(cached)

        # ---------- LangChain RAG ----------
        try:
            answer, has_refs = ask_course(
                course_id=course.id,
                course_name=course.name,
                question=question,
                top_k=4,
            )
        except Exception as e:
            traceback.print_exc()
            return Response(
                {'detail': f'AI 调用失败: {str(e)}'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        resp_data = {
            'answer': answer,
            'retrieved': has_refs,
            'from_cache': False,
        }
        # 只缓存有实际检索到资料的回答
        if has_refs:
            cache.set(cache_key, resp_data, timeout=1800)  # 30 分钟
        return Response(resp_data)


class AskCourseStreamView(APIView):
    """SSE 流式 RAG 问答（前端可切换到此）"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        course_id = request.data.get('course_id')
        question = request.data.get('question', '').strip()
        if not question:
            return JsonResponse({'detail': '问题不能为空'}, status=400)

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return JsonResponse({'detail': '课程不存在'}, status=404)

        import hashlib
        q_hash = hashlib.md5(question.encode('utf-8')).hexdigest()
        cache_key = f"course_qa:{course.id}:{q_hash}"
        cached = cache.get(cache_key)

        def event_stream():
            # 命中语义缓存 → 直接一次性吐出（前端可正常渲染）
            if cached:
                yield f"data: {json.dumps({'type': 'text', 'content': cached['answer']}, ensure_ascii=False)}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'from_cache': True}, ensure_ascii=False)}\n\n"
                return

            try:
                full = []
                for chunk in ask_course_stream(
                    course_id=course.id,
                    course_name=course.name,
                    question=question,
                    top_k=4,
                ):
                    full.append(chunk)
                    yield f"data: {json.dumps({'type': 'text', 'content': chunk}, ensure_ascii=False)}\n\n"

                # 流式结束后写入缓存（只缓存有资料的回答 —— 兜底通用知识不值得缓存）
                full_answer = "".join(full)
                # 兜底回答以 FALLBACK_SYSTEM_PROMPT 开头引导语的关键词"尚未上传教材资料"为标识
                has_refs = "尚未上传教材资料" not in full_answer
                if has_refs and full_answer:
                    cache.set(cache_key, {'answer': full_answer}, timeout=1800)

                yield f"data: {json.dumps({'type': 'done', 'from_cache': False}, ensure_ascii=False)}\n\n"
            except Exception as e:
                traceback.print_exc()
                err = json.dumps({'type': 'error', 'detail': str(e)}, ensure_ascii=False)
                yield f"data: {err}\n\n"

        return StreamingHttpResponse(
            event_stream(),
            content_type="text/event-stream; charset=utf-8",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",  # 让 Nginx 也不要缓冲
            },
        )

class CourseDeleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        try:
            course = Course.objects.get(pk=pk, teacher=request.user)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在或无权限'}, status=404)

        course.delete()
        return Response({'detail': '课程已删除'}, status=200)


class LeaveCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        try:
            course = Course.objects.get(pk=pk)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在'}, status=404)

        if not course.students.filter(id=request.user.id).exists():
            return Response({'detail': '你未选修该课程'}, status=400)

        course.students.remove(request.user)
        return Response({'detail': '已退出课程'}, status=200)

class CourseStudentsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            course = Course.objects.get(pk=pk, teacher=request.user)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在或无权限'}, status=404)

        data = [
            {
                'id': s.id,
                'username': s.username,
                'student_no': s.student_no,
                'email': s.email,
            }
            for s in course.students.all()
        ]
        return Response(data)


class RemoveStudentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk, user_id):
        try:
            course = Course.objects.get(pk=pk, teacher=request.user)
        except Course.DoesNotExist:
            return Response({'detail': '课程不存在或无权限'}, status=404)

        student = course.students.filter(id=user_id).first()
        if not student:
            return Response({'detail': '该学生不在课程中'}, status=404)

        course.students.remove(student)
        return Response({'detail': '已移除学生'}, status=200)