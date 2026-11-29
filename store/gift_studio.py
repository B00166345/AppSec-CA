from decimal import Decimal

from django import forms
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .models import Product

BUNDLE_LIMIT = 6
CATALOG_LIMIT = 24
NOTE_TEMPLATES = {
    "birthday": {"label": "Birthday", "headline": "Happy birthday"},
    "thanks": {"label": "Thank you", "headline": "Thank you"},
    "celebrate": {"label": "Celebration", "headline": "Here’s to you"},
    "everyday": {"label": "Just because", "headline": "Thinking of you"},
}


class BudgetForm(forms.Form):
    budget = forms.DecimalField(
        required=False, min_value=0, max_value=Decimal("999999.99"), max_digits=8, decimal_places=2,
        label="Budget (€)", widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Any amount"}),
    )


class FinderForm(BudgetForm):
    category = forms.ChoiceField(
        required=False, choices=[("", "Any interest"), *Product.CATEGORIES], label="Their interest",
    )


class NoteForm(forms.Form):
    theme = forms.ChoiceField(
        choices=[(key, theme["label"]) for key, theme in NOTE_TEMPLATES.items()], label="Occasion",
    )
    recipient = forms.CharField(required=False, max_length=60, label="To")
    sender = forms.CharField(required=False, max_length=60, label="From")
    message = forms.CharField(
        required=False, max_length=300, label="Your message",
        widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Write a short message…"}),
    )


def available_products():
    return Product.objects.filter(stock__gt=0).alias(studio_price=Coalesce("sale_price", "price"))


def cents(price):
    return int(price * 100) if price is not None else ""


@require_safe
def index(request):
    return render(request, "store/gift_studio/index.html", {"categories": Product.CATEGORIES})


@require_safe
def finder(request):
    form = FinderForm(request.GET)
    products = available_products()
    if form.is_valid():
        if form.cleaned_data["budget"] is not None:
            products = products.filter(studio_price__lte=form.cleaned_data["budget"])
        if form.cleaned_data["category"]:
            products = products.filter(category=form.cleaned_data["category"])
    else:
        products = products.none()
    params = request.GET.copy()
    params.pop("page", None)
    page = Paginator(products.order_by("studio_price", "name", "pk"), 9).get_page(request.GET.get("page"))
    return render(request, "store/gift_studio/finder.html", {
        "form": form, "page": page, "filters": params.urlencode(),
    })


def selected_ids(request):
    ids = []
    for value in request.GET.getlist("items"):
        if value.isascii() and value.isdecimal() and len(value) <= 18:
            product_id = int(value)
            if product_id not in ids:
                ids.append(product_id)
                if len(ids) > BUNDLE_LIMIT:
                    break
    return ids


@require_safe
def bundle(request):
    form = BudgetForm(request.GET)
    budget = form.cleaned_data["budget"] if form.is_valid() else None
    ids = selected_ids(request)
    selected = available_products().in_bulk(ids[:BUNDLE_LIMIT])
    products = available_products().exclude(pk__in=selected)
    search = request.GET.get("q", "").strip()[:120]
    if search:
        products = products.filter(Q(name__icontains=search) | Q(description__icontains=search))
    candidates = list(products.order_by("name", "pk")[:CATALOG_LIMIT + 1])
    planned = [selected[pk] for pk in ids if pk in selected]
    choices = planned + candidates[:CATALOG_LIMIT]
    total = sum((product.current_price for product in planned), 0)
    remaining = budget - total if budget is not None else None
    return render(request, "store/gift_studio/bundle.html", {
        "form": form, "search": search,
        "choices": [
            {"product": product, "price_cents": cents(product.current_price), "selected": product.pk in selected}
            for product in choices
        ],
        "planned": planned, "total": total, "remaining": remaining, "limit": BUNDLE_LIMIT,
        "difference": abs(remaining) if remaining is not None else None,
        "more_matches": len(candidates) > CATALOG_LIMIT,
        "unavailable": len(selected) < len(ids[:BUNDLE_LIMIT]),
        "over_limit": len(ids) > BUNDLE_LIMIT,
    })


@require_http_methods(["GET", "HEAD", "POST"])
@never_cache
def note(request):
    form = NoteForm(request.POST if request.method == "POST" else None, initial={"theme": "birthday"})
    valid = request.method == "POST" and form.is_valid()
    values = form.cleaned_data if valid else {}
    theme = values.get("theme", "birthday")
    return render(request, "store/gift_studio/note.html", {
        "form": form, "theme": theme, "headline": NOTE_TEMPLATES[theme]["headline"],
        "values": values, "themes": NOTE_TEMPLATES,
    })
