from django.urls import path
from .views import CourseListView, CourseDetailView, LessonDetailView, mark_lesson_complete

app_name = "courses"

urlpatterns = [
    path("", CourseListView.as_view(), name="list"),
    path("<slug:slug>/", CourseDetailView.as_view(), name="detail"),
    path("<slug:slug>/lessons/<int:lesson_id>/", LessonDetailView.as_view(), name="lesson_detail"),
    path("<slug:slug>/lessons/<int:lesson_id>/complete/", mark_lesson_complete, name="mark_complete"),
]