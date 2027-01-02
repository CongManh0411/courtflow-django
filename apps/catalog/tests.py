from datetime import date, datetime, time
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.bookings.models import Booking, BookingDetail
from apps.catalog.models import Court, PricingRule
from apps.catalog.services.pricing_service import (
    calculate_bill,
    calculate_court_price,
)


class PricingServiceTests(TestCase):
    def setUp(self):
        self.weekday_morning = PricingRule.objects.create(
            name='Ngày thường 05:00–17:00',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(5, 0),
            end_time=time(17, 0),
            price_per_hour=Decimal('80000'),
        )
        self.weekday_peak = PricingRule.objects.create(
            name='Ngày thường 17:00–22:00',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(17, 0),
            end_time=time(22, 0),
            price_per_hour=Decimal('120000'),
        )
        self.weekday_late = PricingRule.objects.create(
            name='Ngày thường 22:00–23:00',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(22, 0),
            end_time=time(23, 0),
            price_per_hour=Decimal('90000'),
        )
        self.weekend_morning = PricingRule.objects.create(
            name='Cuối tuần 05:00–17:00',
            day_type=PricingRule.DayType.WEEKEND,
            start_time=time(5, 0),
            end_time=time(17, 0),
            price_per_hour=Decimal('100000'),
        )
        self.weekend_peak = PricingRule.objects.create(
            name='Cuối tuần 17:00–23:00',
            day_type=PricingRule.DayType.WEEKEND,
            start_time=time(17, 0),
            end_time=time(23, 0),
            price_per_hour=Decimal('140000'),
        )

    def test_scenario_1_weekday_booking_crosses_peak_boundary_and_keeps_snapshot(self):
        result = calculate_court_price(
            date(2026, 12, 30),
            time(16, 0),
            time(18, 0),
            is_online=True,
        )

        self.assertEqual(
            [slot['subtotal'] for slot in result['slots']],
            [
                Decimal('40000'),
                Decimal('40000'),
                Decimal('60000'),
                Decimal('60000'),
            ],
        )
        self.assertEqual(result['court_total'], Decimal('200000'))
        self.assertEqual(result['deposit'], Decimal('60000'))

        court = Court.objects.create(code='SAN01', name='Sân 01')
        booking = Booking.objects.create(
            booking_code='CF-20261230-0001',
            customer_name='Khách kiểm thử',
            customer_phone='0900000001',
            court_total=result['court_total'],
            deposit_amount=result['deposit'],
        )
        old_details = [
            BookingDetail(
                booking=booking,
                court=court,
                play_date=date(2026, 12, 30),
                unit_price_snapshot=slot['unit_price_snapshot'],
                start_time=slot['start_time'],
                end_time=slot['end_time'],
                subtotal=slot['subtotal'],
            )
            for slot in result['slots']
        ]
        BookingDetail.objects.bulk_create(old_details)

        self.weekday_peak.price_per_hour = Decimal('150000')
        self.weekday_peak.save(update_fields=['price_per_hour'])

        persisted_details = list(booking.details.order_by('start_time'))
        self.assertEqual(
            [detail.unit_price_snapshot for detail in persisted_details],
            [
                Decimal('80000'),
                Decimal('80000'),
                Decimal('120000'),
                Decimal('120000'),
            ],
        )
        self.assertEqual(
            [detail.subtotal for detail in persisted_details],
            [
                Decimal('40000'),
                Decimal('40000'),
                Decimal('60000'),
                Decimal('60000'),
            ],
        )
        self.assertEqual(booking.court_total, Decimal('200000'))

    def test_scenario_2_weekday_booking_crosses_late_boundary(self):
        result = calculate_court_price(
            date(2027, 1, 1),
            time(21, 30),
            time(23, 0),
            is_online=True,
        )

        self.assertEqual(
            [slot['subtotal'] for slot in result['slots']],
            [Decimal('60000'), Decimal('45000'), Decimal('45000')],
        )
        self.assertEqual(result['court_total'], Decimal('150000'))
        self.assertEqual(result['deposit'], Decimal('45000'))

    def test_scenario_3_weekend_booking_crosses_peak_boundary(self):
        result = calculate_court_price(
            date(2027, 1, 2),
            time(16, 30),
            time(18, 0),
            is_online=True,
        )

        self.assertEqual(
            [slot['subtotal'] for slot in result['slots']],
            [Decimal('50000'), Decimal('70000'), Decimal('70000')],
        )
        self.assertEqual(result['court_total'], Decimal('190000'))
        self.assertEqual(result['deposit'], Decimal('57000'))

    def test_scenario_4_online_booking_under_one_hour_is_rejected(self):
        with self.assertRaises(ValidationError):
            calculate_court_price(
                date(2027, 1, 4),
                time(8, 0),
                time(8, 30),
                is_online=True,
            )

    def test_scenario_5_checkout_bill_totals(self):
        result = calculate_bill(
            court_total=Decimal('200000'),
            service_total=Decimal('55000'),
            surcharge=Decimal('10000'),
            discount=Decimal('15000'),
            deposit_paid=Decimal('60000'),
        )

        self.assertEqual(result['grand_total'], Decimal('250000'))
        self.assertEqual(result['remaining_due'], Decimal('190000'))

    def test_full_clean_rejects_overlapping_active_pricing_rule(self):
        overlapping_rule = PricingRule(
            name='Khung bị chồng lấn',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(16, 30),
            end_time=time(17, 30),
            price_per_hour=Decimal('100000'),
            is_active=True,
        )

        with self.assertRaises(ValidationError):
            overlapping_rule.full_clean()

    def test_booking_slot_without_active_pricing_rule_is_rejected(self):
        self.weekday_morning.is_active = False
        self.weekday_morning.save(update_fields=['is_active'])

        with self.assertRaises(ValidationError):
            calculate_court_price(
                date(2027, 1, 4),
                time(8, 0),
                time(9, 0),
            )

    def test_datetime_play_date_is_rejected(self):
        with self.assertRaises(ValidationError):
            calculate_court_price(
                datetime(2026, 12, 30, 16, 0),
                time(16, 0),
                time(17, 0),
            )

    def test_calculate_court_price_uses_single_query(self):
        with self.assertNumQueries(1):
            result = calculate_court_price(
                date(2026, 12, 30),
                time(16, 0),
                time(18, 0),
                is_online=True,
            )
        self.assertEqual(result['court_total'], Decimal('200000'))


class PublicCatalogViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for i in range(1, 7):
            Court.objects.create(
                code=f'SAN0{i}',
                name=f'Sân 0{i}',
                surface_type='Thảm PVC',
                status=Court.Status.MAINTENANCE if i == 6 else Court.Status.ACTIVE,
            )
        PricingRule.objects.create(
            name='Ngày thường 05:00–17:00',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(5, 0),
            end_time=time(17, 0),
            price_per_hour=Decimal('80000'),
        )
        PricingRule.objects.create(
            name='Ngày thường 17:00–22:00',
            day_type=PricingRule.DayType.WEEKDAY,
            start_time=time(17, 0),
            end_time=time(22, 0),
            price_per_hour=Decimal('120000'),
        )

    def test_home_shows_featured_courts_and_min_price(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['courts']), 4)
        self.assertContains(response, '5 / 6 sân')
        self.assertContains(response, '80.000đ')

    def test_court_list_filters_by_status_and_query(self):
        maint = self.client.get('/courts/?status=MAINTENANCE')
        self.assertEqual(maint.status_code, 200)
        self.assertEqual(list(maint.context['courts'].values_list('code', flat=True)), ['SAN06'])

        search = self.client.get('/courts/?q=SAN02')
        self.assertEqual(search.status_code, 200)
        self.assertEqual(list(search.context['courts'].values_list('code', flat=True)), ['SAN02'])

    def test_pricing_formats_vnd_with_thousand_separators_and_slot_price(self):
        response = self.client.get('/pricing/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '80.000 VNĐ')
        self.assertContains(response, '40.000đ')
        self.assertContains(response, '120.000 VNĐ')
        self.assertContains(response, 'Cao điểm')

