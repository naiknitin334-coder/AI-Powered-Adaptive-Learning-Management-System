from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Object-level permission to only allow owners of an object to access or edit it."""

    def has_object_permission(self, request, view, obj):
        return getattr(obj, 'owner', None) == request.user


class IsAdminRole(permissions.BasePermission):
    """Allow access only to admin/staff users."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_staff or request.user.role == 'admin')
        )
