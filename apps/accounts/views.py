"""Views xác thực và quản lý hồ sơ cá nhân (W2.6)."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import User


def register_view(request):
    """Đăng ký tài khoản khách hàng mới (mặc định role=CUSTOMER)."""
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f'Đăng ký tài khoản thành công! Chào mừng {user.full_name}.',
            )
            return redirect('home')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


class CourtFlowLoginView(LoginView):
    """Đăng nhập người dùng và chuyển hướng an toàn theo tham số next."""

    template_name = 'accounts/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to
        user = self.request.user
        if user.is_superuser or user.role == User.Role.ADMIN:
            return reverse('catalog:court_manage_list')
        return reverse('home')

    def form_valid(self, form):
        user = form.get_user()
        messages.success(
            self.request,
            f'Đăng nhập thành công! Xin chào {user.full_name or user.username}.',
        )
        return super().form_valid(form)


@require_POST
def logout_view(request):
    """Đăng xuất người dùng qua POST (chống CSRF)."""
    if request.user.is_authenticated:
        logout(request)
        messages.info(request, 'Bạn đã đăng xuất khỏi hệ thống.')
    return redirect(settings.LOGOUT_REDIRECT_URL)


@login_required
def profile_view(request):
    """Xem và cập nhật hồ sơ cá nhân của người dùng đang đăng nhập."""
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cập nhật hồ sơ cá nhân thành công.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})
