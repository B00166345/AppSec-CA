from collections import Counter
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Avg, Case, Count, F, IntegerField, Q, Value, When
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods, require_safe

from .forms import ProductWatchForm, ShoppingListForm
from .models import Product, ShoppingList, ShoppingListItem
from .views import _back_to_shop, _recent_products, _wishlist_products


def account_lists(user):
    return user.shopping_lists.annotate(item_count=Count("entries")).order_by("-created_at", "-pk")


def collection_entries(collection):
    return collection.entries.select_related("product")


class DuplicateList(Exception):
    pass


def save_collection(form, user):
    collection = form.save(commit=False)
    collection.user = user
    try:
        with transaction.atomic():
            if collection.pk:
                collection.save(update_fields=["name", "description"])
            else:
                collection.save()
    except IntegrityError:
        if user.shopping_lists.filter(name=collection.name).exclude(pk=collection.pk).exists():
            raise DuplicateList
        raise
    return collection


def set_collection_sharing(collection, enabled):
    entries = ShoppingList.objects.filter(pk=collection.pk)
    if enabled:
        entries.filter(share_token__isnull=True).update(share_token=uuid4())
    else:
        entries.update(share_token=None)
    collection.refresh_from_db(fields=["share_token"])


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@never_cache
def collections(request):
    form = ShoppingListForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            collection = save_collection(form, request.user)
        except DuplicateList:
            form.add_error("name", "You already have a shopping list with this name.")
        else:
            messages.success(request, "Shopping list created.")
            return redirect("shopping_list", pk=collection.pk)
    page = Paginator(account_lists(request.user), 12).get_page(request.GET.get("page"))
    return render(request, "store/discovery/lists.html", {"page": page, "form": form})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@never_cache
def collection_detail(request, pk):
    collection = get_object_or_404(request.user.shopping_lists, pk=pk)
    form = ShoppingListForm(request.POST if request.method == "POST" else None, instance=collection)
    if request.method == "POST" and form.is_valid():
        try:
            save_collection(form, request.user)
        except DuplicateList:
            form.add_error("name", "You already have a shopping list with this name.")
        else:
            messages.success(request, "Shopping list updated.")
            return redirect("shopping_list", pk=pk)
    return render(request, "store/discovery/list_detail.html", {
        "collection": collection, "form": form,
        "page": Paginator(collection_entries(collection), 12).get_page(request.GET.get("page")),
    })


@login_required
@require_POST
def collection_add(request, product_id):
    key = request.POST.get("list_id", "")
    if not key.isascii() or not key.isdecimal() or len(key) > 18:
        raise Http404
    collection = get_object_or_404(request.user.shopping_lists, pk=int(key))
    product = get_object_or_404(Product, pk=product_id)
    _, created = collection.entries.get_or_create(product=product)
    if created:
        messages.success(request, f"{product.name} added to {collection.name}.")
    else:
        messages.info(request, f"{product.name} is already on {collection.name}.")
    return _back_to_shop(request)


@login_required
@require_POST
def collection_remove(request, pk, product_id):
    collection = get_object_or_404(request.user.shopping_lists, pk=pk)
    collection.entries.filter(product_id=product_id).delete()
    messages.info(request, "Product removed from this shopping list.")
    return redirect("shopping_list", pk=pk)


@login_required
@require_POST
def collection_import(request, pk):
    collection = get_object_or_404(request.user.shopping_lists, pk=pk)
    ShoppingListItem.objects.bulk_create([
        ShoppingListItem(collection=collection, product=product) for product in _wishlist_products(request)
    ], ignore_conflicts=True)
    messages.success(request, "Wishlist products copied to your shopping list.")
    return redirect("shopping_list", pk=pk)


@login_required
@require_POST
def collection_share(request, pk):
    collection = get_object_or_404(request.user.shopping_lists, pk=pk)
    enabled = request.POST.get("intent") == "enable"
    set_collection_sharing(collection, enabled)
    messages.success(request, "Share link enabled." if enabled else "Share link turned off.")
    return redirect("shopping_list", pk=pk)


