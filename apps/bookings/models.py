from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Booking(models.Model):
    """Bảng đơn đặt sân (bookings – W1.4 + bổ sung W1.4 Phần C)."""

    class BookingSource(models.TextChoices):
        ONLINE = 'ONLINE', 'Đặt trực tuyến'
        WALK_IN = 'WALK_IN', 'Khách lẻ tại quầy'

    class Status(models.TextChoices):
        PENDING_DEPOSIT = 'PENDING_DEPOSIT', 'Chờ đặt cọc'
        CONFIRMED = 'CONFIRMED', 'Đã xác nhận'
        CHECKED_IN = 'CHECKED_IN', 'Đang chơi'
        COMPLETED = 'COMPLETED', 'Hoàn thành'
        CANCELLED = 'CANCELLED', 'Đã hủy'
        NO_SHOW = 'NO_SHOW', 'Quá giờ / Không đến'

    booking_code = models.CharField('Mã đơn', max_length=30, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings',
        verbose_name='Tài khoản khách hàng',
    )
    customer_name = models.CharField('Tên khách hàng', max_length=150)
    customer_phone = models.CharField('Số điện thoại', max_length=20)
    booking_source = models.CharField(
        'Nguồn đặt',
        max_length=20,
        choices=BookingSource.choices,
        default=BookingSource.ONLINE,
    )
    court_total = models.DecimalField(
        'Tổng tiền sân (VNĐ)',
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    service_total = models.DecimalField(
        'Tổng tiền dịch vụ (VNĐ)',
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    surcharge = models.DecimalField(
        'Phụ thu (VNĐ)',
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    discount = models.DecimalField(
        'Giảm giá (VNĐ)',
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    deposit_amount = models.DecimalField(
        'Tiền cọc yêu cầu (VNĐ)',
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
    )
    status = models.CharField(
        'Trạng thái',
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING_DEPOSIT,
        db_index=True,
    )
    hold_expires_at = models.DateTimeField(
        'Hết hạn giữ chỗ',
        null=True,
        blank=True,
        db_index=True,
    )
    deposit_proof_image = models.ImageField(
        'Ảnh chuyển khoản cọc',
        upload_to='deposit_proofs/%Y/%m/',
        null=True,
        blank=True,
    )
    cancel_reason = models.CharField('Lý do hủy đơn', max_length=255, blank=True)
    checked_in_at = models.DateTimeField('Thời điểm Check-in', null=True, blank=True)
    checked_out_at = models.DateTimeField('Thời điểm Check-out', null=True, blank=True)
    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='handled_bookings',
        verbose_name='Nhân viên lễ tân xử lý',
    )
    created_at = models.DateTimeField('Thời điểm tạo đơn', auto_now_add=True)

    class Meta:
        db_table = 'bookings'
        ordering = ['-created_at']
        verbose_name = 'Đơn đặt sân'
        verbose_name_plural = 'Đơn đặt sân'

    @property
    def grand_total(self) -> Decimal:
        """Tổng giá trị đơn theo công thức W1.1 Mục 5."""
        return self.court_total + self.service_total + self.surcharge - self.discount

    def __str__(self) -> str:
        return f"{self.booking_code} – {self.customer_name} ({self.get_status_display()})"


class BookingDetail(models.Model):
    """Chi tiết từng slot 30 phút của đơn đặt sân (booking_details – W1.4)."""

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Đang hiệu lực'
        CANCELLED = 'CANCELLED', 'Đã hủy'

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='details',
        verbose_name='Đơn đặt sân',
    )
    court = models.ForeignKey(
        'catalog.Court',
        on_delete=models.PROTECT,
        related_name='booking_details',
        verbose_name='Sân cầu lông',
    )
    play_date = models.DateField('Ngày chơi')
    start_time = models.TimeField('Giờ bắt đầu slot')
    end_time = models.TimeField('Giờ kết thúc slot')
    unit_price_snapshot = models.DecimalField(
        'Đơn giá/giờ tại thời điểm đặt (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    subtotal = models.DecimalField(
        'Thành tiền slot 30p (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    status = models.CharField(
        'Trạng thái slot',
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    class Meta:
        db_table = 'booking_details'
        ordering = ['play_date', 'court', 'start_time']
        verbose_name = 'Chi tiết slot đặt sân'
        verbose_name_plural = 'Chi tiết slot đặt sân'
        indexes = [
            models.Index(
                fields=['court', 'play_date', 'start_time'],
                name='idx_bd_court_date_start',
            ),
            models.Index(
                fields=['play_date', 'status'],
                name='idx_bd_date_status',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F('start_time')),
                name='booking_detail_end_after_start',
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.booking.booking_code} | {self.court.code} | "
            f"{self.play_date:%d/%m/%Y} {self.start_time:%H:%M}–{self.end_time:%H:%M}"
        )
