from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from courses.mixins import EnrolledRequiredMixin
from enrollments.models import Enrollment
from .models import Quiz, QuizAttempt


@login_required
def quiz_detail(request, slug, quiz_id):
    """
    Shows a quiz's questions/choices and grades the submission on POST.

    Gated the same way lesson content is: only the owning instructor or a
    paid-enrolled student may take the quiz. We re-check this manually here
    (rather than reusing EnrolledRequiredMixin, which is a class-based
    UserPassesTestMixin) since this is a function-based view.
    """
    quiz = get_object_or_404(Quiz, pk=quiz_id, course__slug=slug)
    course = quiz.course

    is_owner = request.user.is_instructor and course.instructor_id == request.user.id
    is_enrolled = Enrollment.objects.filter(student=request.user, course=course, is_paid=True).exists()
    if not (is_owner or is_enrolled):
        return render(request, "quizzes/forbidden.html", status=403)

    questions = quiz.questions.prefetch_related("choices")

    if request.method == "POST":
        total = questions.count()
        correct = 0
        results = {}

        for question in questions:
            submitted_choice_id = request.POST.get(f"question_{question.id}")
            correct_choice = question.choices.filter(is_correct=True).first()
            is_right = (
                submitted_choice_id is not None
                and correct_choice is not None
                and str(correct_choice.id) == submitted_choice_id
            )
            if is_right:
                correct += 1
            results[question.id] = {
                "submitted": int(submitted_choice_id) if submitted_choice_id else None,
                "correct_choice_id": correct_choice.id if correct_choice else None,
                "is_right": is_right,
            }

        score_percent = round((correct / total) * 100) if total else 0

        # Only save an attempt for students -- instructors previewing their
        # own quiz shouldn't pollute the attempts/score history.
        if request.user.is_student:
            QuizAttempt.objects.create(student=request.user, quiz=quiz, score_percent=score_percent)

        return render(
            request,
            "quizzes/quiz_result.html",
            {"quiz": quiz, "course": course, "questions": questions, "results": results,
             "score_percent": score_percent, "correct": correct, "total": total},
        )

    return render(request, "quizzes/quiz_detail.html", {"quiz": quiz, "course": course, "questions": questions})