@require_safe
@never_cache
def collections_shared(request, token):
    collection = get_object_or_404(ShoppingList, share_token=token)
    response = render(request, "store/discovery/shared.html", {
        "collection": collection,
        "page": Paginator(collection_entries(collection), 12).get_page(request.GET.get("page")),
    })
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


def product_watches(user):
    return user.product_watches.select_related("product")


def active_watches(user):
    return product_watches(user).alias(live_price=Coalesce("product__sale_price", "product__price")).filter(
        Q(watch_price=True, live_price__lt=F("reference_price")) |
        Q(watch_stock=True, awaiting_restock=True, product__stock__gt=0)
    )


def configure_watch(user, product, options):
    watch, created = user.product_watches.get_or_create(product=product, defaults={
        **options, "reference_price": product.current_price, "awaiting_restock": product.stock == 0,
    })
    if not created:
        fields = ["watch_price", "watch_stock"]
        if options["watch_price"] and not watch.watch_price:
            watch.reference_price = product.current_price
            fields.append("reference_price")
        if options["watch_stock"] and not watch.watch_stock:
            watch.awaiting_restock = product.stock == 0
            fields.append("awaiting_restock")
        watch.watch_price = options["watch_price"]
        watch.watch_stock = options["watch_stock"]
        watch.save(update_fields=fields)
    return watch


def acknowledge_watch(watch):
    fields = []
    if watch.price_dropped:
        watch.reference_price = watch.product.current_price
        fields.append("reference_price")
    if watch.restocked:
        watch.awaiting_restock = False
        fields.append("awaiting_restock")
    if fields:
        watch.save(update_fields=fields)


@login_required
@require_safe
@never_cache
def watches(request):
    mode = request.GET.get("show", "")
    rows = active_watches(request.user) if mode == "active" else product_watches(request.user)
    return render(request, "store/discovery/watches.html", {
        "page": Paginator(rows, 12).get_page(request.GET.get("page")),
        "active_count": active_watches(request.user).count(), "active_only": mode == "active",
    })


@login_required
@require_POST
def watch_configure(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    form = ProductWatchForm(request.POST)
    if form.is_valid():
        configure_watch(request.user, product, form.cleaned_data)
        messages.success(request, f"Alert preferences saved for {product.name}.")
    else:
        messages.error(request, "Choose at least one type of alert.")
    return _back_to_shop(request)


@login_required
@require_POST
def watch_action(request, pk):
    watch = get_object_or_404(product_watches(request.user), pk=pk)
    if request.POST.get("intent") == "remove":
        watch.delete()
        messages.info(request, "Product watch removed.")
    else:
        acknowledge_watch(watch)
        messages.info(request, "Alert marked as seen.")
    return redirect("product_watches")


def discovery_data(request):
    recent = _recent_products(request)
    saved = _wishlist_products(request, limit=8)
    interest = Counter(product.category for product in recent + saved)
    excluded = {product.pk for product in recent + saved}
    available = Product.objects.filter(stock__gt=0)
    candidates = available.exclude(pk__in=excluded)
    if interest:
        score = Case(*[When(category=category, then=Value(count)) for category, count in interest.items()],
                     default=Value(0), output_field=IntegerField())
        candidates = candidates.annotate(interest=score).order_by("-interest", "-created_at", "-pk")
    else:
        candidates = candidates.order_by("-created_at", "-pk")
    popular = available.annotate(num_reviews=Count("reviews"), avg_rating=Avg("reviews__rating")).filter(
        num_reviews__gt=0,
    ).order_by("-num_reviews", "-avg_rating", "name", "pk")[:6]
    deals = available.filter(sale_price__lt=F("price")).order_by("-created_at", "-pk")[:6]
    category_counts = {
        row["category"]: row["total"]
        for row in available.values("category").annotate(total=Count("pk")).order_by()
    }
    return {
        "categories": [
            {"key": key, "name": name, "available": category_counts[key]}
            for key, name in Product.CATEGORIES if key in category_counts
        ],
        "recommended": list(candidates[:6]),
        "popular": list(popular),
        "deals": list(deals),
        "recent": recent,
        "personalized": bool(interest),
    }


@require_safe
@never_cache
def discover(request):
    return render(request, "store/discovery/index.html", discovery_data(request))
