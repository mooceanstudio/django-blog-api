"""Custom DRF permission classes."""
from rest_framework import permissions


class IsAuthorOrReadOnly(permissions.BasePermission):
    """Object-level permission granting write access only to the author.

    Safe (read-only) methods are allowed for everyone. Unsafe methods are
    permitted only when the requesting user owns the object via its
    ``author`` attribute.
    """

    message = "You must be the author to modify this resource."

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return getattr(obj, "author_id", None) == getattr(
            request.user, "id", None
        )
