from django.urls import path
from .views import download_certificate

app_name = "certificates"

urlpatterns = [
    path("<slug:slug>/download/", download_certificate, name="download"),
]