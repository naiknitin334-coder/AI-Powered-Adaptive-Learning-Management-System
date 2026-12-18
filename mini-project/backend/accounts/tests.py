from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from accounts.models import CustomUser


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.register_url = reverse('auth-register')
        self.login_url = reverse('auth-login')
        self.refresh_url = reverse('auth-refresh')
        self.me_url = reverse('auth-me')
        self.logout_url = reverse('auth-logout')

    def test_register_student_and_prevent_role_escalation(self):
        payload = {
            'first_name': 'Alice',
            'last_name': 'Student',
            'email': 'Alice@Example.com',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
            'role': 'admin',
            'is_staff': True,
            'is_superuser': True,
        }
        response = self.client.post(self.register_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], 'alice@example.com')
        self.assertEqual(response.data['user']['role'], 'student')

        user = CustomUser.objects.get(email='alice@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.role, 'student')

    def test_duplicate_email_registration_rejected(self):
        CustomUser.objects.create_user(
            email='dup@example.com',
            password='StrongPassword123!',
            first_name='Dup',
            last_name='User',
        )
        response = self.client.post(
            self.register_url,
            {
                'first_name': 'Dup',
                'last_name': 'Two',
                'email': 'DUP@example.com',
                'password': 'StrongPassword123!',
                'password_confirm': 'StrongPassword123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_and_me_endpoints(self):
        CustomUser.objects.create_user(
            email='bob@example.com',
            password='StrongPassword123!',
            first_name='Bob',
            last_name='Learner',
        )
        # Anonymous rejected
        anon_res = self.client.get(self.me_url)
        self.assertEqual(anon_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Bad password rejected
        bad_res = self.client.post(
            self.login_url,
            {'email': 'bob@example.com', 'password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(bad_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Valid login
        login_res = self.client.post(
            self.login_url,
            {'email': 'bob@example.com', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access = login_res.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        me_res = self.client.get(self.me_url)
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['email'], 'bob@example.com')

        # Profile PATCH cannot escalate role
        patch_res = self.client.patch(
            self.me_url,
            {'first_name': 'Robert', 'role': 'admin'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['first_name'], 'Robert')
        self.assertEqual(patch_res.data['role'], 'student')

    def test_refresh_and_logout_blacklists_token(self):
        CustomUser.objects.create_user(
            email='carol@example.com',
            password='StrongPassword123!',
            first_name='Carol',
            last_name='Smith',
        )
        login_res = self.client.post(
            self.login_url,
            {'email': 'carol@example.com', 'password': 'StrongPassword123!'},
            format='json',
        )
        access = login_res.data['access']
        refresh = login_res.data['refresh']

        refresh_res = self.client.post(self.refresh_url, {'refresh': refresh}, format='json')
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        new_refresh = refresh_res.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout_res = self.client.post(self.logout_url, {'refresh': new_refresh}, format='json')
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # Reusing blacklisted refresh token fails
        reuse_res = self.client.post(self.refresh_url, {'refresh': new_refresh}, format='json')
        self.assertEqual(reuse_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_private_endpoints_reject_unauthenticated_and_admin_restricted(self):
        protected_urls = [
            reverse('auth-me'),
            reverse('material-list-create'),
            reverse('quiz-list'),
            reverse('attempt-list'),
            reverse('analytics-overview'),
            reverse('analytics-topics'),
            reverse('recommendations-list'),
            reverse('study-plan-list'),
        ]
        for url in protected_urls:
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED, f'Expected 401 for {url}')

        # Student cannot access Django admin
        student = CustomUser.objects.create_user(
            email='plainstudent@example.com',
            password='StrongPassword123!',
            first_name='Plain',
            last_name='Student',
        )
        self.client.force_login(student)
        admin_student_res = self.client.get('/admin/')
        self.assertEqual(admin_student_res.status_code, status.HTTP_302_FOUND)

        # Staff/admin user can access Django admin
        admin_user = CustomUser.objects.create_superuser(
            email='admin@example.com',
            password='AdminPassword123!',
            first_name='Site',
            last_name='Admin',
        )
        self.client.force_login(admin_user)
        admin_res = self.client.get('/admin/')
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)

