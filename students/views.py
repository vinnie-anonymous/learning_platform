from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from enrollments.models import Enrollment, LessonCompletion
from courses.models import Lesson, Course
from certificates.models import Certificate
from certificates.utils import generate_certificate

@login_required
def student_dashboard(request):
    if request.user.role != 'student':
        messages.error(request, "You don't have permission to access this page.")
        return redirect('home')
    
    enrollments = Enrollment.objects.filter(student=request.user, is_paid=True).select_related('course')
    
    context = {
        'enrollments': enrollments,
    }
    return render(request, 'students/dashboard.html', context)

@login_required
def student_course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id, published=True)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course, is_paid=True)
    
    # Get modules and lessons with completion status
    modules = course.modules.all()
    for module in modules:
        lessons = module.lessons.all()
        for lesson in lessons:
            lesson.is_completed = LessonCompletion.objects.filter(
                student=request.user, 
                lesson=lesson, 
                completed=True
            ).exists()
        module.lessons_data = lessons
    
    progress = enrollment.progress_percentage()
    is_completed = progress == 100
    
    # Check for certificate
    certificate = None
    if is_completed:
        try:
            certificate = Certificate.objects.get(enrollment=enrollment)
        except Certificate.DoesNotExist:
            # Generate certificate if not exists
            certificate = generate_certificate(request.user, course, enrollment)
    
    context = {
        'course': course,
        'modules': modules,
        'progress': progress,
        'is_completed': is_completed,
        'certificate': certificate,
    }
    return render(request, 'students/course_detail.html', context)

@login_required
def student_lesson_complete(request, course_id, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course_id, is_paid=True)
    
    completion, created = LessonCompletion.objects.get_or_create(
        student=request.user,
        lesson=lesson,
        enrollment=enrollment
    )
    completion.completed = True
    completion.save()
    
    # Check if course is completed (all lessons done)
    if enrollment.progress_percentage() == 100:
        messages.success(request, "🎉 Congratulations! You've completed all lessons! Your certificate is being generated.")
        
        # Generate certificate
        from certificates.utils import generate_certificate
        generate_certificate(request.user, lesson.module.course, enrollment)
    
    return redirect('student_course_detail', course_id=course_id)

@login_required
def student_certificate_download(request, certificate_id):
    certificate = get_object_or_404(Certificate, enrollment__student=request.user, id=certificate_id)
    
    if certificate.pdf_file:
        response = redirect(certificate.pdf_file.url)
        return response
    else:
        messages.error(request, "Certificate PDF not found.")
        return redirect('student_dashboard')