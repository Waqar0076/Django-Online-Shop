from django.db.models import Sum
from .models import CartItem

def cart_count(request):
    """
    Context processor returning total items in the authenticated user's cart.
    This is loaded globally in templates to populate the cart badge in the navbar.
    """
    if not request.user.is_authenticated:
        return {'cart_count': 0}
    total = CartItem.objects.filter(cart__user=request.user).aggregate(
        total_qty=Sum('quantity')
    )['total_qty']
    return {'cart_count': total or 0}
