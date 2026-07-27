from django.urls import path
from .views import (
    dashboard_redirect,
    InstructorHomeView,
    CourseCreateView,
    CourseUpdateView,
    ModuleCreateView,
    LessonCreateView,
    course_enrollments,
    student_home,
)

app_name = "dashboard"

urlpatterns = [
    path("", dashboard_redirect, name="redirect"),
    path("instructor/", InstructorHomeView.as_view(), name="instructor_home"),
    path("instructor/courses/new/", CourseCreateView.as_view(), name="course_create"),
    path("instructor/courses/<slug:slug>/edit/", CourseUpdateView.as_view(), name="course_edit"),
    path("instructor/courses/<slug:slug>/modules/new/", ModuleCreateView.as_view(), name="module_create"),
    path("instructor/courses/<slug:slug>/modules/<int:module_id>/lessons/new/", LessonCreateView.as_view(), name="lesson_create"),
    path("instructor/courses/<slug:slug>/students/", course_enrollments, name="course_enrollments"),
    path("student/", student_home, name="student_home"),
]
