from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from .models import User
from .permissions import admin_required, check_owner, staff_required


@staff_required
def staff_view(request):
    return HttpResponse("ok")


@admin_required
def admin_view(request):
    return HttpResponse("ok")


class RbacTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def make(name, role):
            return User.objects.create_user(
                username=name, email=f"{name}@test.local", password="x", role=role)

        cls.admin = make("admin_t", User.Role.ADMIN)
        cls.staff = make("staff_t", User.Role.STAFF)
        cls.customer = make("cus_t", User.Role.CUSTOMER)
        cls.other = make("cus2_t", User.Role.CUSTOMER)

    def call(self, view, user):
        request = RequestFactory().get("/x/")
        request.user = user
        return view(request)

    def test_chua_dang_nhap_302(self):
        self.assertEqual(self.call(staff_view, AnonymousUser()).status_code, 302)

    def test_customer_khong_vao_duoc_staff(self):
        with self.assertRaises(PermissionDenied):
            self.call(staff_view, self.customer)

    def test_staff_khong_vao_duoc_admin(self):
        with self.assertRaises(PermissionDenied):
            self.call(admin_view, self.staff)

    def test_dung_quyen(self):
        self.assertEqual(self.call(staff_view, self.staff).status_code, 200)
        self.assertEqual(self.call(admin_view, self.admin).status_code, 200)

    def test_ownership(self):
        booking = SimpleNamespace(user_id=self.customer.pk)
        check_owner(self.customer, booking)
        check_owner(self.staff, booking)
        with self.assertRaises(PermissionDenied):
            check_owner(self.other, booking)

    def test_don_walk_in_khach_khong_xem_duoc(self):
        with self.assertRaises(PermissionDenied):
            check_owner(self.customer, SimpleNamespace(user_id=None))
