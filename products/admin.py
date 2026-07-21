"""
Products app — admin.py
Custom admin configuration for Category, Product, and Review.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, Review


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin panel for managing product categories."""
    list_display  = ('name', 'slug', 'product_count', 'created_at')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('name',)

    def product_count(self, obj):
        count = obj.products.count()
        return format_html('<strong>{}</strong>', count)
    product_count.short_description = 'Products'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Admin panel for managing products with image preview."""
    list_display   = ('name', 'category', 'price', 'stock', 'availability_badge', 'created_at')
    list_filter    = ('category', 'stock')
    search_fields  = ('name', 'description', 'category__name')
    prepopulated_fields = {'slug': ('name',)}
    list_editable  = ('price', 'stock')
    ordering       = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at', 'image_preview')

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'category', 'description')
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'stock')
        }),
        ('Media', {
            'fields': ('image', 'image_preview')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def availability_badge(self, obj):
        if obj.is_available:
            return format_html('<span style="color:#059669;font-weight:700;">✓ In Stock ({})</span>', obj.stock)
<<<<<<< HEAD
        return format_html('<span style="color:#dc2626;font-weight:700;">{}</span>', '✗ Out of Stock')
=======
        return format_html('<span style="color:#dc2626;font-weight:700;">✗ Out of Stock</span>')
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
    availability_badge.short_description = 'Availability'

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height:150px; border-radius:8px;" />', obj.image.url)
        return 'No image uploaded'
    image_preview.short_description = 'Image Preview'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin panel for viewing and moderating product reviews."""
    list_display  = ('user', 'product', 'star_display', 'comment_preview', 'created_at')
    list_filter   = ('rating',)
    search_fields = ('user__username', 'product__name', 'comment')
    ordering      = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

    def star_display(self, obj):
        stars = '★' * obj.rating + '☆' * (5 - obj.rating)
        return format_html('<span style="color:#f59e0b;font-size:1.1em;">{}</span>', stars)
    star_display.short_description = 'Rating'

    def comment_preview(self, obj):
        return obj.comment[:80] + '…' if len(obj.comment) > 80 else obj.comment
    comment_preview.short_description = 'Comment'
