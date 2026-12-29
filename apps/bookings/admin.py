from django.contrib import admin

from .models import Booking, BookingDetail


class BookingDetailInline(admin.TabularInline):
    model = BookingDetail
    extra = 0
    fields = ('court', 'play_date', 'start_time', 'end_time', 'unit_price_snapshot', 'subtotal', 'status')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'booking_code',
        'customer_name',
        'customer_phone',
        'booking_source',
        'court_total',
        'service_total',
        'deposit_amount',
        'status',
        'created_at',
    )
    list_filter = ('status', 'booking_source', 'created_at')
    search_fields = ('booking_code', 'customer_name', 'customer_phone', 'user__username')
    readonly_fields = ('created_at',)
    list_select_related = ('user', 'staff')
    inlines = (BookingDetailInline,)


@admin.register(BookingDetail)
class BookingDetailAdmin(admin.ModelAdmin):
    list_display = (
        'booking',
        'court',
        'play_date',
        'start_time',
        'end_time',
        'unit_price_snapshot',
        'subtotal',
        'status',
    )
    list_filter = ('status', 'play_date', 'court')
    search_fields = ('booking__booking_code', 'court__code', 'court__name')
    list_select_related = ('booking', 'court')
