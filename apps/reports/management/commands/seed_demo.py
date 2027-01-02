"""Nạp dữ liệu demo chuẩn (W2.7). Chạy lại nhiều lần không nhân đôi dữ liệu."""
import os
from datetime import time
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User
from apps.catalog.models import Court, PricingRule, Service

# (username, họ tên, vai trò, is_staff, is_superuser)
USERS = [
    ('admin_demo', 'Quản trị Demo', User.Role.ADMIN, True, True),
    ('staff_demo', 'Lễ tân Demo', User.Role.STAFF, False, False),
    ('customer_demo', 'Khách Demo', User.Role.CUSTOMER, False, False),
]

# Bảng giá chuẩn W1.4 Phần B: (loại ngày, giờ bắt đầu, giờ kết thúc, giá/giờ)
WEEKDAY = PricingRule.DayType.WEEKDAY
WEEKEND = PricingRule.DayType.WEEKEND
PRICES = [
    (WEEKDAY, 5, 17, '80000'),
    (WEEKDAY, 17, 22, '120000'),
    (WEEKDAY, 22, 23, '90000'),
    (WEEKEND, 5, 17, '100000'),
    (WEEKEND, 17, 23, '140000'),
]

BAN = Service.ItemType.CONSUMABLE
THUE = Service.ItemType.RENTAL
# (tên, loại, đơn vị, đơn giá, số lượng)
SERVICES = [
    ('Nước suối', BAN, 'Chai', '15000', 100),
    ('Nước bù khoáng', BAN, 'Chai', '20000', 60),
    ('Ống cầu lông', BAN, 'Ống', '250000', 30),
    ('Quả cầu lẻ', BAN, 'Quả', '25000', 50),
    ('Quấn cán vợt', BAN, 'Cái', '10000', 40),
    ('Khăn lạnh', BAN, 'Cái', '5000', 3),  # sắp hết hàng để thử cảnh báo
    ('Vợt cầu lông', THUE, 'Cây', '30000', 15),
    ('Giày cầu lông', THUE, 'Đôi', '40000', 10),
]


class Command(BaseCommand):
    help = 'Nạp dữ liệu demo: 3 tài khoản, 8 sân, 5 khung giá, 8 dịch vụ.'

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv('DEMO_PASSWORD', 'Courtflow@2027')
        created = {'tài khoản': 0, 'sân': 0, 'khung giá': 0, 'dịch vụ': 0}

        for username, full_name, role, is_staff, is_superuser in USERS:
            user, is_new = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@courtflow.local',
                    'full_name': full_name,
                    'role': role,
                    'is_staff': is_staff,
                    'is_superuser': is_superuser,
                },
            )
            if is_new:
                user.set_password(password)
                user.save(update_fields=['password'])
                created['tài khoản'] += 1

        for number in range(1, 9):
            status = Court.Status.MAINTENANCE if number == 8 else Court.Status.ACTIVE
            _, is_new = Court.objects.get_or_create(
                code=f'SAN{number:02d}',
                defaults={
                    'name': f'Sân {number:02d}',
                    'surface_type': 'Thảm PVC',
                    'status': status,
                },
            )
            created['sân'] += is_new

        for day_type, start, end, price in PRICES:
            # Bỏ qua nếu đã có khung đang áp dụng trùng giờ, tránh chồng lấn
            if PricingRule.objects.filter(
                day_type=day_type, is_active=True,
                start_time__lt=time(end), end_time__gt=time(start),
            ).exists():
                continue
            label = 'Ngày thường' if day_type == WEEKDAY else 'Cuối tuần'
            PricingRule.objects.create(
                name=f'{label} {start:02d}:00–{end:02d}:00',
                day_type=day_type,
                start_time=time(start),
                end_time=time(end),
                price_per_hour=Decimal(price),
            )
            created['khung giá'] += 1

        for name, item_type, unit, price, quantity in SERVICES:
            _, is_new = Service.objects.get_or_create(
                name=name,
                defaults={
                    'item_type': item_type,
                    'unit': unit,
                    'unit_price': Decimal(price),
                    'stock_quantity': quantity,
                },
            )
            created['dịch vụ'] += is_new

        summary = ', '.join(f'{count} {label}' for label, count in created.items())
        self.stdout.write(self.style.SUCCESS(f'Đã tạo mới: {summary}.'))
