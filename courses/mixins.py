from django.contrib.auth.mixins import UserPassesTestMixin
from django.shortcuts import get_object_or_404
from enrollments.models import Enrollment
from .models import Course


class EnrolledRequiredMixin(UserPassesTestMixin):
    """
    Gate for anything that shows real lesson content (video_url, content
    text, file download links).

    Rule: a user may view lesson content if EITHER
      (a) they are the instructor who owns the course, OR
      (b) they have an Enrollment row for (student=user, course=course)
          with is_paid=True.

    UserPassesTestMixin.test_func() runs before dispatch(); if it returns
    False, Django returns 403 (or redirects to login if unauthenticated,
    handled by LoginRequiredMixin-like behavior via `raise_exception`).
    We raise 403 explicitly rather than redirecting so an API-style client
    gets a clean status code too.
    """

    raise_exception = True

    def get_course(self):
        # self.kwargs["slug"] must be the course slug in every URL that uses this mixin
        return get_object_or_404(Course, slug=self.kwargs["slug"])

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False

        course = self.get_course()

        if user.is_instructor and course.instructor_id == user.id:
            return True

        return Enrollment.objects.filter(student=user, course=course, is_paid=True).exists()


class InstructorOwnsCourseMixin(UserPassesTestMixin):
    """Gate for instructor-side editing views: only the owning instructor may edit."""

    raise_exception = True

    def get_course(self):
        return get_object_or_404(Course, slug=self.kwargs["slug"])

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated or not user.is_instructor:
            return False
        return self.get_course().instructor_id == user.id