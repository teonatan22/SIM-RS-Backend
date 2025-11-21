from rest_framework import permissions


class IsSuperAdmin(permissions.BasePermission):
    """
    Allows access only to Super Admin users.
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == user.Roles.SUPER_ADMIN)


class RolePermission(permissions.BasePermission):
    """
    Generic permission that checks whether a user possesses one of the allowed roles.
    """

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if not self.allowed_roles:
            return True
        return request.user.role in self.allowed_roles


def role_permission_factory(*roles: str):
    """
    Helper to dynamically create permission classes for specific roles.
    """

    class _RolePermission(RolePermission):
        allowed_roles = roles

    return _RolePermission

