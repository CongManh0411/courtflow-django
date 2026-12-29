from django.contrib import admin

from .models import BookingService, Payment


@admin.register(BookingService)
class BookingServiceAdmin(admin.ModelAdmin):
    list_display = (
        'booking',
        'service',
        'quantity',
        'unit_price_snapshot',
        'subtotal',
        'is_returned',
        'added_by',
        'added_at',
    )
    list_filter = ('is_returned', 'service__item_type', 'added_at')
    search_fields = ('booking__booking_code', 'service__name')
    readonly_fields = ('added_at',)
    list_select_related = ('booking', 'service', 'added_by')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'booking',
        'payment_type',
        'payment_method',
        'amount',
        'transaction_ref',
        'confirmed_by',
        'paid_at',
    )
    list_filter = ('payment_type', 'payment_method', 'paid_at')
    search_fields = ('booking__booking_code', 'transaction_ref')
    readonly_fields = ('paid_at',)
    list_select_related = ('booking', 'confirmed_by')
