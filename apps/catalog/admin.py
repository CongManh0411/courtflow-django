from django.contrib import admin

from .models import Court, PricingRule, Service


@admin.register(Court)
class CourtAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'surface_type', 'status')
    list_filter = ('status', 'surface_type')
    search_fields = ('code', 'name', 'surface_type')
    ordering = ('code',)


@admin.register(PricingRule)
class PricingRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'day_type', 'start_time', 'end_time', 'price_per_hour', 'is_active')
    list_filter = ('day_type', 'is_active')
    search_fields = ('name',)
    ordering = ('day_type', 'start_time')


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'item_type', 'unit', 'unit_price', 'stock_quantity', 'status')
    list_filter = ('item_type', 'status')
    search_fields = ('name', 'unit')
    ordering = ('item_type', 'name')
