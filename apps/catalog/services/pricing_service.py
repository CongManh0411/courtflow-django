from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError

from apps.catalog.models import PricingRule


_ZERO = Decimal('0')
_CURRENCY_QUANTUM = Decimal('1')


def _round_currency(amount: Decimal) -> Decimal:
    return amount.quantize(_CURRENCY_QUANTUM, rounding=ROUND_HALF_UP)


def calculate_court_price(play_date, start_time, end_time, is_online=False):
    """Tính tiền sân và tiền cọc; mỗi slot trả về giá snapshot và thành tiền."""
    if not isinstance(play_date, date):
        raise ValidationError('Ngày chơi không hợp lệ.')
    if not isinstance(start_time, time) or not isinstance(end_time, time):
        raise ValidationError('Giờ bắt đầu và giờ kết thúc không hợp lệ.')
    if end_time <= start_time:
        raise ValidationError('Giờ kết thúc phải lớn hơn giờ bắt đầu.')

    slot_minutes = settings.COURTFLOW_SLOT_MINUTES
    if (
        start_time.second or start_time.microsecond
        or end_time.second or end_time.microsecond
        or start_time.minute % slot_minutes
        or end_time.minute % slot_minutes
    ):
        raise ValidationError('Giờ đặt phải nằm đúng mốc 30 phút.')

    slot_count = int(
        (datetime.combine(play_date, end_time) - datetime.combine(play_date, start_time))
        / timedelta(minutes=slot_minutes)
    )
    if is_online and slot_count < settings.COURTFLOW_MIN_ONLINE_SLOTS:
        raise ValidationError(
            f'Đặt sân trực tuyến cần tối thiểu '
            f'{settings.COURTFLOW_MIN_ONLINE_SLOTS * slot_minutes} phút.'
        )

    opening_time = time(settings.COURTFLOW_OPEN_HOUR)
    closing_time = time(settings.COURTFLOW_CLOSE_HOUR)
    if start_time < opening_time or end_time > closing_time:
        raise ValidationError(
            f'Giờ chơi phải nằm trong giờ mở cửa '
            f'{opening_time:%H:%M}–{closing_time:%H:%M}.'
        )

    day_type = (
        PricingRule.DayType.WEEKEND
        if play_date.weekday() >= 5
        else PricingRule.DayType.WEEKDAY
    )
    slots = []
    current_time = start_time
    court_total = _ZERO

    for _ in range(slot_count):
        slot_end = (
            datetime.combine(play_date, current_time) + timedelta(minutes=slot_minutes)
        ).time()
        matching_rules = PricingRule.objects.filter(
            day_type=day_type,
            is_active=True,
            start_time__lte=current_time,
            end_time__gte=slot_end,
        )
        rule = matching_rules.first()
        if rule is None:
            raise ValidationError(
                f'Chưa có khung giá đang áp dụng cho ngày '
                f'{play_date:%d/%m/%Y}, {current_time:%H:%M}–{slot_end:%H:%M}.'
            )

        subtotal = _round_currency(
            rule.price_per_hour * Decimal(slot_minutes) / Decimal(60)
        )
        slots.append({
            'start_time': current_time,
            'end_time': slot_end,
            'unit_price_snapshot': rule.price_per_hour,
            'subtotal': subtotal,
        })
        court_total += subtotal
        current_time = slot_end

    deposit = (
        _round_currency(court_total * Decimal(str(settings.COURTFLOW_DEPOSIT_RATE)))
        if is_online
        else _ZERO
    )
    return {
        'slots': slots,
        'court_total': court_total,
        'deposit': deposit,
    }


def calculate_bill(court_total, service_total, surcharge, discount, deposit_paid):
    """Tính tổng hóa đơn và số tiền còn phải thanh toán."""
    grand_total = (
        Decimal(str(court_total))
        + Decimal(str(service_total))
        + Decimal(str(surcharge))
        - Decimal(str(discount))
    )
    remaining_due = max(grand_total - Decimal(str(deposit_paid)), _ZERO)
    return {
        'grand_total': grand_total,
        'remaining_due': remaining_due,
    }
