from django.db import models
from django.contrib.auth.models import User
from products.models import Product

class Cart(models.Model):
    """
    Cart model representing a user's active shopping cart.
    OneToOne field ensures each user has at most one shopping cart.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart - {self.user.username}"

    @property
    def total_price(self):
        """Calculate the total price of all items currently in the cart."""
        return sum(item.subtotal for item in self.items.all())

    @property
    def shipping_price(self):
        """Calculate shipping cost. Free above $100, flat $10 if under $100."""
        total = self.total_price
        if total == 0 or total >= 100:
            return 0
        return 10

    @property
    def final_total(self):
        """Calculate total price including shipping."""
        return self.total_price + self.shipping_price

    @property
    def free_shipping_shortage(self):
        """Amount remaining to get free shipping."""
        total = self.total_price
        if total >= 100 or total == 0:
            return 0
        return 100 - total


class CartItem(models.Model):
    """
    CartItem representing a product and its quantity added to a specific cart.
    """
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']
        unique_together = ('cart', 'product') # prevent duplicate entries for the same product

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def subtotal(self):
        """Calculate subtotal price for this item based on product price and quantity."""
        return self.product.price * self.quantity
