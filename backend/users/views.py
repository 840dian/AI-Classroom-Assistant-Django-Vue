from django.shortcuts import render
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class StudentNoTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        login_id = attrs.get('username') or attrs.get('student_no')
        password = attrs.get('password')

        if not login_id or not password:
            raise serializers.ValidationError('请提供学号/工号和密码')

        try:
            user = User.objects.get(student_no=login_id)
        except User.DoesNotExist:
            raise serializers.ValidationError('学号/工号或密码错误')
        except User.MultipleObjectsReturned:
            raise serializers.ValidationError('学号/工号重复，请联系管理员')

        if not user.check_password(password):
            raise serializers.ValidationError('学号/工号或密码错误')

        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }


class LoginView(TokenObtainPairView):
    serializer_class = StudentNoTokenObtainPairSerializer