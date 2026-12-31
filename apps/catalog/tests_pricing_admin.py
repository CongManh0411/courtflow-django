from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import PricingRule


class PricingAdminTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username='admin1', email='a@x.vn', password='x', role='ADMIN')
        self.staff = User.objects.create_user(
            username='staff1', email='s@x.vn', password='x', role='STAFF')
        self.customer = User.objects.create_user(
            username='cus1', email='c@x.vn', password='x', role='CUSTOMER')
        self.url = reverse('catalog:pricing_add')
        self.data = {
            'name': 'Sáng', 'day_type': 'WEEKDAY', 'start_time': '05:00',
            'end_time': '17:00', 'price_per_hour': '80000', 'is_active': 'on',
        }

    def post_as_admin(self, **changes):
        self.client.force_login(self.admin)
        return self.client.post(self.url, {**self.data, **changes})

    def test_guest_redirected(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith(settings.LOGIN_URL))

    def test_customer_forbidden(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.assertEqual(PricingRule.objects.count(), 0)

    def test_staff_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.assertEqual(PricingRule.objects.count(), 0)

    def test_admin_adds_and_edits_rule(self):
        self.post_as_admin()
        rule = PricingRule.objects.get()
        self.client.post(reverse('catalog:pricing_edit', args=[rule.pk]),
                         {**self.data, 'price_per_hour': '90000'})
        rule.refresh_from_db()
        self.assertEqual(rule.price_per_hour, Decimal('90000'))

    def test_overlap_rejected(self):
        self.post_as_admin()
        response = self.post_as_admin(name='Trùng', start_time='16:00', end_time='20:00')
        self.assertContains(response, 'chồng lấn')
        self.assertEqual(PricingRule.objects.count(), 1)

    def test_adjacent_and_other_day_type_allowed(self):
        self.post_as_admin()
        self.post_as_admin(name='Tối', start_time='17:00', end_time='23:00')
        self.post_as_admin(name='Cuối tuần', day_type='WEEKEND')
        self.assertEqual(PricingRule.objects.count(), 3)

    def test_invalid_input_rejected(self):
        for changes, message in [
            ({'start_time': '05:15'}, 'bội số của 30 phút'),
            ({'end_time': '05:00'}, 'Giờ kết thúc phải lớn hơn giờ bắt đầu.'),
            ({'price_per_hour': '-1'}, 'Đơn giá không được âm.'),
            ({'start_time': ''}, 'Vui lòng nhập giờ bắt đầu.'),
        ]:
            with self.subTest(changes=changes):
                response = self.post_as_admin(**changes)
                self.assertContains(response, message)
        self.assertEqual(PricingRule.objects.count(), 0)
