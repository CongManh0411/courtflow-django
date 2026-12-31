"""Trang quản trị sân (W3.1) và bảng giá (W3.2). Chỉ Admin được vào."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CourtForm, PricingRuleForm
from .models import Court, PricingRule


def admin_required(view):
    """Tạm dùng cho tới khi có apps/accounts/permissions.py (W2.7)."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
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
    if request.method == 'POST':
        form = CourtForm(request.POST, request.FILES, instance=court)
        if form.is_valid():
            saved = form.save()
            messages.success(request, f'Đã lưu sân {saved.code}.')
            return redirect('catalog:court_manage_list')
    else:
        form = CourtForm(instance=court)
    return render(request, 'catalog/admin/court_form.html', {'form': form, 'court': court})


@admin_required
def pricing_manage_list(request):
    return render(request, 'catalog/admin/pricing_list.html', {'rules': PricingRule.objects.all()})


@admin_required
def pricing_edit(request, pk=None):
    rule = get_object_or_404(PricingRule, pk=pk) if pk else None
    if request.method == 'POST':
        form = PricingRuleForm(request.POST, instance=rule)
        if form.is_valid():
            saved = form.save()
            messages.success(request, f'Đã lưu khung giá "{saved.name}".')
            return redirect('catalog:pricing_manage_list')
    else:
        form = PricingRuleForm(instance=rule)
    return render(request, 'catalog/admin/pricing_form.html', {'form': form, 'rule': rule})
