from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("<slug:slug>/pay/", views.mpesa_payment, name="pay"),
    path("<slug:slug>/status/", views.payment_status, name="status"),
    path("<slug:slug>/status/check/", views.check_status, name="check_status"),
    path("callback/", views.mpesa_callback, name="callback"),
]