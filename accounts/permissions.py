from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    message = "هذا المورد لمدير النظام فقط"

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "super_admin"
        )


class IsDriver(BasePermission):
    message = "هذا المورد للسائقين فقط"

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "driver"
        )