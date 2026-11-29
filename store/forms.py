from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import ForumThread, Review, ShoppingList, Ticket


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["subject", "message"]
        widgets = {
            "subject": forms.TextInput(attrs={"placeholder": "What do you need help with?"}),
            "message": forms.Textarea(attrs={"rows": 5, "placeholder": "Describe your issue..."}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {
            "rating": forms.Select(choices=[(i, "★" * i) for i in range(1, 6)]),
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Share your thoughts (optional)..."}),
        }



class PriceFilterForm(forms.Form):
    min_price = forms.DecimalField(
        label="Min price (€)", required=False, min_value=0, max_digits=8, decimal_places=2,
        widget=forms.NumberInput(attrs={"form": "shop-search", "placeholder": "0.00"}),
    )
    max_price = forms.DecimalField(
        label="Max price (€)", required=False, min_value=0, max_digits=8, decimal_places=2,
        widget=forms.NumberInput(attrs={"form": "shop-search", "placeholder": "Any"}),
    )

    def clean(self):
        data = super().clean()
        minimum, maximum = data.get("min_price"), data.get("max_price")
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error("max_price", "Maximum price must be at least the minimum price.")
        return data



class ThreadForm(forms.ModelForm):
    body = forms.CharField(label="Your post", max_length=8000, widget=forms.Textarea(attrs={"rows": 7}))

    class Meta:
        model = ForumThread
        fields = ["topic", "title", "body"]


class ReplyForm(forms.Form):
    body = forms.CharField(label="Your reply", max_length=6000, widget=forms.Textarea(attrs={"rows": 4}))



class SupportMessageForm(forms.Form):
    body = forms.CharField(label="Your message", max_length=6000, widget=forms.Textarea(attrs={"rows": 4}))



class ShoppingListForm(forms.ModelForm):
    class Meta:
        model = ShoppingList
        fields = ["name", "description"]


class ProductWatchForm(forms.Form):
    watch_price = forms.BooleanField(required=False, label="Price drops")
    watch_stock = forms.BooleanField(required=False, label="Back in stock")

    def clean(self):
        data = super().clean()
        if not data.get("watch_price") and not data.get("watch_stock"):
            raise forms.ValidationError("Choose at least one type of alert.")
        return data
