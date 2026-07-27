from rest_framework import permissions
from rest_framework.generics import ListAPIView
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from courses.models import Course, Module
from enrollments.models import Enrollment
from .serializers import ModuleSerializer


class IsEnrolledOrInstructor(permissions.BasePermission):
    """
    Same rule as the HTML-side EnrolledRequiredMixin, reimplemented for DRF:
    request.user must be authenticated AND either own the course as its
    instructor, or hold a paid Enrollment for it. DRF permission classes run
    in has_permission() before the view body executes.
    """

    message = "You must be enrolled in this course to view its lessons."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        course = view.get_course()

        if getattr(request.user, "is_instructor", False) and course.instructor_id == request.user.id:
            return True

        return Enrollment.objects.filter(student=request.user, course=course, is_paid=True).exists()


class CourseLessonListAPIView(ListAPIView):
    """
    GET /api/courses/<slug>/lessons/

    Returns the full nested module -> lesson structure (including content,
    video_url, file) for ONE course, but only to authenticated users who are
    enrolled (paid) or who own the course as instructor. This is the
    endpoint your Flutter app calls after the user logs in (send the DRF
    token/JWT in the Authorization header) and taps into a course they own.

    Unauthenticated or non-enrolled requests get 401/403, never lesson data.
    """

    serializer_class = ModuleSerializer
    permission_classes = [IsEnrolledOrInstructor]

    def get_course(self):
        # cached per-request so has_permission() and get_queryset() don't
        # each hit the DB separately
        if not hasattr(self, "_course"):
            self._course = get_object_or_404(Course, slug=self.kwargs["slug"])
        return self._course

    def get_queryset(self):
        return Module.objects.filter(course=self.get_course()).prefetch_related("lessons")
