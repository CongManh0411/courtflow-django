"""Unit tests cho inventory_service (W2.3 – T2-11 & quy tắc kho W1.1)."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import User
from apps.bookings.models import Booking
from apps.catalog.models import Service
from apps.pos.models import BookingService
from apps.pos.services.inventory_service import (
    add_service_to_booking,
    deduct_consumable_stock,
    get_available_rental_qty,
    get_low_stock_services,
    remove_booking_service,
    restore_consumable_stock,
    return_rental_items,
)


class InventoryServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(
            username='pos_staff',
            email='pos_staff@courtflow.local',
            password='x',
            role=User.Role.STAFF,
        )

    def setUp(self):
        self.water = Service.objects.create(
            name='Nước suối',
            item_type=Service.ItemType.CONSUMABLE,
            unit='Chai',
            unit_price=Decimal('15000'),
            stock_quantity=10,
            status=Service.Status.ACTIVE,
        )
        self.towel = Service.objects.create(
            name='Khăn lạnh',
            item_type=Service.ItemType.CONSUMABLE,
            unit='Cái',
            unit_price=Decimal('5000'),
            stock_quantity=3,
            status=Service.Status.ACTIVE,
        )
        self.racket = Service.objects.create(
            name='Vợt cầu lông',
            item_type=Service.ItemType.RENTAL,
            unit='Cây',
            unit_price=Decimal('30000'),
            stock_quantity=5,
            status=Service.Status.ACTIVE,
        )
        self.inactive_item = Service.objects.create(
            name='Nước ngừng bán',
            item_type=Service.ItemType.CONSUMABLE,
            unit='Chai',
            unit_price=Decimal('20000'),
            stock_quantity=1,
            status=Service.Status.INACTIVE,
        )
        self.checked_in_booking = Booking.objects.create(
            booking_code='CF-20270102-0001',
            customer_name='Khách Đang Chơi',
            customer_phone='0901111111',
            booking_source=Booking.BookingSource.WALK_IN,
            status=Booking.Status.CHECKED_IN,
            staff=self.staff,
        )
        self.confirmed_booking = Booking.objects.create(
            booking_code='CF-20270102-0002',
            customer_name='Khách Đã Xác Nhận',
            customer_phone='0902222222',
            booking_source=Booking.BookingSource.ONLINE,
            status=Booking.Status.CONFIRMED,
        )

    def test_get_available_rental_qty_follows_w1_1_formula(self):
        # Đang mượn trong đơn CHECKED_IN (bị trừ khỏi khả dụng)
        BookingService.objects.create(
            booking=self.checked_in_booking,
            service=self.racket,
            quantity=2,
            unit_price_snapshot=self.racket.unit_price,
            subtotal=Decimal('60000'),
            is_returned=False,
        )
        # Đã trả trong đơn CHECKED_IN (không bị trừ)
        BookingService.objects.create(
            booking=self.checked_in_booking,
            service=self.racket,
            quantity=1,
            unit_price_snapshot=self.racket.unit_price,
            subtotal=Decimal('30000'),
            is_returned=True,
        )
        # Đơn COMPLETED chưa gắn cờ trả không làm giảm số đang mượn của ca CHECKED_IN
        completed_booking = Booking.objects.create(
            booking_code='CF-20270102-0003',
            customer_name='Khách Đã Xong',
            customer_phone='0903333333',
            status=Booking.Status.COMPLETED,
        )
        BookingService.objects.create(
            booking=completed_booking,
            service=self.racket,
            quantity=2,
            unit_price_snapshot=self.racket.unit_price,
            subtotal=Decimal('60000'),
            is_returned=False,
        )

        self.assertEqual(get_available_rental_qty(self.racket), 3)

        with self.assertRaises(ValidationError):
            get_available_rental_qty(self.water)

    def test_add_consumable_deducts_stock_and_preserves_price_snapshot(self):
        item = add_service_to_booking(
            self.checked_in_booking,
            self.water.pk,
            quantity=3,
            staff=self.staff,
        )
        self.water.refresh_from_db()
        self.checked_in_booking.refresh_from_db()

        self.assertEqual(self.water.stock_quantity, 7)
        self.assertEqual(item.unit_price_snapshot, Decimal('15000'))
        self.assertEqual(item.subtotal, Decimal('45000'))
        self.assertEqual(item.added_by, self.staff)
        self.assertEqual(self.checked_in_booking.service_total, Decimal('45000'))

        # Đổi giá danh mục không làm thay đổi snapshot lịch sử
        self.water.unit_price = Decimal('20000')
        self.water.save(update_fields=['unit_price'])
        item.refresh_from_db()
        self.assertEqual(item.unit_price_snapshot, Decimal('15000'))
        self.assertEqual(item.subtotal, Decimal('45000'))

        # Vượt tồn kho bị chặn và không trừ nhầm
        with self.assertRaises(ValidationError):
            add_service_to_booking(self.checked_in_booking, self.water.pk, quantity=8)
        self.water.refresh_from_db()
        self.assertEqual(self.water.stock_quantity, 7)

    def test_add_rental_and_return_rental_items(self):
        add_service_to_booking(
            self.checked_in_booking,
            self.racket.pk,
            quantity=4,
            staff=self.staff,
        )
        self.racket.refresh_from_db()
        self.checked_in_booking.refresh_from_db()

        # Không trừ gốc stock_quantity, chỉ giảm số khả dụng
        self.assertEqual(self.racket.stock_quantity, 5)
        self.assertEqual(get_available_rental_qty(self.racket), 1)
        self.assertEqual(self.checked_in_booking.service_total, Decimal('120000'))

        # Thuê vượt số khả dụng bị chặn
        with self.assertRaises(ValidationError):
            add_service_to_booking(self.checked_in_booking, self.racket.pk, quantity=2)

        # Trả đồ khi Check-out khôi phục đủ số vợt khả dụng
        returned_rows = return_rental_items(self.checked_in_booking)
        self.assertEqual(returned_rows, 1)
        self.assertEqual(get_available_rental_qty(self.racket), 5)

    def test_remove_booking_service_restores_consumable_only_and_recalculates_total(self):
        water_item = add_service_to_booking(self.checked_in_booking, self.water.pk, quantity=4)
        racket_item = add_service_to_booking(self.checked_in_booking, self.racket.pk, quantity=2)

        remove_booking_service(water_item.pk)
        self.water.refresh_from_db()
        self.checked_in_booking.refresh_from_db()
        self.assertEqual(self.water.stock_quantity, 10)
        self.assertEqual(self.checked_in_booking.service_total, Decimal('60000'))

        remove_booking_service(racket_item.pk)
        self.racket.refresh_from_db()
        self.checked_in_booking.refresh_from_db()
        self.assertEqual(self.racket.stock_quantity, 5)
        self.assertEqual(get_available_rental_qty(self.racket), 5)
        self.assertEqual(self.checked_in_booking.service_total, Decimal('0'))

    def test_add_service_rejects_invalid_booking_status_inactive_service_and_bad_qty(self):
        with self.assertRaises(ValidationError):
            add_service_to_booking(self.confirmed_booking, self.water.pk, quantity=1)
        with self.assertRaises(ValidationError):
            add_service_to_booking(self.checked_in_booking, self.inactive_item.pk, quantity=1)
        for bad_qty in (0, -2, True, '2'):
            with self.assertRaises(ValidationError):
                add_service_to_booking(self.checked_in_booking, self.water.pk, quantity=bad_qty)

    def test_deduct_and_restore_consumable_stock_helpers(self):
        deduct_consumable_stock(self.water.pk, 6)
        self.water.refresh_from_db()
        self.assertEqual(self.water.stock_quantity, 4)

        restore_consumable_stock(self.water.pk, 2)
        self.water.refresh_from_db()
        self.assertEqual(self.water.stock_quantity, 6)

        with self.assertRaises(ValidationError):
            deduct_consumable_stock(self.water.pk, 7)
        with self.assertRaises(ValidationError):
            deduct_consumable_stock(self.racket.pk, 1)

    def test_get_low_stock_services_returns_only_active_consumables_below_threshold(self):
        # Đưa vợt xuống 2 để xác nhận RENTAL không nằm trong danh sách cảnh báo tồn kho bán
        self.racket.stock_quantity = 2
        self.racket.save(update_fields=['stock_quantity'])

        low_stock_names = list(get_low_stock_services().values_list('name', flat=True))
        self.assertEqual(low_stock_names, ['Khăn lạnh'])
