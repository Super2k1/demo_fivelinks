from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.role == 'admin'


class IsReviewer(BasePermission):
    def has_permission(self, request, view):
        return request.user.role == 'reviewer'


class IsClient(BasePermission):
    def has_permission(self, request, view):
        return request.user.role == 'client'
