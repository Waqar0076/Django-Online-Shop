from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib import messages
from products.models import Product
from .models import Cart, CartItem


@method_decorator(login_required, name='dispatch')
class CartDetailView(View):
    """View to display items currently in the user's cart."""
    template_name = 'cart/cart.html'

    def get(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        return render(request, self.template_name, {'cart': cart})


@method_decorator(login_required, name='dispatch')
class AddToCartView(View):
    """View to add items to the cart, verifying product availability and stock constraints."""
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        try:
            quantity = int(request.POST.get('quantity', 1))
        except (ValueError, TypeError):
            quantity = 1

        if quantity <= 0:
            messages.error(request, "Quantity must be greater than zero.")
            return redirect('products:product_detail', slug=product.slug)

        if not product.is_available:
            messages.error(request, "This product is currently out of stock.")
            return redirect('products:product_detail', slug=product.slug)

        if product.stock < quantity:
            messages.error(request, f"Sorry, only {product.stock} items are in stock.")
            return redirect('products:product_detail', slug=product.slug)

        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product)

        if not item_created:
            new_qty = cart_item.quantity + quantity
            if product.stock < new_qty:
                messages.error(
                    request,
                    f"Cannot add more. Only {product.stock} items are available in stock, "
                    f"and you already have {cart_item.quantity} in your cart."
                )
                return redirect('products:product_detail', slug=product.slug)
            cart_item.quantity = new_qty
            cart_item.save()
        else:
            cart_item.quantity = quantity
            cart_item.save()

        messages.success(request, f"Added {quantity} x {product.name} to your cart.")
        return redirect('cart:cart_detail')


@method_decorator(login_required, name='dispatch')
class UpdateCartItemView(View):
    """View to modify the quantity of a cart item (increase/decrease or manual set)."""
    def post(self, request, item_id):
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        action = request.POST.get('action')

        if action == 'increase':
            if cart_item.product.stock > cart_item.quantity:
                cart_item.quantity += 1
                cart_item.save()
                messages.success(request, f"Increased quantity of {cart_item.product.name}.")
            else:
                messages.error(request, f"Cannot increase. Only {cart_item.product.stock} items in stock.")
        elif action == 'decrease':
            if cart_item.quantity > 1:
                cart_item.quantity -= 1
                cart_item.save()
                messages.success(request, f"Decreased quantity of {cart_item.product.name}.")
            else:
                product_name = cart_item.product.name
                cart_item.delete()
                messages.success(request, f"Removed {product_name} from your cart.")
        elif action == 'set':
            try:
                quantity = int(request.POST.get('quantity'))
                if quantity <= 0:
                    product_name = cart_item.product.name
                    cart_item.delete()
                    messages.success(request, f"Removed {product_name} from your cart.")
                elif quantity <= cart_item.product.stock:
                    cart_item.quantity = quantity
                    cart_item.save()
                    messages.success(request, f"Updated quantity of {cart_item.product.name} to {quantity}.")
                else:
                    messages.error(request, f"Cannot set quantity to {quantity}. Only {cart_item.product.stock} items in stock.")
            except (ValueError, TypeError):
                messages.error(request, "Invalid quantity value.")

        return redirect('cart:cart_detail')


@method_decorator(login_required, name='dispatch')
class RemoveFromCartView(View):
    """View to remove an item completely from the cart."""
    def post(self, request, item_id):
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        product_name = cart_item.product.name
        cart_item.delete()
        messages.success(request, f"Removed {product_name} from your cart.")
        return redirect('cart:cart_detail')


@method_decorator(login_required, name='dispatch')
class ClearCartView(View):
    """View to clear all items in the user's cart."""
    def post(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        messages.success(request, "Your cart has been cleared.")
        return redirect('cart:cart_detail')
