import uuid
from django.db import models
from django.contrib.auth.models import User
from products.models import Product

class Order(models.Model):
    """
    Order model representing a customer order, shipping details,
    order status, and final amounts.
    """
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Shipped', 'Shipped'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    
    # Shipping information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    
    # Pricing info
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_cost = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order {self.order_id} by {self.user.username}"

    @property
    def full_name(self):
        """Return user's full name for shipping."""
        return f"{self.first_name} {self.last_name}"

    @property
    def full_address(self):
        """Return formatted full address."""
        return f"{self.address}, {self.city}, {self.postal_code}, {self.country}"

    @property
    def total_items(self):
        """Count total quantity of items in this order."""
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self):
        """Calculate order subtotal (total amount minus shipping cost)."""
        return self.total_amount - self.shipping_cost


class OrderItem(models.Model):
    """
    OrderItem representing individual products bought in an order,
    capturing purchase-time price.
    """
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2) # frozen price at checkout
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        if self.product:
            return f"{self.quantity} x {self.product.name}"
        return f"{self.quantity} x [Deleted Product]"

    @property
    def subtotal(self):
        """Calculate total price for this item's quantity."""
        return self.price * self.quantity
