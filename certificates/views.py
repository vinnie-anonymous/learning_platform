from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404

from courses.models import Course
from enrollments.models import Enrollment
from .models import Certificate
from .utils import generate_certificate_pdf


@login_required
def download_certificate(request, slug):
    course = get_object_or_404(Course, slug=slug)

    enrollment = get_object_or_404(Enrollment, student=request.user, course=course, is_paid=True)

    if not enrollment.is_complete:
        return HttpResponseForbidden(
            f"You've completed {enrollment.progress_percent}% of this course. "
            "Finish all lessons to unlock your certificate."
        )

    certificate, _ = Certificate.objects.get_or_create(student=request.user, course=course)

    pdf_buffer = generate_certificate_pdf(
        student_name=request.user.get_full_name() or request.user.username,
        course_title=course.title,
        issued_at=certificate.issued_at,
        verification_code=certificate.verification_code,
    )

    response = HttpResponse(pdf_buffer, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="certificate_{course.slug}.pdf"'
    return response