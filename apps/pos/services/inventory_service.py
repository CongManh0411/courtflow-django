"""Dịch vụ quản lý tồn kho hàng bán (CONSUMABLE) và đồ cho thuê (RENTAL) – W2.3.

Tuân thủ quy tắc kho W1.1 Mục 4:
- CONSUMABLE: khóa dòng Service bằng select_for_update(), trừ thẳng stock_quantity khi thêm
  vào ca chơi và hoàn kho nếu xóa dòng dịch vụ trước khi check-out.
- RENTAL: không trừ stock_quantity gốc; tính số lượng khả dụng:
    Available = stock_quantity - SUM(quantity với is_returned=False trong các đơn CHECKED_IN)
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce

from apps.bookings.models import Booking
from apps.catalog.models import Service
from apps.pos.models import BookingService

_ZERO = Decimal('0')


def _validate_positive_quantity(quantity) -> int:
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        raise ValidationError('Số lượng phải là số nguyên lớn hơn hoặc bằng 1.')
    return quantity


def _recalculate_booking_service_total(booking: Booking) -> Decimal:
    total = (
        booking.booking_services.aggregate(
            total=Coalesce(Sum('subtotal'), _ZERO)
        )['total']
    )
    booking.service_total = total
    booking.save(update_fields=['service_total'])
    return total


def get_available_rental_qty(service: Service) -> int:
    """Tính số lượng dụng cụ cho thuê (RENTAL) đang khả dụng theo công thức W1.1."""
    if service is None or not isinstance(service, Service):
        raise ValidationError('Dịch vụ không hợp lệ.')
    if service.item_type != Service.ItemType.RENTAL:
        raise ValidationError(
            f'"{service.name}" không phải mặt hàng cho thuê (RENTAL).'
        )

    rented_out = (
        BookingService.objects.filter(
            service=service,
            is_returned=False,
            booking__status=Booking.Status.CHECKED_IN,
        ).aggregate(total=Coalesce(Sum('quantity'), 0))['total']
    )
    return max(service.stock_quantity - rented_out, 0)


@transaction.atomic
def deduct_consumable_stock(service_id: int, quantity: int) -> Service:
    """Khóa dòng Service (CONSUMABLE) bằng select_for_update(), kiểm tra và trừ kho."""
    qty = _validate_positive_quantity(quantity)
    try:
        service = Service.objects.select_for_update().get(pk=service_id)
    except Service.DoesNotExist as exc:
        raise ValidationError('Không tìm thấy mặt hàng / dịch vụ yêu cầu.') from exc

    if service.status != Service.Status.ACTIVE:
        raise ValidationError(f'Dịch vụ "{service.name}" hiện đã ngừng kinh doanh.')
    if service.item_type != Service.ItemType.CONSUMABLE:
        raise ValidationError(
            f'"{service.name}" là đồ cho thuê (RENTAL), không trừ tồn kho trực tiếp.'
        )
    if service.stock_quantity < qty:
        raise ValidationError(
            f'Không đủ tồn kho cho "{service.name}" '
            f'(còn {service.stock_quantity} {service.unit}, yêu cầu {qty}).'
        )

    service.stock_quantity -= qty
    service.save(update_fields=['stock_quantity'])
    return service


@transaction.atomic
def restore_consumable_stock(service_id: int, quantity: int) -> Service:
    """Khóa dòng Service (CONSUMABLE) bằng select_for_update() và hoàn lại tồn kho."""
    qty = _validate_positive_quantity(quantity)
    try:
        service = Service.objects.select_for_update().get(pk=service_id)
    except Service.DoesNotExist as exc:
        raise ValidationError('Không tìm thấy mặt hàng / dịch vụ cần hoàn kho.') from exc

    if service.item_type != Service.ItemType.CONSUMABLE:
        raise ValidationError(
            f'"{service.name}" không phải hàng bán tiêu hao (CONSUMABLE).'
        )

    service.stock_quantity += qty
    service.save(update_fields=['stock_quantity'])
    return service


@transaction.atomic
def add_service_to_booking(
    booking: Booking,
    service_id: int,
    quantity: int,
    staff=None,
) -> BookingService:
    """Thêm dịch vụ (CONSUMABLE hoặc RENTAL) vào ca đang chơi với khóa select_for_update()."""
    qty = _validate_positive_quantity(quantity)
    if booking is None or booking.pk is None:
        raise ValidationError('Đơn đặt sân không hợp lệ.')

    # Luôn khóa Booking trước, Service sau để thống nhất thứ tự khóa chống deadlock
    locked_booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if locked_booking.status != Booking.Status.CHECKED_IN:
        raise ValidationError(
            'Chỉ có thể thêm dịch vụ cho đơn đang ở trạng thái Đang chơi (CHECKED_IN).'
        )

    try:
        service = Service.objects.select_for_update().get(pk=service_id)
    except Service.DoesNotExist as exc:
        raise ValidationError('Không tìm thấy dịch vụ yêu cầu.') from exc

    if service.status != Service.Status.ACTIVE:
        raise ValidationError(f'Dịch vụ "{service.name}" hiện đã ngừng kinh doanh.')

    if service.item_type == Service.ItemType.CONSUMABLE:
        if service.stock_quantity < qty:
            raise ValidationError(
                f'Không đủ tồn kho cho "{service.name}" '
                f'(còn {service.stock_quantity} {service.unit}, yêu cầu {qty}).'
            )
        service.stock_quantity -= qty
        service.save(update_fields=['stock_quantity'])
    elif service.item_type == Service.ItemType.RENTAL:
        available = get_available_rental_qty(service)
        if available < qty:
            raise ValidationError(
                f'Không đủ dụng cụ cho thuê "{service.name}" '
                f'(hiện khả dụng {available} {service.unit}, yêu cầu {qty}).'
            )
    else:
        raise ValidationError('Loại dịch vụ không hợp lệ.')

    subtotal = service.unit_price * Decimal(qty)
    booking_service = BookingService.objects.create(
        booking=locked_booking,
        service=service,
        quantity=qty,
        unit_price_snapshot=service.unit_price,
        subtotal=subtotal,
        is_returned=False,
        added_by=staff,
    )
    _recalculate_booking_service_total(locked_booking)
    return booking_service


@transaction.atomic
def remove_booking_service(booking_service_id: int) -> None:
    """Hủy một dòng dịch vụ trước khi check-out; hoàn kho nếu là CONSUMABLE."""
    try:
        raw_item = BookingService.objects.select_related('booking', 'service').get(
            pk=booking_service_id
        )
    except BookingService.DoesNotExist as exc:
        raise ValidationError('Không tìm thấy dòng dịch vụ cần hủy.') from exc

    locked_booking = Booking.objects.select_for_update().get(pk=raw_item.booking_id)
    if locked_booking.status != Booking.Status.CHECKED_IN:
        raise ValidationError(
            'Chỉ có thể hủy dòng dịch vụ khi đơn đang ở trạng thái Đang chơi (CHECKED_IN).'
        )

    service = Service.objects.select_for_update().get(pk=raw_item.service_id)
    locked_item = BookingService.objects.select_for_update().get(pk=booking_service_id)

    if service.item_type == Service.ItemType.CONSUMABLE:
        service.stock_quantity += locked_item.quantity
        service.save(update_fields=['stock_quantity'])

    locked_item.delete()
    _recalculate_booking_service_total(locked_booking)


@transaction.atomic
def return_rental_items(booking: Booking) -> int:
    """Xác nhận khách trả toàn bộ đồ thuê (RENTAL) của đơn khi Check-out."""
    if booking is None or booking.pk is None:
        raise ValidationError('Đơn đặt sân không hợp lệ.')

    locked_booking = Booking.objects.select_for_update().get(pk=booking.pk)
    if locked_booking.status != Booking.Status.CHECKED_IN:
        raise ValidationError(
            'Chỉ xác nhận trả đồ thuê cho đơn đang ở trạng thái Đang chơi (CHECKED_IN).'
        )

    return BookingService.objects.filter(
        booking=locked_booking,
        service__item_type=Service.ItemType.RENTAL,
        is_returned=False,
    ).update(is_returned=True)


def get_low_stock_services(threshold: int | None = None):
    """Lấy danh sách hàng bán (CONSUMABLE) đang kinh doanh có tồn kho <= ngưỡng cảnh báo."""
    limit = (
        settings.COURTFLOW_LOW_STOCK_THRESHOLD
        if threshold is None
        else threshold
    )
    return Service.objects.filter(
        item_type=Service.ItemType.CONSUMABLE,
        status=Service.Status.ACTIVE,
        stock_quantity__lte=limit,
    ).order_by('stock_quantity', 'name')
