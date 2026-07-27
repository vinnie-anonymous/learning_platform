from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from courses.models import Course
from .models import Enrollment


@login_required
def enroll(request, slug):
    """
    Creates (or fetches) the Enrollment row for this student/course pair.

    - Free courses (price == 0): marked paid immediately, no payment step.
    - Priced courses: left unpaid here and handed off to the M-Pesa STK
      Push flow in payments.views.mpesa_payment. is_paid is only ever set
      True for a priced course inside payments.views.mpesa_callback, once
      Safaricom confirms the transaction -- never on a client-side signal.
    """
    course = get_object_or_404(Course, slug=slug, published=True)

    if not request.user.is_student:
        return redirect("courses:detail", slug=slug)

    enrollment, created = Enrollment.objects.get_or_create(student=request.user, course=course)

    if course.price == 0:
        enrollment.is_paid = True
        enrollment.save()
        return redirect("courses:detail", slug=slug)

    if enrollment.is_paid:
        return redirect("courses:detail", slug=slug)

    # Priced course, not yet paid -- send them to the M-Pesa STK Push flow.
    # is_paid only gets set True inside payments.views.mpesa_callback once
    # Safaricom confirms the transaction.
    return redirect("payments:pay", slug=slug)