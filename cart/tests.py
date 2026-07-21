<<<<<<< HEAD
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from products.models import Product
from .models import Cart, CartItem


def make_product(name='Test Product', price='50.00', stock=10):
    return Product.objects.create(name=name, price=Decimal(price), stock=stock)


class CartModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.cart = Cart.objects.create(user=self.user)

    def test_total_price_sums_item_subtotals(self):
        p1 = make_product(name='Product One', price='20.00')
        p2 = make_product(name='Product Two', price='15.00')
        CartItem.objects.create(cart=self.cart, product=p1, quantity=2)  # 40
        CartItem.objects.create(cart=self.cart, product=p2, quantity=1)  # 15
        self.assertEqual(self.cart.total_price, Decimal('55.00'))

    def test_shipping_free_when_empty(self):
        self.assertEqual(self.cart.shipping_price, 0)

    def test_shipping_flat_fee_under_threshold(self):
        product = make_product(price='40.00')
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.assertEqual(self.cart.shipping_price, 10)

    def test_shipping_free_at_or_above_threshold(self):
        product = make_product(price='100.00')
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.assertEqual(self.cart.shipping_price, 0)

    def test_final_total_includes_shipping(self):
        product = make_product(price='40.00')
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.assertEqual(self.cart.final_total, Decimal('50.00'))

    def test_free_shipping_shortage(self):
        product = make_product(price='60.00')
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.assertEqual(self.cart.free_shipping_shortage, Decimal('40.00'))


class AddToCartViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.client.login(username='shopper', password='pass12345')
        self.product = make_product(stock=5)

    def test_requires_login(self):
        self.client.logout()
        response = self.client.post(
            reverse('cart:add_to_cart', args=[self.product.id]), {'quantity': 1}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_adds_new_item_to_cart(self):
        response = self.client.post(
            reverse('cart:add_to_cart', args=[self.product.id]), {'quantity': 2}
        )
        self.assertRedirects(response, reverse('cart:cart_detail'))
        item = CartItem.objects.get(cart__user=self.user, product=self.product)
        self.assertEqual(item.quantity, 2)

    def test_adding_again_increments_existing_item(self):
        self.client.post(reverse('cart:add_to_cart', args=[self.product.id]), {'quantity': 2})
        self.client.post(reverse('cart:add_to_cart', args=[self.product.id]), {'quantity': 1})
        item = CartItem.objects.get(cart__user=self.user, product=self.product)
        self.assertEqual(item.quantity, 3)

    def test_cannot_exceed_available_stock(self):
        response = self.client.post(
            reverse('cart:add_to_cart', args=[self.product.id]), {'quantity': 99}
        )
        self.assertRedirects(
            response, reverse('products:product_detail', args=[self.product.slug])
        )
        self.assertFalse(CartItem.objects.filter(cart__user=self.user).exists())

    def test_out_of_stock_product_rejected(self):
        out_of_stock = make_product(name='Out of Stock Product', stock=0)
        response = self.client.post(
            reverse('cart:add_to_cart', args=[out_of_stock.id]), {'quantity': 1}
        )
        self.assertRedirects(
            response, reverse('products:product_detail', args=[out_of_stock.slug])
        )
        self.assertFalse(CartItem.objects.filter(cart__user=self.user).exists())


class UpdateCartItemViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.client.login(username='shopper', password='pass12345')
        self.cart = Cart.objects.create(user=self.user)
        self.product = make_product(stock=5)
        self.item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)

    def test_increase_within_stock(self):
        self.client.post(reverse('cart:update_cart_item', args=[self.item.id]), {'action': 'increase'})
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 3)

    def test_increase_blocked_at_stock_limit(self):
        self.item.quantity = 5
        self.item.save()
        self.client.post(reverse('cart:update_cart_item', args=[self.item.id]), {'action': 'increase'})
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 5)

    def test_decrease_reduces_quantity(self):
        self.client.post(reverse('cart:update_cart_item', args=[self.item.id]), {'action': 'decrease'})
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 1)

    def test_decrease_below_one_removes_item(self):
        self.item.quantity = 1
        self.item.save()
        self.client.post(reverse('cart:update_cart_item', args=[self.item.id]), {'action': 'decrease'})
        self.assertFalse(CartItem.objects.filter(id=self.item.id).exists())

    def test_set_to_zero_removes_item(self):
        self.client.post(
            reverse('cart:update_cart_item', args=[self.item.id]),
            {'action': 'set', 'quantity': 0},
        )
        self.assertFalse(CartItem.objects.filter(id=self.item.id).exists())

    def test_set_above_stock_rejected(self):
        self.client.post(
            reverse('cart:update_cart_item', args=[self.item.id]),
            {'action': 'set', 'quantity': 999},
        )
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 2)

    def test_cannot_modify_other_users_item(self):
        other = User.objects.create_user('other', password='pass12345')
        self.client.login(username='other', password='pass12345')
        response = self.client.post(
            reverse('cart:update_cart_item', args=[self.item.id]), {'action': 'increase'}
        )
        self.assertEqual(response.status_code, 404)


class RemoveAndClearCartViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('shopper', password='pass12345')
        self.client.login(username='shopper', password='pass12345')
        self.cart = Cart.objects.create(user=self.user)
        self.product = make_product(stock=5)
        self.item = CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)

    def test_remove_item(self):
        self.client.post(reverse('cart:remove_from_cart', args=[self.item.id]))
        self.assertFalse(CartItem.objects.filter(id=self.item.id).exists())

    def test_clear_cart_removes_all_items(self):
        second_product = make_product(name='Second', stock=5)
        CartItem.objects.create(cart=self.cart, product=second_product, quantity=1)
        self.client.post(reverse('cart:clear_cart'))
        self.assertEqual(self.cart.items.count(), 0)
=======
from django.test import TestCase

# Create your tests here.
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
