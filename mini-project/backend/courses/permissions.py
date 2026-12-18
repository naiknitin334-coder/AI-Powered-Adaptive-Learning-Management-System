from rest_framework import permissions
from courses.models import Course, Enrollment, Lesson, Module


class IsEnrolledInCourse(permissions.BasePermission):
    """
    Allows access to course lessons/progress only if the student is enrolled
    in the published course (or is a staff/admin user).
    """

    message = 'You must enroll in this course to access its lessons and track progress.'

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if isinstance(obj, Lesson):
            course = obj.module.course
        elif isinstance(obj, Module):
            course = obj.course
        elif isinstance(obj, Course):
            course = obj
        else:
            return False

        if user.is_staff or getattr(user, 'role', '') == 'admin':
            return True

        if not course.is_published:
            return False

        return Enrollment.objects.filter(student=user, course=course).exists()
