from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'full_name', 'email', 'phone', 'role', 'is_active')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'full_name', 'email', 'phone')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Thông tin CourtFlow', {'fields': ('full_name', 'phone', 'role')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Thông tin CourtFlow', {'fields': ('full_name', 'phone', 'role')}),
    )
