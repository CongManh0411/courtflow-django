import os
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import Court, PricingRule, Service


class SeedDemoTests(TestCase):
    def seed(self):
        call_command('seed_demo', stdout=StringIO())

    def test_chay_hai_lan_khong_nhan_doi(self):
        self.seed()
        self.seed()
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Court.objects.count(), 8)
        self.assertEqual(Court.objects.filter(status=Court.Status.MAINTENANCE).count(), 1)
        self.assertEqual(PricingRule.objects.count(), 5)
        self.assertEqual(Service.objects.count(), 8)

    def test_du_lieu_hop_le(self):
        self.seed()
        demo_password = os.getenv('DEMO_PASSWORD', 'Courtflow@2027')
        for obj in [*User.objects.all(), *Court.objects.all(), *PricingRule.objects.all(), *Service.objects.all()]:
            obj.full_clean()
        for username, expected_role in (
            ('admin_demo', User.Role.ADMIN),
            ('staff_demo', User.Role.STAFF),
            ('customer_demo', User.Role.CUSTOMER),
        ):
            user = User.objects.get(username=username)
            self.assertEqual(user.role, expected_role)
            self.assertTrue(user.check_password(demo_password))
