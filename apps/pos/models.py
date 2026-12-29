from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class BookingService(models.Model):
    """Bảng dịch vụ phát sinh & đồ thuê gắn theo ca chơi (booking_services – W1.4)."""

    booking = models.ForeignKey(
        'bookings.Booking',
        on_delete=models.CASCADE,
        related_name='booking_services',
        verbose_name='Đơn đặt sân',
    )
    service = models.ForeignKey(
        'catalog.Service',
        on_delete=models.PROTECT,
        related_name='booking_services',
        verbose_name='Dịch vụ / Dụng cụ',
    )
    quantity = models.PositiveIntegerField(
        'Số lượng',
        validators=[MinValueValidator(1)],
    )
    unit_price_snapshot = models.DecimalField(
        'Đơn giá lưu cứng (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    subtotal = models.DecimalField(
        'Thành tiền (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    is_returned = models.BooleanField(
        'Đã trả đồ thuê',
        default=False,
        help_text='Chỉ áp dụng cho mặt hàng loại RENTAL (False: đang mượn, True: đã trả).',
    )
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='added_booking_services',
        verbose_name='Lễ tân thêm dịch vụ',
    )
    added_at = models.DateTimeField('Thời điểm thêm', auto_now_add=True)

    class Meta:
        db_table = 'booking_services'
        ordering = ['-added_at']
        verbose_name = 'Dịch vụ trong đơn'
        verbose_name_plural = 'Dịch vụ trong đơn'

    def __str__(self) -> str:
        return f"{self.booking.booking_code} – {self.service.name} x{self.quantity}"


class Payment(models.Model):
    """Bảng sổ thanh toán cọc / tất toán / hoàn cọc (payments – W1.4)."""

    class PaymentType(models.TextChoices):
        DEPOSIT = 'DEPOSIT', 'Đặt cọc'
        FINAL_PAYMENT = 'FINAL_PAYMENT', 'Thanh toán tất toán'
        REFUND = 'REFUND', 'Hoàn cọc'

    class PaymentMethod(models.TextChoices):
        CASH = 'CASH', 'Tiền mặt'
        TRANSFER = 'TRANSFER', 'Chuyển khoản (VietQR)'

    booking = models.ForeignKey(
        'bookings.Booking',
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Đơn đặt sân',
    )
    payment_type = models.CharField(
        'Loại giao dịch',
        max_length=20,
        choices=PaymentType.choices,
        db_index=True,
    )
    payment_method = models.CharField(
        'Phương thức thanh toán',
        max_length=20,
        choices=PaymentMethod.choices,
    )
    amount = models.DecimalField(
        'Số tiền (VNĐ)',
        max_digits=12,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
    )
    transaction_ref = models.CharField('Mã tham chiếu chuyển khoản', max_length=100, blank=True)
    proof_image = models.ImageField(
        'Ảnh biên lai giao dịch',
        upload_to='payment_proofs/%Y/%m/',
        null=True,
        blank=True,
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='confirmed_payments',
        verbose_name='Nhân viên xác nhận',
    )
    paid_at = models.DateTimeField('Thời điểm ghi nhận', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'payments'
        ordering = ['-paid_at']
        verbose_name = 'Giao dịch thanh toán'
        verbose_name_plural = 'Giao dịch thanh toán'

    def __str__(self) -> str:
        return (
            f"{self.booking.booking_code} – {self.get_payment_type_display()} "
            f"({self.amount:,.0f}đ)"
        )
