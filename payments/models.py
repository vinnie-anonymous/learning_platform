from django.conf import settings
from django.db import models
from courses.models import Course


class Payment(models.Model):
    """
    One row per M-Pesa STK Push attempt. We create this the moment we ask
    Safaricom to prompt the user's phone, in PENDING state, then flip it to
    COMPLETED/FAILED when the callback arrives. The Enrollment itself is
    only marked is_paid=True once we get a COMPLETED callback -- never on
    the initial request, since the user might cancel/ignore the prompt.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="payments")
    phone_number = models.CharField(max_length=15, help_text="Format: 2547XXXXXXXX")
    amount = models.DecimalField(max_digits=8, decimal_places=2)

    # Identifiers returned by Safaricom when we initiate the STK push
    checkout_request_id = models.CharField(max_length=100, unique=True)
    merchant_request_id = models.CharField(max_length=100)

    # Filled in once the callback arrives
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student} - {self.course} - {self.status} ({self.checkout_request_id})"