from rest_framework.permissions import BasePermission

class IsSuperUserOrAdmin(BasePermission):
    """
    Allow access to superusers or users with 'admin' role.
    """
    def has_permission(self, request, view):
        # Allow superusers full access
        if request.user and request.user.is_authenticated and request.user.is_superuser:
            return True
        # Otherwise check for admin role
        return request.user and request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role == 'admin'


class IsAdmin(BasePermission):
    """
    Allow access only to users with 'admin' role or superusers.
    """
    def has_permission(self, request, view):
        # Allow superusers full access
        if request.user and request.user.is_authenticated and request.user.is_superuser:
            return True
        # Otherwise check for admin role
        return request.user and request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role == 'admin'


class IsReviewer(BasePermission):
    """
    Allow access only to users with 'reviewer' role or superusers.
    """
    def has_permission(self, request, view):
        # Allow superusers full access
        if request.user and request.user.is_authenticated and request.user.is_superuser:
            return True
        # Otherwise check for reviewer role
        return request.user and request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role == 'reviewer'


class IsClient(BasePermission):
    """
    Allow access only to users with 'client' role or superusers.
    """
    def has_permission(self, request, view):
        # Allow superusers full access
        if request.user and request.user.is_authenticated and request.user.is_superuser:
            return True
        # Otherwise check for client role
        return request.user and request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role == 'client'
