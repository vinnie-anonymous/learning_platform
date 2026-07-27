from django.urls import path
from .views import enroll

app_name = "enrollments"

urlpatterns = [
    path("<slug:slug>/enroll/", enroll, name="enroll"),
]