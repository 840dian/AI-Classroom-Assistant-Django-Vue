from django.urls import path
from .views import (
    CourseListCreateView,
    CourseDetailView,
    JoinCourseView,
    AllCoursesView,
    AskCourseView,
    AskCourseStreamView,
    ToggleOpenView,
    MaterialUploadView,
    CourseDeleteView,
    LeaveCourseView,
    CourseStudentsView,
    RemoveStudentView,
)

urlpatterns = [
    path('', CourseListCreateView.as_view(), name='course-list'),
    path('<int:pk>/', CourseDetailView.as_view(), name='course-detail'),
    path('join/', JoinCourseView.as_view(), name='course-join'),
    path('all/', AllCoursesView.as_view(), name='all-courses'),
    path('ask/', AskCourseView.as_view(), name='ask-course'),
    path('ask/stream/', AskCourseStreamView.as_view(), name='ask-course-stream'),
    path('<int:pk>/toggle-open/', ToggleOpenView.as_view(), name='toggle-open'),
    path('<int:pk>/materials/', MaterialUploadView.as_view(), name='material-upload'),
    path('<int:pk>/delete/', CourseDeleteView.as_view(), name='course-delete'),
    path('<int:pk>/leave/', LeaveCourseView.as_view(), name='course-leave'),
    path('<int:pk>/students/', CourseStudentsView.as_view(), name='course-students'),
    path('<int:pk>/students/<int:user_id>/remove/', RemoveStudentView.as_view(), name='remove-student'),
]