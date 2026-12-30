"""Trang quản trị danh mục sân (W3.1). Chỉ Admin được vào."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CourtForm
from .models import Court


def admin_required(view):
    """Tạm dùng cho tới khi có apps/accounts/permissions.py (W2.7)."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), '/admin/login/')
        if not (request.user.is_superuser or request.user.role == 'ADMIN'):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@admin_required
def court_manage_list(request):
    return render(request, 'catalog/admin/court_list.html', {'courts': Court.objects.all()})


@admin_required
def court_edit(request, pk=None):
    court = get_object_or_404(Court, pk=pk) if pk else None
    form = CourtForm(request.POST or None, request.FILES or None, instance=court)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, f'Đã lưu sân {saved.code}.')
        return redirect('catalog:court_manage_list')
    return render(request, 'catalog/admin/court_form.html', {'form': form, 'court': court})
