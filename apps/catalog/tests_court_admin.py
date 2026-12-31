from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Court


class CourtAdminTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username='admin1', email='a@x.vn', password='x', role='ADMIN')
        self.staff = User.objects.create_user(
            username='staff1', email='s@x.vn', password='x', role='STAFF')
        self.customer = User.objects.create_user(
            username='cus1', email='c@x.vn', password='x', role='CUSTOMER')
        self.url = reverse('catalog:court_add')
        self.data = {'code': 'san01', 'name': 'Sân 01', 'status': 'ACTIVE'}

    def test_guest_redirected(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith(settings.LOGIN_URL))

    def test_customer_forbidden(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.assertEqual(Court.objects.count(), 0)

    def test_staff_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.assertEqual(Court.objects.count(), 0)

    def test_admin_adds_and_edits_court(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, self.data)
        court = Court.objects.get(code='SAN01')
        self.client.post(reverse('catalog:court_edit', args=[court.pk]),
                         {**self.data, 'status': 'MAINTENANCE'})
        court.refresh_from_db()
        self.assertEqual(court.status, 'MAINTENANCE')

    def test_duplicate_code_rejected(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, self.data)
        response = self.client.post(self.url, self.data)
        self.assertContains(response, 'Mã sân này đã tồn tại.')
        self.assertEqual(Court.objects.count(), 1)
