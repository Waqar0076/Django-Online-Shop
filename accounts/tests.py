<<<<<<< HEAD
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from orders.models import Order


class RegisterViewTests(TestCase):
    def setUp(self):
        self.url = reverse('accounts:register')

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')

    def test_authenticated_user_redirected_away(self):
        User.objects.create_user('existing', password='pass12345')
        self.client.login(username='existing', password='pass12345')
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('products:home'))

    def test_valid_registration_creates_and_logs_in_user(self):
        response = self.client.post(self.url, {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'strongpassword123',
            'confirm_password': 'strongpassword123',
        })
        self.assertRedirects(response, reverse('products:home'))
        self.assertTrue(User.objects.filter(username='newuser').exists())
        # Password should be hashed, not stored in plaintext.
        user = User.objects.get(username='newuser')
        self.assertNotEqual(user.password, 'strongpassword123')
        # User should now be logged in.
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)

    def test_password_mismatch_rejected(self):
        response = self.client.post(self.url, {
            'username': 'newuser2',
            'email': 'newuser2@example.com',
            'password': 'strongpassword123',
            'confirm_password': 'differentpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser2').exists())

    def test_duplicate_email_rejected(self):
        User.objects.create_user('first', email='dup@example.com', password='pass12345')
        response = self.client.post(self.url, {
            'username': 'second',
            'email': 'dup@example.com',
            'password': 'strongpassword123',
            'confirm_password': 'strongpassword123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='second').exists())


class LoginViewTests(TestCase):
    def setUp(self):
        self.url = reverse('accounts:login')
        self.user = User.objects.create_user('shopper', password='pass12345')

    def test_valid_login_succeeds(self):
        response = self.client.post(self.url, {'username': 'shopper', 'password': 'pass12345'})
        self.assertRedirects(response, reverse('products:home'))

    def test_invalid_login_shows_error(self):
        response = self.client.post(self.url, {'username': 'shopper', 'password': 'wrongpass'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class LogoutViewTests(TestCase):
    def test_logout_requires_post_and_clears_session(self):
        user = User.objects.create_user('shopper', password='pass12345')
        self.client.login(username='shopper', password='pass12345')
        response = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(response, reverse('products:home'))
        response = self.client.get(reverse('accounts:profile'))
        self.assertNotEqual(response.status_code, 200)


class ProfileViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.url = reverse('accounts:profile')

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_authenticated_user_sees_order_stats(self):
        Order.objects.create(
            user=self.user, first_name='A', last_name='B', email='a@b.com',
            address='1 Main St', city='City', postal_code='11111', country='Country',
            total_amount=Decimal('50.00'), shipping_cost=Decimal('0.00'),
        )
        Order.objects.create(
            user=self.user, first_name='A', last_name='B', email='a@b.com',
            address='1 Main St', city='City', postal_code='11111', country='Country',
            total_amount=Decimal('30.00'), shipping_cost=Decimal('0.00'),
        )
        self.client.login(username='shopper', password='pass12345')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_orders'], 2)
        self.assertEqual(response.context['total_spent'], Decimal('80.00'))
=======
from django.test import TestCase

# Create your tests here.
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
