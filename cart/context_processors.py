from django.db.models import Sum
from .models import Cart

def cart_count(request):
    """
    Context processor returning total items in the authenticated user's cart.
    This is loaded globally in templates to populate the cart badge in the navbar.
    """
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            total = cart.items.aggregate(total_qty=Sum('quantity'))['total_qty']
            return {'cart_count': total or 0}
        except Cart.DoesNotExist:
            return {'cart_count': 0}
    return {'cart_count': 0}
