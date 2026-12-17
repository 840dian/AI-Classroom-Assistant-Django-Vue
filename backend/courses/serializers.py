from rest_framework import serializers
from .models import Course, CourseSchedule, CourseMaterial
import random
import string


def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


class CourseScheduleSerializer(serializers.ModelSerializer):
    end_period = serializers.IntegerField(read_only=True)

    class Meta:
        model = CourseSchedule
        fields = ('id', 'weekday', 'start_period', 'duration', 'end_period')


class CourseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.username', read_only=True)
    student_count = serializers.SerializerMethodField()
    schedules = CourseScheduleSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = (
            'id', 'name', 'code', 'description', 'teacher', 'teacher_name',
            'invite_code', 'is_open', 'max_students', 'student_count',
            'schedules', 'created_at'
        )
        read_only_fields = ('teacher', 'invite_code', 'created_at')

    def get_student_count(self, obj):
        return obj.students.count()


class CourseCreateSerializer(serializers.ModelSerializer):
    schedules = CourseScheduleSerializer(many=True, required=False)

    class Meta:
        model = Course
        fields = (
            'id', 'name', 'code', 'description', 'invite_code',
            'is_open', 'max_students', 'schedules'
        )
        read_only_fields = ('invite_code',)

    def create(self, validated_data):
        schedules_data = validated_data.pop('schedules', [])
        user = self.context['request'].user
        validated_data['teacher'] = user
        validated_data['invite_code'] = generate_code()
        course = Course.objects.create(**validated_data)
        for s in schedules_data:
            CourseSchedule.objects.create(course=course, **s)
        return course


class JoinCourseSerializer(serializers.Serializer):
    invite_code = serializers.CharField(max_length=10)