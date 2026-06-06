"""
Products app — forms.py
Review form for submitting and editing product reviews.
"""

from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):
    """Form for creating and editing product reviews."""
    rating = forms.ChoiceField(
        choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)],
        widget=forms.RadioSelect(attrs={'class': 'rating-radio'}),
        label='Your Rating',
    )
    comment = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Share your experience with this product…',
            'id': 'review-comment',
        }),
        label='Your Review',
    )

    class Meta:
        model  = Review
        fields = ['rating', 'comment']
