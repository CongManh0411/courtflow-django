"""Unit & integration tests cho Auth, Profile và Navbar phân vai trò (W2.6)."""
from django.test import TestCase
from django.urls import reverse

from .models import User


class AuthAndProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='admin_auth',
            email='admin_auth@courtflow.local',
            password='StrongPass@2027',
            full_name='Quản Trị Viên',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        cls.staff = User.objects.create_user(
            username='staff_auth',
            email='staff_auth@courtflow.local',
            password='StrongPass@2027',
            full_name='Nhân Viên Quầy',
            role=User.Role.STAFF,
        )
        cls.customer = User.objects.create_user(
            username='customer_auth',
            email='customer_auth@courtflow.local',
            password='StrongPass@2027',
            full_name='Khách Thành Viên',
            phone='0901234567',
            role=User.Role.CUSTOMER,
        )

    def test_register_page_has_csrf_token(self):
        response = self.client.get(reverse('accounts:register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_register_forces_customer_role_even_if_admin_injected(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new_member',
                'full_name': 'Nguyễn Văn Mới',
                'email': 'NewMember@Example.COM',
                'phone': '0912345678',
                'password1': 'CourtFlow@2027!',
                'password2': 'CourtFlow@2027!',
                # Cố tình gửi thêm quyền nâng cao qua POST
                'role': User.Role.ADMIN,
                'is_staff': '1',
                'is_superuser': '1',
            },
        )
        self.assertRedirects(response, reverse('home'))
        user = User.objects.get(username='new_member')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.email, 'newmember@example.com')
        self.assertEqual(user.full_name, 'Nguyễn Văn Mới')

    def test_register_rejects_duplicate_email_case_insensitive(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'dup_email_user',
                'full_name': 'Người Dùng Trùng Email',
                'email': 'CUSTOMER_AUTH@COURTFLOW.LOCAL',
                'phone': '',
                'password1': 'CourtFlow@2027!',
                'password2': 'CourtFlow@2027!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Email này đã được sử dụng')
        self.assertFalse(User.objects.filter(username='dup_email_user').exists())

    def test_register_rejects_password_mismatch_and_invalid_phone(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'bad_input_user',
                'full_name': '   ',
                'email': 'bad@courtflow.local',
                'phone': 'abc-123',
                'password1': 'CourtFlow@2027!',
                'password2': 'KhacMatKhau@2027!',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vui lòng nhập họ và tên.')
        self.assertContains(response, 'Mật khẩu xác nhận không khớp.')
        self.assertContains(response, 'Số điện thoại chỉ được chứa chữ số')

    def test_login_valid_credentials_and_next_redirect(self):
        profile_url = reverse('accounts:profile')
        response = self.client.post(
            reverse('accounts:login'),
            {
                'username': 'customer_auth',
                'password': 'StrongPass@2027',
                'next': profile_url,
            },
        )
        self.assertRedirects(response, profile_url)

    def test_login_redirects_by_role_when_no_next(self):
        admin_res = self.client.post(
            reverse('accounts:login'),
            {'username': 'admin_auth', 'password': 'StrongPass@2027'},
        )
        self.assertRedirects(admin_res, reverse('catalog:court_manage_list'))
        self.client.logout()

        staff_res = self.client.post(
            reverse('accounts:login'),
            {'username': 'staff_auth', 'password': 'StrongPass@2027'},
        )
        self.assertRedirects(staff_res, reverse('home'))
        self.client.logout()

        customer_res = self.client.post(
            reverse('accounts:login'),
            {'username': 'customer_auth', 'password': 'StrongPass@2027'},
        )
        self.assertRedirects(customer_res, reverse('home'))

    def test_login_invalid_credentials_shows_vietnamese_error(self):
        response = self.client.post(
            reverse('accounts:login'),
            {'username': 'customer_auth', 'password': 'wrong-password'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tên đăng nhập hoặc mật khẩu không chính xác.')

    def test_logout_requires_post_and_clears_session(self):
        self.client.force_login(self.customer)
        get_response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(post_response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_profile_requires_login(self):
        profile_url = reverse('accounts:profile')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], f"{reverse('accounts:login')}?next={profile_url}")

    def test_profile_updates_info_without_changing_role_or_username(self):
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('accounts:profile'),
            {
                'full_name': 'Khách Đã Cập Nhật',
                'email': 'customer_updated@courtflow.local',
                'phone': '0988777666',
                'role': User.Role.ADMIN,
                'username': 'hacked_name',
            },
        )
        self.assertRedirects(response, reverse('accounts:profile'))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.full_name, 'Khách Đã Cập Nhật')
        self.assertEqual(self.customer.email, 'customer_updated@courtflow.local')
        self.assertEqual(self.customer.phone, '0988777666')
        self.assertEqual(self.customer.role, User.Role.CUSTOMER)
        self.assertEqual(self.customer.username, 'customer_auth')

    def test_profile_rejects_duplicate_email_from_other_user(self):
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('accounts:profile'),
            {
                'full_name': 'Khách Thành Viên',
                'email': 'staff_auth@courtflow.local',
                'phone': '0901234567',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Email này đã được sử dụng bởi tài khoản khác.')


class RoleNavbarTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='admin_nav',
            email='admin_nav@courtflow.local',
            password='x',
            full_name='Chủ Sân',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        cls.staff = User.objects.create_user(
            username='staff_nav',
            email='staff_nav@courtflow.local',
            password='x',
            full_name='Lễ Tân A',
            role=User.Role.STAFF,
        )
        cls.customer = User.objects.create_user(
            username='cus_nav',
            email='cus_nav@courtflow.local',
            password='x',
            full_name='Khách B',
            role=User.Role.CUSTOMER,
        )

    def test_navbar_for_guest(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('accounts:login'))
        self.assertContains(response, reverse('accounts:register'))
        self.assertNotContains(response, 'Quầy lễ tân (POS)')
        self.assertNotContains(response, reverse('catalog:court_manage_list'))
        self.assertNotContains(response, reverse('accounts:logout'))

    def test_navbar_for_customer(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Khách B')
        self.assertContains(response, 'Khách hàng')
        self.assertContains(response, reverse('accounts:profile'))
        self.assertContains(response, reverse('accounts:logout'))
        self.assertNotContains(response, 'Quầy lễ tân (POS)')
        self.assertNotContains(response, 'Không gian Quản trị')
        self.assertNotContains(response, 'Không gian Lễ tân')
        self.assertNotContains(response, reverse('catalog:court_manage_list'))

    def test_navbar_for_staff(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lễ Tân A')
        self.assertContains(response, 'Lễ tân')
        self.assertContains(response, 'Quầy lễ tân (POS)')
        self.assertContains(response, 'Không gian Lễ tân')
        self.assertContains(response, reverse('accounts:profile'))
        self.assertNotContains(response, 'Không gian Quản trị')
        self.assertNotContains(response, reverse('catalog:court_manage_list'))

    def test_navbar_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Chủ Sân')
        self.assertContains(response, 'Quản trị')
        self.assertContains(response, 'Quầy lễ tân (POS)')
        self.assertContains(response, 'Không gian Quản trị')
        self.assertContains(response, reverse('catalog:court_manage_list'))
        self.assertContains(response, reverse('catalog:pricing_manage_list'))
