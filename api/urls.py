from django.urls import path
from .views import CourseLessonListAPIView

app_name = "api"

urlpatterns = [
    path("courses/<slug:slug>/lessons/", CourseLessonListAPIView.as_view(), name="course_lessons"),
]