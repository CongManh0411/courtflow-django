"""Biểu mẫu xác thực và cập nhật hồ sơ cá nhân (W2.6)."""
import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import User

PHONE_ALLOWED_RE = re.compile(r'^[0-9+\-\s().]+$')


def _validate_vietnamese_phone(phone: str) -> str:
    phone = (phone or '').strip()
    if not phone:
        return ''
    if not PHONE_ALLOWED_RE.match(phone):
        raise ValidationError('Số điện thoại chỉ được chứa chữ số và ký tự +, -, khoảng trắng.')
    digits = re.sub(r'\D', '', phone)
    if not (9 <= len(digits) <= 15):
        raise ValidationError('Số điện thoại không hợp lệ (cần từ 9 đến 15 chữ số).')
    return phone


class RegisterForm(UserCreationForm):
    """Form đăng ký tài khoản khách hàng; luôn gán cố định vai trò CUSTOMER."""

    full_name = forms.CharField(
        label='Họ và tên',
        max_length=150,
        required=True,
        error_messages={'required': 'Vui lòng nhập họ và tên.'},
        widget=forms.TextInput(attrs={'placeholder': 'Nguyễn Văn A'}),
    )
    email = forms.EmailField(
        label='Email',
        required=True,
        error_messages={
            'required': 'Vui lòng nhập địa chỉ email.',
            'invalid': 'Địa chỉ email không đúng định dạng.',
        },
        widget=forms.EmailInput(attrs={'placeholder': 'email@example.com'}),
    )
    phone = forms.CharField(
        label='Số điện thoại',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '0901234567'}),
    )

    error_messages = {
        'password_mismatch': 'Mật khẩu xác nhận không khớp.',
    }

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'phone')
        labels = {
            'username': 'Tên đăng nhập',
        }
        error_messages = {
            'username': {
                'unique': 'Tên đăng nhập này đã tồn tại.',
                'required': 'Vui lòng nhập tên đăng nhập.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'placeholder': 'ten_dang_nhap',
            'autofocus': True,
        })
        self.fields['username'].help_text = 'Tối đa 150 ký tự gồm chữ, số và @/./+/-/_.'
        self.fields['password1'].label = 'Mật khẩu'
        self.fields['password1'].widget.attrs.update({'placeholder': 'Nhập mật khẩu'})
        self.fields['password2'].label = 'Xác nhận mật khẩu'
        self.fields['password2'].widget.attrs.update({'placeholder': 'Nhập lại mật khẩu'})
        for field in self.fields.values():
            existing = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{existing} form-control'.strip()

    def clean_full_name(self):
        full_name = (self.cleaned_data.get('full_name') or '').strip()
        if not full_name:
            raise ValidationError('Vui lòng nhập họ và tên.')
        return full_name

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Email này đã được sử dụng. Vui lòng chọn email khác.')
        return email

    def clean_phone(self):
        return _validate_vietnamese_phone(self.cleaned_data.get('phone', ''))

    def save(self, commit=True):
        user = super().save(commit=False)
        user.full_name = self.cleaned_data['full_name']
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data['phone']
        # Chặn tuyệt đối việc tự chọn hoặc nâng quyền qua POST data
        user.role = User.Role.CUSTOMER
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """Form đăng nhập chuẩn với thông báo lỗi tiếng Việt."""

    error_messages = {
        'invalid_login': 'Tên đăng nhập hoặc mật khẩu không chính xác.',
        'inactive': 'Tài khoản này đang bị khóa. Vui lòng liên hệ quản trị viên.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Tên đăng nhập'
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Nhập tên đăng nhập',
            'autofocus': True,
        })
        self.fields['password'].label = 'Mật khẩu'
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Nhập mật khẩu',
        })


class ProfileForm(forms.ModelForm):
    """Form cập nhật thông tin cá nhân; không cho phép sửa username hay role."""

    full_name = forms.CharField(
        label='Họ và tên',
        max_length=150,
        required=True,
        error_messages={'required': 'Vui lòng nhập họ và tên.'},
        widget=forms.TextInput(attrs={'placeholder': 'Nguyễn Văn A'}),
    )
    email = forms.EmailField(
        label='Email',
        required=True,
        error_messages={
            'required': 'Vui lòng nhập địa chỉ email.',
            'invalid': 'Địa chỉ email không đúng định dạng.',
        },
        widget=forms.EmailInput(attrs={'placeholder': 'email@example.com'}),
    )
    phone = forms.CharField(
        label='Số điện thoại',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '0901234567'}),
    )

    class Meta:
        model = User
        fields = ('full_name', 'email', 'phone')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{existing} form-control'.strip()

    def clean_full_name(self):
        full_name = (self.cleaned_data.get('full_name') or '').strip()
        if not full_name:
            raise ValidationError('Vui lòng nhập họ và tên.')
        return full_name

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('Email này đã được sử dụng bởi tài khoản khác.')
        return email

    def clean_phone(self):
        return _validate_vietnamese_phone(self.cleaned_data.get('phone', ''))
