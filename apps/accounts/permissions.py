"""RBAC guards dùng chung (W2.7): chưa đăng nhập -> 302, sai quyền -> 403."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied

from .models import User


def has_role(user, *roles):
    if not user.is_authenticated:
        return False
    # Superuser (createsuperuser) được coi như ADMIN
    if user.is_superuser and User.Role.ADMIN in roles:
        return True
    return user.role in roles


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if not has_role(request.user, *roles):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


admin_required = role_required(User.Role.ADMIN)
staff_required = role_required(User.Role.STAFF, User.Role.ADMIN)
customer_required = role_required(User.Role.CUSTOMER)


def check_owner(user, obj, owner_field="user"):
    """STAFF/ADMIN xem được mọi đơn; CUSTOMER chỉ xem đơn của mình."""
    if has_role(user, User.Role.STAFF, User.Role.ADMIN):
        return
    owner_id = getattr(obj, f"{owner_field}_id", None)
    if not user.is_authenticated or owner_id != user.pk:
        raise PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    allowed_roles = ()

    def test_func(self):
        return has_role(self.request.user, *self.allowed_roles)


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.ADMIN,)


class StaffRequiredMixin(RoleRequiredMixin):
    allowed_roles = (User.Role.STAFF, User.Role.ADMIN)
