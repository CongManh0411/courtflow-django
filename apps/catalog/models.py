from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Court(models.Model):
    """Bảng sân cầu lông (courts – W1.4)."""

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Sẵn sàng'
        MAINTENANCE = 'MAINTENANCE', 'Đang bảo trì'
        INACTIVE = 'INACTIVE', 'Tạm ngưng'

    code = models.CharField('Mã sân', max_length=20, unique=True)
    name = models.CharField('Tên sân', max_length=100)
    surface_type = models.CharField('Loại mặt sân', max_length=100, blank=True)
    image = models.ImageField('Ảnh minh họa', upload_to='courts/', null=True, blank=True)
    description = models.TextField('Mô tả chi tiết', blank=True)
    status = models.CharField(
        'Trạng thái',
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        db_table = 'courts'
        ordering = ['code']
        verbose_name = 'Sân cầu lông'
        verbose_name_plural = 'Sân cầu lông'

    def __str__(self) -> str:
        return f"{self.code} – {self.name}"


class PricingRule(models.Model):
    """Bảng quy tắc giá theo khung giờ và loại ngày (pricing_rules – W1.4)."""

    class DayType(models.TextChoices):
        WEEKDAY = 'WEEKDAY', 'Ngày thường (T2–T6)'
        WEEKEND = 'WEEKEND', 'Cuối tuần (T7–CN)'

    name = models.CharField('Tên khung giá', max_length=100)
    day_type = models.CharField(
        'Loại ngày',
        max_length=20,
        choices=DayType.choices,
        db_index=True,
    )
    start_time = models.TimeField('Giờ bắt đầu')
    end_time = models.TimeField('Giờ kết thúc')
    price_per_hour = models.DecimalField(
        'Đơn giá / giờ (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    is_active = models.BooleanField('Đang áp dụng', default=True, db_index=True)

    class Meta:
        db_table = 'pricing_rules'
        ordering = ['day_type', 'start_time']
        verbose_name = 'Khung giá thuê sân'
        verbose_name_plural = 'Khung giá thuê sân'
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F('start_time')),
                name='pricing_rule_end_after_start',
            ),
            models.CheckConstraint(
                condition=Q(price_per_hour__gte=Decimal('0')),
                name='pricing_rule_price_non_negative',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.start_time is None or self.end_time is None:
            return

        if self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'Giờ kết thúc phải lớn hơn giờ bắt đầu.'})

        if self.start_time.minute not in (0, 30) or self.start_time.second != 0:
            raise ValidationError({'start_time': 'Giờ bắt đầu phải là bội số của 30 phút (ví dụ 05:00, 05:30).'})

        if self.end_time.minute not in (0, 30) or self.end_time.second != 0:
            raise ValidationError({'end_time': 'Giờ kết thúc phải là bội số của 30 phút (ví dụ 17:00, 23:00).'})

        if self.is_active:
            overlapping = PricingRule.objects.filter(
                day_type=self.day_type,
                is_active=True,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            ).exclude(pk=self.pk)
            if overlapping.exists():
                raise ValidationError(
                    'Khung giờ bị chồng lấn với một khung giá đang áp dụng khác trong cùng loại ngày.'
                )

    def __str__(self) -> str:
        return (
            f"{self.name} ({self.get_day_type_display()} "
            f"{self.start_time:%H:%M}–{self.end_time:%H:%M}: {self.price_per_hour:,.0f}đ/h)"
        )


class Service(models.Model):
    """Bảng dịch vụ hàng bán & dụng cụ cho thuê (services – W1.4)."""

    class ItemType(models.TextChoices):
        CONSUMABLE = 'CONSUMABLE', 'Hàng bán (trừ kho)'
        RENTAL = 'RENTAL', 'Đồ cho thuê (hoàn kho)'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Đang kinh doanh'
        INACTIVE = 'INACTIVE', 'Ngừng kinh doanh'

    name = models.CharField('Tên mặt hàng / dịch vụ', max_length=120)
    item_type = models.CharField(
        'Phân loại',
        max_length=20,
        choices=ItemType.choices,
        db_index=True,
    )
    unit = models.CharField('Đơn vị tính', max_length=30)
    unit_price = models.DecimalField(
        'Đơn giá (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    stock_quantity = models.PositiveIntegerField(
        'Số lượng tồn kho / sở hữu',
        default=0,
    )
    status = models.CharField(
        'Trạng thái',
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        db_table = 'services'
        ordering = ['item_type', 'name']
        verbose_name = 'Dịch vụ & Hàng hóa'
        verbose_name_plural = 'Dịch vụ & Hàng hóa'
        constraints = [
            models.CheckConstraint(
                condition=Q(unit_price__gte=Decimal('0')),
                name='service_unit_price_non_negative',
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.unit_price:,.0f}đ/{self.unit})"
