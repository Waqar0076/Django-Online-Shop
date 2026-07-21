<<<<<<< HEAD
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, Review


def make_product(name='Test Product', category=None, price='19.99', stock=10):
    return Product.objects.create(
        category=category, name=name, price=Decimal(price), stock=stock,
        description='A product used for testing.',
    )


class CategoryModelTests(TestCase):
    def test_slug_auto_generated_from_name(self):
        category = Category.objects.create(name='Home & Living')
        self.assertEqual(category.slug, 'home-living')

    def test_explicit_slug_preserved(self):
        category = Category.objects.create(name='Books', slug='custom-slug')
        self.assertEqual(category.slug, 'custom-slug')


class ProductModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Electronics')

    def test_slug_auto_generated_from_name(self):
        product = make_product(name='Wireless Mouse', category=self.category)
        self.assertEqual(product.slug, 'wireless-mouse')

    def test_is_available_true_when_in_stock(self):
        product = make_product(stock=5)
        self.assertTrue(product.is_available)

    def test_is_available_false_when_out_of_stock(self):
        product = make_product(stock=0)
        self.assertFalse(product.is_available)

    def test_average_rating_with_no_reviews_is_zero(self):
        product = make_product()
        self.assertEqual(product.average_rating, 0)

    def test_average_rating_computed_from_reviews(self):
        product = make_product()
        user1 = User.objects.create_user('u1', password='pass12345')
        user2 = User.objects.create_user('u2', password='pass12345')
        Review.objects.create(user=user1, product=product, rating=5)
        Review.objects.create(user=user2, product=product, rating=3)
        self.assertEqual(product.average_rating, 4)
        self.assertEqual(product.review_count, 2)


class HomeViewTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse('products:home'))
        self.assertEqual(response.status_code, 200)


class ProductListViewTests(TestCase):
    def setUp(self):
        self.electronics = Category.objects.create(name='Electronics')
        self.fashion = Category.objects.create(name='Fashion')
        self.laptop = make_product(name='Gaming Laptop', category=self.electronics)
        self.jacket = make_product(name='Leather Jacket', category=self.fashion)

    def test_lists_all_products_without_filter(self):
        response = self.client.get(reverse('products:product_list'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.laptop, response.context['products'])
        self.assertIn(self.jacket, response.context['products'])

    def test_filters_by_category_slug(self):
        response = self.client.get(
            reverse('products:product_by_category', args=[self.electronics.slug])
        )
        self.assertEqual(response.status_code, 200)
        products = list(response.context['products'])
        self.assertIn(self.laptop, products)
        self.assertNotIn(self.jacket, products)

    def test_search_matches_name_description_and_category(self):
        response = self.client.get(reverse('products:product_list'), {'q': 'Gaming'})
        products = list(response.context['products'])
        self.assertIn(self.laptop, products)
        self.assertNotIn(self.jacket, products)

    def test_unknown_category_slug_returns_404(self):
        response = self.client.get(
            reverse('products:product_by_category', args=['does-not-exist'])
        )
        self.assertEqual(response.status_code, 404)


class ProductDetailViewTests(TestCase):
    def setUp(self):
        self.product = make_product(name='Standing Desk')

    def test_detail_page_loads_for_valid_slug(self):
        response = self.client.get(
            reverse('products:product_detail', args=[self.product.slug])
        )
        self.assertEqual(response.status_code, 200)

    def test_invalid_slug_returns_404(self):
        response = self.client.get(
            reverse('products:product_detail', args=['does-not-exist'])
        )
        self.assertEqual(response.status_code, 404)


class SearchViewTests(TestCase):
    def test_empty_query_returns_no_results(self):
        response = self.client.get(reverse('products:search'))
        self.assertEqual(response.context['result_count'], 0)

    def test_query_returns_matching_products(self):
        make_product(name='Bluetooth Speaker')
        response = self.client.get(reverse('products:search'), {'q': 'Bluetooth'})
        self.assertEqual(response.context['result_count'], 1)


class ReviewViewTests(TestCase):
    def setUp(self):
        self.product = make_product()
        self.user = User.objects.create_user('reviewer', password='pass12345')

    def test_add_review_requires_login(self):
        response = self.client.post(
            reverse('products:add_review', args=[self.product.slug]),
            {'rating': 5, 'comment': 'Great!'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_authenticated_user_can_add_review(self):
        self.client.login(username='reviewer', password='pass12345')
        response = self.client.post(
            reverse('products:add_review', args=[self.product.slug]),
            {'rating': 4, 'comment': 'Pretty good.'},
        )
        self.assertRedirects(
            response, reverse('products:product_detail', args=[self.product.slug])
        )
        review = Review.objects.get(user=self.user, product=self.product)
        self.assertEqual(review.rating, 4)

    def test_second_submission_updates_existing_review_not_duplicate(self):
        self.client.login(username='reviewer', password='pass12345')
        self.client.post(
            reverse('products:add_review', args=[self.product.slug]),
            {'rating': 3, 'comment': 'Okay.'},
        )
        self.client.post(
            reverse('products:add_review', args=[self.product.slug]),
            {'rating': 5, 'comment': 'Actually great.'},
        )
        self.assertEqual(
            Review.objects.filter(user=self.user, product=self.product).count(), 1
        )
        review = Review.objects.get(user=self.user, product=self.product)
        self.assertEqual(review.rating, 5)

    def test_delete_review_removes_it(self):
        Review.objects.create(user=self.user, product=self.product, rating=5, comment='x')
        self.client.login(username='reviewer', password='pass12345')
        response = self.client.post(
            reverse('products:delete_review', args=[self.product.slug])
        )
        self.assertRedirects(
            response, reverse('products:product_detail', args=[self.product.slug])
        )
        self.assertFalse(
            Review.objects.filter(user=self.user, product=self.product).exists()
        )
=======
from django.test import TestCase

# Create your tests here.
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
