import re
from django import forms
from .models import Order

class OrderCreateForm(forms.ModelForm):
    """
    Form to collect shipping details from the user during checkout.
    Uses Bootstrap styling.
    """
    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'email', 'address', 'city', 'postal_code', 'country']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Jane'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Doe'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'jane.doe@example.com'}),
            'address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '123 Main St, Apt 4B'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'New York'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10001'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'United States'}),
        }


class PaymentForm(forms.Form):
    """
    Collects card details for the demo payment step.
    This is a mock form only: no gateway is called and no card data is
    ever persisted — validated input is discarded once the order is placed.
    """
    card_name = forms.CharField(
        label='Name on Card',
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Jane Doe', 'autocomplete': 'cc-name'})
    )
    card_number = forms.CharField(
        label='Card Number',
        max_length=19,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '4242 4242 4242 4242', 'autocomplete': 'cc-number', 'inputmode': 'numeric'})
    )
    expiry = forms.CharField(
        label='Expiry (MM/YY)',
        max_length=5,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MM/YY', 'autocomplete': 'cc-exp'})
    )
    cvv = forms.CharField(
        label='CVV',
        max_length=4,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '123', 'autocomplete': 'cc-csc'})
    )

    def clean_card_number(self):
        digits = re.sub(r'\D', '', self.cleaned_data['card_number'])
        if not (13 <= len(digits) <= 19):
            raise forms.ValidationError("Enter a valid card number.")
        return digits

    def clean_expiry(self):
        value = self.cleaned_data['expiry'].strip()
        if not re.match(r'^(0[1-9]|1[0-2])/\d{2}$', value):
            raise forms.ValidationError("Enter expiry as MM/YY.")
        return value

    def clean_cvv(self):
        value = self.cleaned_data['cvv'].strip()
        if not re.match(r'^\d{3,4}$', value):
            raise forms.ValidationError("Enter a valid CVV.")
        return value
