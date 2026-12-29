from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User Model khai báo ngay từ commit khởi tạo (W1.4 / W2.1)."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Chủ sân / Quản trị viên'
        STAFF = 'STAFF', 'Nhân viên lễ tân'
        CUSTOMER = 'CUSTOMER', 'Khách hàng thành viên'

    email = models.EmailField('Email', unique=True)
    full_name = models.CharField('Họ và tên', max_length=150, default='')
    phone = models.CharField('Số điện thoại', max_length=20, blank=True, db_index=True)
    role = models.CharField(
        'Vai trò',
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
        db_index=True,
    )

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']
        verbose_name = 'Người dùng'
        verbose_name_plural = 'Người dùng'

    def __str__(self) -> str:
        return f"{self.full_name or self.username} ({self.get_role_display()})"
