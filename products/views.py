"""
Products app — views.py
Home, product list, product detail, search, category filter, and review views.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views import View
from django.db.models import Q
from django.utils.decorators import method_decorator

from .models import Category, Product, Review
from .forms import ReviewForm


class HomeView(View):
    """Home page with hero section, featured products, and categories."""
    template_name = 'products/home.html'

    def get(self, request):
        # Latest 8 products for featured grid
        featured_products = Product.objects.select_related('category').filter(stock__gt=0)[:8]
        # All products for the full grid (last 12)
        all_products = Product.objects.select_related('category')[:12]
        categories   = Category.objects.all()
        context = {
            'featured_products': featured_products,
            'all_products': all_products,
            'categories': categories,
        }
        return render(request, self.template_name, context)


class ProductListView(View):
    """
    Full product listing with optional category filtering
    and Q-object search support.
    """
    template_name = 'products/product_list.html'

    def get(self, request, category_slug=None):
        categories   = Category.objects.all()
        products     = Product.objects.select_related('category')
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

        context = {
            'products': products,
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
        query    = request.GET.get('q', '').strip()
        products = Product.objects.none()
        categories = Category.objects.all()

        if query:
            products = Product.objects.select_related('category').filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query)
            )

        context = {
            'query': query,
            'products': products,
            'result_count': products.count(),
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
