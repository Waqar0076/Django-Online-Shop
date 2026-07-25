from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('payment/', views.PaymentView.as_view(), name='payment'),
    path('success/<uuid:order_id>/', views.OrderSuccessView.as_view(), name='order_success'),
    path('history/', views.OrderHistoryView.as_view(), name='order_history'),
    path('detail/<uuid:order_id>/', views.OrderDetailView.as_view(), name='order_detail'),
]
