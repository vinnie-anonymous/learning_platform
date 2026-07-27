from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, DetailView

from enrollments.models import Enrollment, LessonCompletion
from .mixins import EnrolledRequiredMixin
from .models import Course, Lesson, Module


class CourseListView(ListView):
    """Public catalogue -- anyone can browse published courses, no auth needed."""

    model = Course
    template_name = "courses/course_list.html"
    context_object_name = "courses"
    paginate_by = 12

    def get_queryset(self):
        qs = Course.objects.filter(published=True)
        category = self.request.GET.get("category")
        if category:
            qs = qs.filter(category__slug=category)
        return qs


class CourseDetailView(DetailView):
    """
    Public course landing page: title, description, price, curriculum
    OUTLINE (module/lesson titles only -- no content/video_url/file, so
    non-enrolled visitors can see what's covered without unlocking it).
    """

    model = Course
    template_name = "courses/course_detail.html"
    context_object_name = "course"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ctx["is_enrolled"] = (
            user.is_authenticated
            and Enrollment.objects.filter(student=user, course=self.object, is_paid=True).exists()
        )
        ctx["modules"] = self.object.modules.prefetch_related("lessons")
        if user.is_authenticated and ctx["is_enrolled"]:
            ctx["enrollment"] = Enrollment.objects.get(student=user, course=self.object, is_paid=True)
        return ctx


class LessonDetailView(EnrolledRequiredMixin, DetailView):
    """
    The actual lesson player page. EnrolledRequiredMixin.test_func() runs
    first and returns 403 for anyone who isn't the owning instructor or a
    paid-enrolled student -- so `content`, `video_url`, and `file` on this
    template are only ever rendered for authorized users. There's no
    separate "preview" mode here on purpose: gating happens at the view
    level, not by hiding fields in the template with CSS/JS.
    """

    model = Lesson
    template_name = "courses/lesson_detail.html"
    context_object_name = "lesson"
    pk_url_kwarg = "lesson_id"

    def get_object(self, queryset=None):
        return get_object_or_404(Lesson, pk=self.kwargs["lesson_id"], module__course__slug=self.kwargs["slug"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        course = self.get_course()
        ctx["course"] = course
        ctx["is_completed"] = LessonCompletion.objects.filter(
            student=self.request.user, lesson=self.object
        ).exists()
        return ctx


@login_required
@require_POST
def mark_lesson_complete(request, slug, lesson_id):
    """
    Called (e.g. via a small POST/fetch from the lesson page, or a plain
    form) when a student finishes a lesson. Re-checks enrollment server-side
    -- never trust that the client only calls this after being shown the
    lesson; someone could POST the lesson_id directly.
    """
    course = get_object_or_404(Course, slug=slug)
    lesson = get_object_or_404(Lesson, pk=lesson_id, module__course=course)

    is_enrolled = Enrollment.objects.filter(student=request.user, course=course, is_paid=True).exists()
    if not is_enrolled:
        return redirect("courses:detail", slug=slug)

    LessonCompletion.objects.get_or_create(student=request.user, lesson=lesson)
    return redirect("courses:lesson_detail", slug=slug, lesson_id=lesson_id)
