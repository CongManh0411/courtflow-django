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
        for obj in [*Court.objects.all(), *PricingRule.objects.all(), *Service.objects.all()]:
            obj.full_clean()
        self.assertEqual(User.objects.get(username='staff_demo').role, User.Role.STAFF)
