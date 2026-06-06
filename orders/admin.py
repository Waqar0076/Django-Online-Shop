from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    """Allows administrators to view and manage order items inside the Order details view."""
    model = OrderItem
    raw_id_fields = ['product']
    extra = 0
    readonly_fields = ['price', 'subtotal']

    def subtotal(self, obj):
        return obj.subtotal
    subtotal.short_description = 'Subtotal ($)'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    Customizes order display in Django Admin.
    Adds search capabilities, status filtering, details inline, and quick status action updates.
    """
    list_display = ['order_id', 'user', 'first_name', 'last_name', 'total_amount', 'status', 'created_at']
    list_filter = ['status', 'created_at', 'updated_at']
    search_fields = ['first_name', 'last_name', 'email', 'order_id']
    readonly_fields = ['order_id', 'total_amount', 'shipping_cost', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    
    # Custom actions to update status in bulk
    actions = ['mark_processing', 'mark_shipped', 'mark_completed', 'mark_cancelled']

    def mark_processing(self, request, queryset):
        queryset.update(status='Processing')
        self.message_user(request, "Selected orders updated to Processing.")
    mark_processing.short_description = "Mark status as Processing"

    def mark_shipped(self, request, queryset):
        queryset.update(status='Shipped')
        self.message_user(request, "Selected orders updated to Shipped.")
    mark_shipped.short_description = "Mark status as Shipped"

    def mark_completed(self, request, queryset):
        queryset.update(status='Completed')
        self.message_user(request, "Selected orders updated to Completed.")
    mark_completed.short_description = "Mark status as Completed"

    def mark_cancelled(self, request, queryset):
        queryset.update(status='Cancelled')
        self.message_user(request, "Selected orders updated to Cancelled.")
    mark_cancelled.short_description = "Mark status as Cancelled"
