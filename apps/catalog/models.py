from django.db import models


class CourtPractice(models.Model):
    """Model nháp cho Lab 1 - Buổi 3 (VietAnh). Không dùng cho dự án thật."""

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Sẵn sàng'
        MAINTENANCE = 'MAINTENANCE', 'Đang bảo trì'

    code = models.CharField('Mã sân', max_length=20, unique=True)
    name = models.CharField('Tên sân', max_length=100)
    hourly_price = models.DecimalField('Giá mỗi giờ', max_digits=10, decimal_places=0)
    status = models.CharField(
        'Trạng thái',
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    class Meta:
        db_table = 'practice_courts'
        verbose_name = 'Sân thực hành'
        verbose_name_plural = 'Sân thực hành'

    def __str__(self) -> str:
        return f'{self.code} - {self.name}'