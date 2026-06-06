"""
Products app — urls.py
URL patterns for home, product list, detail, search, categories, and reviews.
"""

from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    # Home
    path('', views.HomeView.as_view(), name='home'),

    # Product browsing
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/<slug:slug>/', views.ProductDetailView.as_view(), name='product_detail'),

    # Category filtering
    path('category/<slug:category_slug>/', views.ProductListView.as_view(), name='product_by_category'),

    # Search
    path('search/', views.SearchView.as_view(), name='search'),

    # Reviews
    path('products/<slug:slug>/review/add/', views.AddReviewView.as_view(), name='add_review'),
    path('products/<slug:slug>/review/delete/', views.DeleteReviewView.as_view(), name='delete_review'),
]
