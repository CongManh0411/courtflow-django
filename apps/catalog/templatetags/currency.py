"""Template filters định dạng tiền tệ VNĐ (dấu chấm ngăn cách hàng nghìn)."""
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def _format_dots(value) -> str:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    return f"{int(amount.quantize(Decimal('1'))):,}".replace(',', '.')


@register.filter
def vnd(value) -> str:
    """80000 -> '80.000 VNĐ'."""
    return f'{_format_dots(value)} VNĐ'


@register.filter
def vnd_short(value) -> str:
    """80000 -> '80.000đ'."""
    return f'{_format_dots(value)}đ'


@register.filter
def slot_price(value) -> Decimal:
    """Tính giá 1 slot 30 phút = price_per_hour / 2."""
    try:
        return (Decimal(str(value)) / Decimal('2')).quantize(Decimal('1'))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('0')
