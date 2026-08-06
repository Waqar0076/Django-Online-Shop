"""
Accounts app — views.py
Handles user registration, login, logout, and profile.
"""

from decimal import Decimal

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.views import View
from django.utils.decorators import method_decorator

from .forms import UserRegistrationForm, CustomLoginForm
from orders.models import Order


class RegisterView(View):
    """Handle user registration via GET (form display) and POST (form submit)."""
    template_name = 'accounts/register.html'

    def get(self, request):
        # Redirect already-authenticated users
        if request.user.is_authenticated:
            return redirect('products:home')
        form = UserRegistrationForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to ShopVista, {user.username}! Your account has been created.')
            return redirect('products:home')
        messages.error(request, 'Please fix the errors below.')
        return render(request, self.template_name, {'form': form})


class LoginView(View):
    """Handle user login."""
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('products:home')
        form = CustomLoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            # Redirect to 'next' param or home
            next_url = request.GET.get('next', 'products:home')
            return redirect(next_url)
        messages.error(request, 'Invalid username or password.')
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    """Handle user logout via POST only (CSRF protected)."""
    def post(self, request):
        logout(request)
        messages.info(request, 'You have been logged out successfully.')
        return redirect('products:home')


@method_decorator(login_required, name='dispatch')
class ProfileView(View):
    """Display user profile and order statistics."""
    template_name = 'accounts/profile.html'

    def get(self, request):
        # Fetch user's order count and total spend
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        total_orders = orders.count()
        total_spent = orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        context = {
            'orders': orders[:5],          # last 5 orders on profile
            'total_orders': total_orders,
            'total_spent': total_spent,
        }
        return render(request, self.template_name, context)
