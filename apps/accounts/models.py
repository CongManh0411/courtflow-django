from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User Model khai báo ngay từ commit khởi tạo (W1.6 / Rủi ro #3)."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Chủ sân / Quản trị viên'
        STAFF = 'STAFF', 'Nhân viên lễ tân'
        CUSTOMER = 'CUSTOMER', 'Khách hàng thành viên'

    full_name = models.CharField('Họ và tên', max_length=150, blank=True)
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
        verbose_name = 'Người dùng'
        verbose_name_plural = 'Người dùng'

    def __str__(self) -> str:
        return f"{self.full_name or self.username} ({self.get_role_display()})"
