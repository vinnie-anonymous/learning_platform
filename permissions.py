from rest_framework.permissions import BasePermission

class IsEnrolledStudent(BasePermission):
    """
    Custom permission to only allow enrolled students to access lesson content
    """
    def has_permission(self, request, view):
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return False
        
        # Check if user is a student
        if request.user.role != 'student':
            return False
            
        return True

    def has_object_permission(self, request, view, obj):
        # For lesson objects, check if student is enrolled
        from enrollments.models import Enrollment
        
        # Check if this is a lesson view
        if hasattr(obj, 'module') and hasattr(obj.module, 'course'):
            course = obj.module.course
        else:
            return False
            
        # Check if student is enrolled
        return Enrollment.objects.filter(
            student=request.user,
            course=course,
            is_paid=True
        ).exists()

class IsInstructor(BasePermission):
    """
    Allows access only to instructors
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'instructor'

class IsCourseInstructor(BasePermission):
    """
    Allows access only to the course instructor
    """
    def has_object_permission(self, request, view, obj):
        # Check if the user is the instructor of the course
        if hasattr(obj, 'instructor'):
            return obj.instructor == request.user
        elif hasattr(obj, 'course') and hasattr(obj.course, 'instructor'):
            return obj.course.instructor == request.user
        return False