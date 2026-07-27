from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from courses.models import Category, Course, Module, Lesson
from courses.forms import ModuleForm, LessonForm
from courses.mixins import InstructorOwnsCourseMixin
from enrollments.models import Enrollment


@login_required
def dashboard_redirect(request):
    """Single entry point after login: sends the user to the right dashboard by role."""
    if request.user.is_instructor:
        return redirect("dashboard:instructor_home")
    return redirect("dashboard:student_home")


# ---------- Instructor dashboard ----------

class InstructorRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not request.user.is_instructor:
            return redirect("dashboard:student_home")
        return super().dispatch(request, *args, **kwargs)


class InstructorHomeView(InstructorRequiredMixin, ListView):
    """
    Lists the instructor's own courses with enrollment stats. Stats use the
    Course.total_students / Course.revenue properties defined on the model,
    which filter Enrollment by is_paid=True.
    """

    template_name = "dashboard/instructor_home.html"
    context_object_name = "courses"

    def get_queryset(self):
        return Course.objects.filter(instructor=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        courses = ctx["courses"]
        ctx["total_revenue"] = sum(c.revenue for c in courses)
        ctx["total_students"] = sum(c.total_students for c in courses)
        return ctx


class CourseCreateView(InstructorRequiredMixin, CreateView):
    model = Course
    fields = ["title", "slug", "description", "thumbnail", "price", "category", "published"]
    template_name = "dashboard/course_form.html"
    success_url = reverse_lazy("dashboard:instructor_home")

    def form_valid(self, form):
        form.instance.instructor = self.request.user
        return super().form_valid(form)


class CourseUpdateView(InstructorRequiredMixin, InstructorOwnsCourseMixin, UpdateView):
    """
    Combines two gates: InstructorRequiredMixin (must be an instructor at
    all) and InstructorOwnsCourseMixin (must own *this* course, checked via
    the `slug` URL kwarg) -- so Instructor B can't edit Instructor A's course
    just by guessing the URL.
    """

    model = Course
    fields = ["title", "description", "thumbnail", "price", "category", "published"]
    template_name = "dashboard/course_form.html"
    slug_url_kwarg = "slug"
    success_url = reverse_lazy("dashboard:instructor_home")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["modules"] = self.object.modules.prefetch_related("lessons")
        return context


class ModuleCreateView(InstructorRequiredMixin, InstructorOwnsCourseMixin, CreateView):
    model = Module
    form_class = ModuleForm
    template_name = "dashboard/module_form.html"

    def form_valid(self, form):
        form.instance.course = self.get_course()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("dashboard:course_edit", kwargs={"slug": self.kwargs["slug"]})


class LessonCreateView(InstructorRequiredMixin, InstructorOwnsCourseMixin, CreateView):
    model = Lesson
    form_class = LessonForm
    template_name = "dashboard/lesson_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.module = get_object_or_404(Module, pk=kwargs["module_id"], course=self.get_course())
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.module = self.module
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("dashboard:course_edit", kwargs={"slug": self.kwargs["slug"]})


@login_required
def course_enrollments(request, slug):
    """Roster + per-student progress for one course -- instructor-only."""
    course = get_object_or_404(Course, slug=slug, instructor=request.user)
    enrollments = Enrollment.objects.filter(course=course).select_related("student")
    return render(request, "dashboard/course_enrollments.html", {"course": course, "enrollments": enrollments})


# ---------- Student dashboard ----------

@login_required
def student_home(request):
    enrollments = Enrollment.objects.filter(student=request.user, is_paid=True).select_related("course")
    return render(request, "dashboard/student_home.html", {"enrollments": enrollments})
