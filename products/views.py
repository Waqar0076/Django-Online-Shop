"""
Products app — views.py
Home, product list, product detail, search, category filter, and review views.
"""

from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views import View
from django.db.models import Avg, Count, Q
from django.db.models.functions import Coalesce
from django.utils.decorators import method_decorator

from .models import Category, Product, Review
from .forms import ReviewForm

PRODUCTS_PER_PAGE = 12

# Reused by any queryset whose cards need a star rating without triggering
# a separate average_rating/review_count query per product (N+1).
RATING_ANNOTATIONS = {
    'avg_rating': Coalesce(Avg('reviews__rating'), 0.0),
    'review_total': Count('reviews', distinct=True),
}


class HomeView(View):
    """Home page with hero section, featured products, and categories."""
    template_name = 'products/home.html'

    def get(self, request):
        # Latest 8 in-stock products for the featured grid
        featured_products = Product.objects.select_related('category').filter(
            stock__gt=0
        ).annotate(**RATING_ANNOTATIONS)[:8]
        categories = Category.objects.all()
        context = {
            'featured_products': featured_products,
            'categories': categories,
            'avg_range': range(1, 6),
        }
        return render(request, self.template_name, context)


class ProductListView(View):
    """
    Full product listing with optional category filtering
    and Q-object search support.
    """
    template_name = 'products/product_list.html'

    def get(self, request, category_slug=None):
        categories = Category.objects.annotate(product_total=Count('products', distinct=True))
        products = Product.objects.select_related('category').annotate(**RATING_ANNOTATIONS)
        active_category = None

        # ── Category filter via URL slug ──
        if category_slug:
            active_category = get_object_or_404(Category, slug=category_slug)
            products = products.filter(category=active_category)

        # ── Search via Q objects ──
        query = request.GET.get('q', '').strip()
        if query:
            products = products.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query)
            )

        # Aggregate annotations add an implicit GROUP BY, which makes Django
        # treat Product.Meta.ordering as unreliable for pagination — order
        # explicitly so page boundaries stay stable across requests.
        products = products.order_by('-created_at')

        total_count = products.count()
        page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get('page'))

        context = {
            'products': page_obj,
            'total_count': total_count,
            'categories': categories,
            'active_category': active_category,
            'query': query,
        }
        return render(request, self.template_name, context)


class ProductDetailView(View):
    """Product detail page with review form."""
    template_name = 'products/product_detail.html'

    def get(self, request, slug):
        product   = get_object_or_404(Product, slug=slug)
        reviews   = product.reviews.select_related('user').all()
        user_review = None
        review_form = ReviewForm()

        if request.user.is_authenticated:
            user_review = Review.objects.filter(user=request.user, product=product).first()
            if user_review:
                review_form = ReviewForm(instance=user_review)

        # Related products from same category (exclude self)
        related_products = Product.objects.filter(
            category=product.category
        ).exclude(id=product.id)[:4]

        context = {
            'product': product,
            'reviews': reviews,
            'user_review': user_review,
            'review_form': review_form,
            'related_products': related_products,
            'avg_rating_range': range(1, 6),
        }
        return render(request, self.template_name, context)


class SearchView(View):
    """Dedicated search results page using Q-object filtering."""
    template_name = 'products/search_results.html'

    def get(self, request):
        query = request.GET.get('q', '').strip()
        categories = Category.objects.all()
        result_count = 0
        page_obj = Paginator(Product.objects.none(), PRODUCTS_PER_PAGE).get_page(1)

        if query:
            products = Product.objects.select_related('category').annotate(**RATING_ANNOTATIONS).filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query)
            ).order_by('-created_at')
            result_count = products.count()
            page_obj = Paginator(products, PRODUCTS_PER_PAGE).get_page(request.GET.get('page'))

        context = {
            'query': query,
            'products': page_obj,
            'result_count': result_count,
            'categories': categories,
        }
        return render(request, self.template_name, context)


# ── REVIEW VIEWS ────────────────────────────────────────────────

@method_decorator(login_required, name='dispatch')
class AddReviewView(View):
    """Add or update a review for a product."""

    def post(self, request, slug):
        product = get_object_or_404(Product, slug=slug)
        existing = Review.objects.filter(user=request.user, product=product).first()

        form = ReviewForm(request.POST, instance=existing)
        if form.is_valid():
            review = form.save(commit=False)
            review.user    = request.user
            review.product = product
            review.save()
            if existing:
                messages.success(request, 'Your review has been updated.')
            else:
                messages.success(request, 'Thank you! Your review has been submitted.')
        else:
            messages.error(request, 'Please correct the errors in your review.')

        return redirect('products:product_detail', slug=slug)


@method_decorator(login_required, name='dispatch')
class DeleteReviewView(View):
    """Delete the current user's review for a product."""

    def post(self, request, slug):
        product = get_object_or_404(Product, slug=slug)
        review  = get_object_or_404(Review, user=request.user, product=product)
        review.delete()
        messages.success(request, 'Your review has been deleted.')
        return redirect('products:product_detail', slug=slug)
