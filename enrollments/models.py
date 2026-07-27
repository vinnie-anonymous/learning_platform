from django.conf import settings
from django.db import models
from courses.models import Course, Lesson


class Enrollment(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"role": "student"},
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)

    class Meta:
        unique_together = ("student", "course")

    def __str__(self):
        return f"{self.student} -> {self.course} (paid={self.is_paid})"

    @property
    def progress_percent(self):
        total = self.course.total_lessons
        if total == 0:
            return 0
        completed = LessonCompletion.objects.filter(
            student=self.student, lesson__module__course=self.course
        ).count()
        return round((completed / total) * 100)

    @property
    def is_complete(self):
        return self.course.total_lessons > 0 and self.progress_percent == 100


class LessonCompletion(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="completed_lessons"
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="completions")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "lesson")

    def __str__(self):
        return f"{self.student} completed {self.lesson}"