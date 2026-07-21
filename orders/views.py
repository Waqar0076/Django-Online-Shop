<<<<<<< HEAD
import logging
=======
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db import transaction
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from cart.models import Cart
<<<<<<< HEAD
from products.models import Product
from .models import Order, OrderItem
from .forms import OrderCreateForm

logger = logging.getLogger(__name__)

=======
from .models import Order, OrderItem
from .forms import OrderCreateForm

>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
@method_decorator(login_required, name='dispatch')
class CheckoutView(View):
    """
    Handles checkout display and placement of order inside an atomic transaction.
    Reduces inventory stock, records frozen prices, clears the cart, and sends an email.
    """
    template_name = 'orders/checkout.html'

    def get(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        if not cart.items.exists():
            messages.warning(request, "Your cart is empty. Add products before checking out.")
            return redirect('cart:cart_detail')
            
        form = OrderCreateForm(initial={
            'email': request.user.email,
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
        })
        context = {
            'cart': cart,
            'form': form
        }
        return render(request, self.template_name, context)

    def post(self, request):
        cart, created = Cart.objects.get_or_create(user=request.user)
        if not cart.items.exists():
            messages.warning(request, "Your cart is empty. Add products before checking out.")
            return redirect('cart:cart_detail')
            
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                # Wrap inside database transaction block
                with transaction.atomic():
                    # Create the order outline
                    order = form.save(commit=False)
                    order.user = request.user
                    order.shipping_cost = cart.shipping_price
                    order.total_amount = cart.final_total
                    order.save()
                    
<<<<<<< HEAD
                    # Loop items to check stock and write OrderItems.
                    # select_for_update() locks each product row for the duration of the
                    # transaction, preventing two concurrent checkouts from overselling the
                    # same stock (no-op on SQLite, but takes effect on Postgres/MySQL).
                    for item in cart.items.select_related('product').all():
                        product = Product.objects.select_for_update().get(pk=item.product_id)
=======
                    # Loop items to check stock and write OrderItems
                    for item in cart.items.all():
                        product = item.product
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
                        if product.stock < item.quantity:
                            # Triggers database rollback automatically
                            raise ValueError(f"Insufficient stock for {product.name}. Only {product.stock} items left.")
                        
                        # Subtract stock
                        product.stock -= item.quantity
                        product.save()
                        
                        # Log the item details at checkout price
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            price=product.price,
                            quantity=item.quantity
                        )
                    
                    # Empty the active shopping cart
                    cart.items.all().delete()
                    
                # Transaction succeeded. Dispatch confirmation email (failsafe)
                self.send_order_email(order)
                
                messages.success(request, "Thank you! Your order has been placed successfully.")
                return redirect('orders:order_success', order_id=order.order_id)
                
            except ValueError as e:
                messages.error(request, str(e))
<<<<<<< HEAD
            except Exception:
                logger.exception("Unexpected error while placing order for user_id=%s", request.user.id)
=======
            except Exception as e:
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173
                messages.error(request, "An unexpected error occurred while placing your order. Please try again.")
                
        context = {
            'cart': cart,
            'form': form
        }
        return render(request, self.template_name, context)

    def send_order_email(self, order):
        """Sends order confirmation details to customer's email address."""
        subject = f"Order Confirmation - ShopVista Order #{order.order_id}"
        message = f"Hello {order.first_name},\n\n" \
                  f"Thank you for shopping with us! We have successfully received your order.\n\n" \
                  f"Order Details:\n" \
                  f"--------------\n" \
                  f"Order ID: {order.order_id}\n" \
                  f"Date: {order.created_at.strftime('%Y-%m-%d %H:%M')}\n" \
                  f"Recipient: {order.full_name}\n" \
                  f"Shipping Address: {order.full_address}\n\n" \
                  f"Items Ordered:\n"
                  
        for item in order.items.all():
            prod_name = item.product.name if item.product else "[Deleted Product]"
            message += f"- {prod_name} | Qty: {item.quantity} | Price: ${item.price} (Subtotal: ${item.subtotal})\n"
            
        message += f"\nShipping Cost: ${order.shipping_cost}\n"
        message += f"Total Paid: ${order.total_amount}\n\n" \
                  f"We are preparing your items and will notify you as soon as they ship.\n\n" \
                  f"Best regards,\n" \
                  f"The ShopVista Team"
                  
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [order.email],
<<<<<<< HEAD
                fail_silently=False,
            )
        except Exception:
            # Email delivery is best-effort — a failure here must never roll back
            # or block a successfully placed order, but it should still be visible.
            logger.warning("Failed to send confirmation email for order %s", order.order_id, exc_info=True)
=======
                fail_silently=True
            )
        except Exception:
            pass # suppress mail exceptions in local environment
>>>>>>> 021ec105b8c9f93eefcccfac1742372db2cb8173


@method_decorator(login_required, name='dispatch')
class OrderSuccessView(View):
    """View to confirm successful purchase to the user."""
    template_name = 'orders/order_success.html'

    def get(self, request, order_id):
        order = get_object_or_404(Order, order_id=order_id, user=request.user)
        return render(request, self.template_name, {'order': order})


@method_decorator(login_required, name='dispatch')
class OrderHistoryView(View):
    """View to list all past orders for the authenticated customer."""
    template_name = 'orders/order_history.html'

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        return render(request, self.template_name, {'orders': orders})


@method_decorator(login_required, name='dispatch')
class OrderDetailView(View):
    """View to show details of a past order."""
    template_name = 'orders/order_detail.html'

    def get(self, request, order_id):
        order = get_object_or_404(Order, order_id=order_id, user=request.user)
        return render(request, self.template_name, {'order': order})
