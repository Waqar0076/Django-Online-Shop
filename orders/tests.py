from decimal import Decimal

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from cart.models import Cart, CartItem
from products.models import Product
from .models import Order, OrderItem


def make_product(name='Test Product', price='50.00', stock=10):
    return Product.objects.create(name=name, price=Decimal(price), stock=stock)


CHECKOUT_FORM_DATA = {
    'first_name': 'Jane',
    'last_name': 'Doe',
    'email': 'jane.doe@example.com',
    'address': '123 Main St',
    'city': 'Springfield',
    'postal_code': '12345',
    'country': 'USA',
}

PAYMENT_FORM_DATA = {
    'card_name': 'Jane Doe',
    'card_number': '4242 4242 4242 4242',
    'expiry': '12/29',
    'cvv': '123',
}


class OrderModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.order = Order.objects.create(
            user=self.user, first_name='Jane', last_name='Doe', email='jane@example.com',
            address='123 Main St', city='Springfield', postal_code='12345', country='USA',
            total_amount=Decimal('60.00'), shipping_cost=Decimal('10.00'),
        )

    def test_full_name(self):
        self.assertEqual(self.order.full_name, 'Jane Doe')

    def test_full_address(self):
        self.assertEqual(self.order.full_address, '123 Main St, Springfield, 12345, USA')

    def test_subtotal_excludes_shipping(self):
        self.assertEqual(self.order.subtotal, Decimal('50.00'))

    def test_total_items_sums_order_item_quantities(self):
        product = make_product()
        OrderItem.objects.create(order=self.order, product=product, price=product.price, quantity=3)
        self.assertEqual(self.order.total_items, 3)


class CheckoutViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.client.login(username='shopper', password='pass12345')
        self.cart = Cart.objects.create(user=self.user)
        self.url = reverse('orders:checkout')

    def test_get_redirects_when_cart_empty(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('cart:cart_detail'))

    def test_get_renders_form_with_items_in_cart(self):
        product = make_product()
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_checkout_post_stores_shipping_and_redirects_to_payment(self):
        product = make_product()
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)

        response = self.client.post(self.url, CHECKOUT_FORM_DATA)

        self.assertRedirects(response, reverse('orders:payment'))
        self.assertFalse(Order.objects.filter(user=self.user).exists())  # not created yet
        self.assertEqual(self.client.session['checkout_shipping_data']['email'], 'jane.doe@example.com')

    def test_successful_payment_creates_order_and_decrements_stock(self):
        product = make_product(price='30.00', stock=5)
        CartItem.objects.create(cart=self.cart, product=product, quantity=2)
        self.client.post(self.url, CHECKOUT_FORM_DATA)  # shipping step

        response = self.client.post(reverse('orders:payment'), PAYMENT_FORM_DATA)

        order = Order.objects.get(user=self.user)
        self.assertRedirects(response, reverse('orders:order_success', args=[order.order_id]))

        product.refresh_from_db()
        self.assertEqual(product.stock, 3)

        self.assertEqual(OrderItem.objects.filter(order=order).count(), 1)
        # 2 x $30 = $60 subtotal, under the $100 free-shipping threshold -> +$10 flat shipping.
        self.assertEqual(order.total_amount, Decimal('70.00'))

        # Cart should be emptied after a successful payment.
        self.assertEqual(self.cart.items.count(), 0)

        # Shipping data should no longer be sitting in the session.
        self.assertNotIn('checkout_shipping_data', self.client.session)

        # A confirmation email should have been dispatched.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(str(order.order_id), mail.outbox[0].subject)

    def test_payment_fails_and_rolls_back_when_stock_insufficient(self):
        product = make_product(price='30.00', stock=1)
        CartItem.objects.create(cart=self.cart, product=product, quantity=2)
        self.client.post(self.url, CHECKOUT_FORM_DATA)  # shipping step

        response = self.client.post(reverse('orders:payment'), PAYMENT_FORM_DATA)

        self.assertEqual(response.status_code, 200)  # re-renders payment page with error
        self.assertFalse(Order.objects.filter(user=self.user).exists())

        product.refresh_from_db()
        self.assertEqual(product.stock, 1)  # unchanged — transaction rolled back

        # Cart should be untouched since the order was never placed.
        self.assertEqual(self.cart.items.count(), 1)

    def test_payment_requires_shipping_data_in_session(self):
        product = make_product()
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)

        # Jumping straight to payment without completing the shipping step first.
        response = self.client.get(reverse('orders:payment'))

        self.assertRedirects(response, self.url)

    def test_checkout_requires_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)


class OrderHistoryAndDetailViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.other_user = User.objects.create_user('other', password='pass12345')
        self.order = Order.objects.create(
            user=self.user, first_name='Jane', last_name='Doe', email='jane@example.com',
            address='123 Main St', city='Springfield', postal_code='12345', country='USA',
            total_amount=Decimal('50.00'), shipping_cost=Decimal('0.00'),
        )

    def test_history_requires_login(self):
        response = self.client.get(reverse('orders:order_history'))
        self.assertEqual(response.status_code, 302)

    def test_history_lists_only_own_orders(self):
        self.client.login(username='shopper', password='pass12345')
        response = self.client.get(reverse('orders:order_history'))
        self.assertIn(self.order, response.context['orders'])

    def test_detail_visible_to_owner(self):
        self.client.login(username='shopper', password='pass12345')
        response = self.client.get(reverse('orders:order_detail', args=[self.order.order_id]))
        self.assertEqual(response.status_code, 200)

    def test_detail_hidden_from_other_users(self):
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('orders:order_detail', args=[self.order.order_id]))
        self.assertEqual(response.status_code, 404)
