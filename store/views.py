from datetime import timedelta
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Q
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe
from django.views.decorators.vary import vary_on_headers

from .forms import PriceFilterForm, ProfileForm, RegisterForm, ReviewForm, TicketForm
from .models import Order, OrderItem, Product, ProductWatch, Review, WishlistItem

SORTS = {
    "newest": ("-created_at", "Newest"),
    "price-asc": ("display_price", "Price: low to high"),
    "price-desc": ("-display_price", "Price: high to low"),
    "name": ("name", "Name: A to Z"),
}
RECENT_LIMIT = 4
COMPARE_LIMIT = 3
GUEST_RECEIPT_LIMIT = 10


def _recent_products(request, exclude=None):
    ids = [pk for pk in request.session.get("recent_products", []) if pk != exclude]
    products = Product.objects.in_bulk(ids)
    return [products[pk] for pk in ids if pk in products][:RECENT_LIMIT]


def catalog_products(query, category, sort, in_stock, on_sale, price_filter):
    products = Product.objects.alias(display_price=Coalesce("sale_price", "price"))
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        products = products.filter(category=category)
    if in_stock:
        products = products.filter(stock__gt=0)
    if on_sale:
        products = products.filter(sale_price__lt=F("price"))
    if price_filter.is_valid():
        minimum = price_filter.cleaned_data["min_price"]
        maximum = price_filter.cleaned_data["max_price"]
        if minimum is not None:
            products = products.filter(display_price__gte=minimum)
        if maximum is not None:
            products = products.filter(display_price__lte=maximum)
    return products.order_by(SORTS[sort][0], "pk")


@vary_on_headers("X-Mango-Fragment")
def home(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    sort = request.GET.get("sort", "newest")
    if sort not in SORTS:
        sort = "newest"
    in_stock = request.GET.get("in_stock") == "1"
    on_sale = request.GET.get("on_sale") == "1"
    price_filter = PriceFilterForm(request.GET)

    products = catalog_products(query, category, sort, in_stock, on_sale, price_filter)
    page = Paginator(products, 8).get_page(request.GET.get("page"))

    filters = request.GET.copy()
    filters.pop("page", None)

    def catalog_url(**changes):
        params = filters.copy()
        for name, value in changes.items():
            if value is None:
                params.pop(name, None)
            else:
                params[name] = value
        query_string = params.urlencode()
        return reverse("home") + ("?" + query_string if query_string else "")

    template = (
        "store/partials/catalog_results.html"
        if request.headers.get("X-Mango-Fragment") == "catalog"
        else "store/home.html"
    )
    return render(request, template, {
        "page": page, "query": query, "category": category, "sort": sort,
        "sort_options": [(value, option[1]) for value, option in SORTS.items()],
        "in_stock": in_stock, "on_sale": on_sale, "price_filter": price_filter,
        "latest_guest_receipt": next(iter(request.session.get("guest_receipts", [])), None),
        "all_categories_url": catalog_url(category=None),
        "categories": [(value, label, catalog_url(category=value)) for value, label in Product.CATEGORIES],
        "previous_page_url": catalog_url(page=page.previous_page_number()) if page.has_previous() else "",
        "next_page_url": catalog_url(page=page.next_page_number()) if page.has_next() else "",
        "deals": Product.objects.filter(sale_price__lt=F("price"), stock__gt=0).order_by("-created_at")[:4],
        "recent_products": _recent_products(request),
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    reviews = product.reviews.select_related("user")
    user_review, form = None, None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        form = ReviewForm(request.POST if request.method == "POST" else None, instance=user_review)
        if request.method == "POST" and form.is_valid():
            Review.objects.update_or_create(product=product, user=request.user, defaults=form.cleaned_data)
            messages.success(request, "Thanks for your review!")
            return redirect("product_detail", pk=pk)

    if request.method == "GET":
        previous = request.session.get("recent_products", [])
        recent = [pk, *(item for item in previous if item != pk)][:RECENT_LIMIT + 1]
        if recent != previous:
            request.session["recent_products"] = recent
    shopping_lists = request.user.shopping_lists.all() if request.user.is_authenticated else ()
    product_watch = request.user.product_watches.filter(product=product).first() if request.user.is_authenticated else None
    return render(request, "store/product_detail.html", {
        "shopping_lists": shopping_lists, "product_watch": product_watch,
        "product": product, "reviews": reviews, "form": form, "user_review": user_review,
        "related": Product.objects.filter(category=product.category).exclude(pk=pk).order_by("-stock", "name")[:4],
        "recent_products": _recent_products(request, exclude=pk),
    })


@require_safe
def product_quick_view(request, pk):
    product = get_object_or_404(
        Product.objects.annotate(rating=Avg("reviews__rating"), review_count=Count("reviews")),
        pk=pk,
    )
    next_url = request.GET.get("next") or reverse("product_detail", args=[pk])
    return render(request, "store/partials/quick_view.html", {"product": product, "next_url": next_url})


def comparison(request):
    ids = request.session.get("compare_ids", [])
    products = Product.objects.annotate(rating=Avg("reviews__rating"), review_count=Count("reviews")).in_bulk(ids)
    return render(request, "store/compare.html", {
        "products": [products[pk] for pk in ids if pk in products],
        "limit": COMPARE_LIMIT,
    })


@require_POST
def compare_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    ids = request.session.get("compare_ids", [])
    existing = set(Product.objects.filter(pk__in=ids).values_list("pk", flat=True))
    ids = [item for item in ids if item in existing]
    if request.POST.get("intent") == "remove":
        request.session["compare_ids"] = [item for item in ids if item != pk]
        messages.info(request, f"{product.name} removed from comparison.")
    elif pk not in ids:
        if len(ids) >= COMPARE_LIMIT:
            messages.warning(request, f"You can compare up to {COMPARE_LIMIT} products. Remove one to add another.")
        else:
            request.session["compare_ids"] = [*ids, pk]
            messages.success(request, f"{product.name} added to comparison.")
    return _back_to_shop(request)


@require_POST
def compare_clear(request):
    request.session.pop("compare_ids", None)
    return redirect("compare")


def _back_to_shop(request):
    destination = request.POST.get("next", "")
    if destination.startswith("/") and url_has_allowed_host_and_scheme(
        destination, allowed_hosts=set(), require_https=request.is_secure()
    ):
        return redirect(destination)
    return redirect("home")


def _save_cart(request, cart):
    request.session["cart"] = cart
    request.session.pop("checkout_key", None)


def _cart_items(request):
    cart = request.session.get("cart", {})
    products = Product.objects.in_bulk(cart)
    items, total = [], 0
    for pk, qty in cart.items():
        product = products.get(int(pk))
        if product is None:
            continue
        subtotal = product.current_price * qty
        total += subtotal
        items.append({"product": product, "qty": qty, "subtotal": subtotal})
    return items, total


@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get("cart", {})
    key = str(pk)
    added = cart.get(key, 0) < product.stock
    if added:
        cart[key] = cart.get(key, 0) + 1
        _save_cart(request, cart)
        message = f"{product.name} added to your cart."
    else:
        message = f"Only {product.stock} available for {product.name}."
    if request.headers.get("X-Mango-Fragment") == "cart-add":
        return JsonResponse({
            "message": message, "count": sum(cart.values()),
        }, status=200 if added else 409)
    (messages.success if added else messages.error)(request, message)
    return _back_to_shop(request)


@require_POST
def cart_remove(request, pk):
    cart = request.session.get("cart", {})
    if cart.pop(str(pk), None) is not None:
        _save_cart(request, cart)
        messages.info(request, "Item removed from your cart.")
    return redirect("cart")


@require_POST
def cart_quantity(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get("cart", {})
    key = str(pk)
    if key not in cart:
        return redirect("cart")
    try:
        quantity = int(request.POST.get("quantity", ""))
    except ValueError:
        quantity = 0
    if not 1 <= quantity <= product.stock:
        messages.error(request, f"Choose a quantity between 1 and {product.stock}." if product.stock else
                       f"{product.name} is out of stock. Remove it to continue.")
    elif quantity != cart[key]:
        cart[key] = quantity
        _save_cart(request, cart)
        messages.success(request, "Cart quantity updated.")
    return redirect("cart")


def cart_view(request):
    items, total = _cart_items(request)
    checkout_key = request.session.get("checkout_key")
    if items and not checkout_key:
        checkout_key = str(uuid4())
        request.session["checkout_key"] = checkout_key
    return render(request, "store/cart.html", {
        "items": items, "total": total, "checkout_key": checkout_key,
        "checkout_ready": all(item["qty"] <= item["product"].stock for item in items),
        "saved_products": _wishlist_products(request, limit=4),
    })


class StockChanged(Exception):
    pass


@require_POST
def checkout(request):
    checkout_key = request.POST.get("checkout_key", "")
    if not checkout_key or checkout_key != request.session.get("checkout_key"):
        return redirect("cart")
    items, total = _cart_items(request)
    if not items:
        return redirect("cart")
    user = request.user if request.user.is_authenticated else None

    try:
        with transaction.atomic():
            order = Order.objects.create(user=user, total=total, checkout_key=checkout_key)
            order_items = []
            for item in sorted(items, key=lambda item: item["product"].pk):
                product = item["product"]
                quantity = item["qty"]
                updated = Product.objects.filter(pk=product.pk, stock__gte=quantity).update(stock=F("stock") - quantity)
                if not updated:
                    raise StockChanged(product.name)
                ProductWatch.record_stockout(product.pk)
                order_items.append(OrderItem(
                    order=order, product=product, product_name=product.name, emoji=product.emoji,
                    price=product.current_price, quantity=quantity,
                ))
            OrderItem.objects.bulk_create(order_items)
    except StockChanged as error:
        messages.error(request, f"There is no longer enough stock for {error}. Update your cart to continue.")
        return redirect("cart")
    except IntegrityError:
        order = Order.objects.filter(checkout_key=checkout_key, user=user).first()
        if order is None:
            raise
    _save_cart(request, {})
    messages.success(request, f"Order #{order.pk} placed. Thank you for shopping with us!")
    if user is None:
        history = request.session.get("guest_receipts", [])
        request.session["guest_receipts"] = [
            order.pk, *(pk for pk in history if pk != order.pk)
        ][:GUEST_RECEIPT_LIMIT]
    return redirect("orders" if user else "home")


def _claim_wishlist(request):
    ids = request.session.get("wishlist", [])
    if ids:
        WishlistItem.objects.bulk_create(
            [WishlistItem(user=request.user, product=product) for product in Product.objects.filter(pk__in=ids)],
            ignore_conflicts=True,
        )
        request.session.pop("wishlist")


class ShopLoginView(LoginView):
    def form_valid(self, form):
        response = super().form_valid(form)
        _claim_wishlist(self.request)
        return response


def _update_wishlist(request, product, saved):
    pk = product.pk
    if request.user.is_authenticated:
        entries = request.user.wishlist_items
        if saved:
            entries.get_or_create(product=product)
        else:
            entries.filter(product=product).delete()
        count = entries.count()
    else:
        ids = [item for item in request.session.get("wishlist", []) if item != pk]
        if saved:
            ids.insert(0, pk)
        valid_ids = set(Product.objects.filter(pk__in=ids).values_list("pk", flat=True)) if ids else set()
        ids = [item for item in ids if item in valid_ids]
        request.session["wishlist"] = ids
        count = len(ids)
    return count


@require_POST
def wishlist_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)
    saved = request.POST.get("intent") != "remove"
    count = _update_wishlist(request, product, saved)
    message = f"{product.name} {'saved to your wishlist' if saved else 'removed from your wishlist'}."
    if request.headers.get("X-Mango-Fragment") == "wishlist":
        return JsonResponse({"saved": saved, "count": count, "message": message})
    messages.info(request, message)
    return _back_to_shop(request)


def _wishlist_products(request, limit=None):
    if request.user.is_authenticated:
        entries = request.user.wishlist_items.select_related("product")[:limit]
        return [entry.product for entry in entries]
    ids = request.session.get("wishlist", [])
    matches = Product.objects.in_bulk(ids)
    return [matches[pk] for pk in ids if pk in matches][:limit]


def wishlist_products(request):
    products = _wishlist_products(request)
    query = request.GET.get("q", "").strip()[:120]
    sort = request.GET.get("sort", "recent")
    in_stock = request.GET.get("in_stock") == "1"
    if query:
        products = [product for product in products if query.casefold() in product.name.casefold()]
    if in_stock:
        products = [product for product in products if product.stock > 0]
    if sort == "price-asc":
        products.sort(key=lambda product: (product.current_price, product.pk))
    elif sort == "name":
        products.sort(key=lambda product: (product.name.casefold(), product.pk))
    return products


def wishlist_view(request):
    return render(request, "store/wishlist.html", {
        "products": wishlist_products(request), "saved_query": request.GET.get("q", "").strip()[:120],
        "saved_sort": request.GET.get("sort", "recent"), "saved_in_stock": request.GET.get("in_stock") == "1",
    })


@require_POST
def cart_save_for_later(request, pk):
    cart = request.session.get("cart", {})
    if str(pk) not in cart:
        return redirect("cart")
    product = get_object_or_404(Product, pk=pk)
    _update_wishlist(request, product, saved=True)
    cart.pop(str(pk))
    _save_cart(request, cart)
    messages.success(request, f"{product.name} moved to your wishlist.")
    return redirect("cart")


def receipt_orders(request):
    access = Q(pk__in=request.session.get("guest_receipts", []), user__isnull=True)
    if request.user.is_authenticated:
        access |= Q(user=request.user)
    return Order.objects.filter(access).prefetch_related("items")


@require_safe
@never_cache
def order_receipt(request, pk):
    order = get_object_or_404(receipt_orders(request), pk=pk)
    return render(request, "store/receipt.html", {"order": order})


ORDER_PERIODS = (("30", "Last 30 days"), ("90", "Last 90 days"), ("365", "Last year"))


def filtered_orders(request):
    orders = request.user.orders.order_by("-created_at", "-pk")
    query = request.GET.get("q", "").strip()[:120]
    period = request.GET.get("period", "")
    if query:
        matching = Q(items__product_name__icontains=query)
        order_number = query.removeprefix("#")
        if order_number.isascii() and order_number.isdecimal() and len(order_number) <= 18:
            matching |= Q(pk=int(order_number))
        orders = orders.filter(matching).distinct()
    if period in dict(ORDER_PERIODS):
        orders = orders.filter(created_at__gte=timezone.now() - timedelta(days=int(period)))
    return orders


@login_required
def orders(request):
    user_orders = filtered_orders(request).prefetch_related("items")
    page = Paginator(user_orders, 10).get_page(request.GET.get("page"))
    return render(request, "store/orders.html", {
        "page": page, "order_query": request.GET.get("q", "").strip()[:120],
        "period": request.GET.get("period", ""), "periods": ORDER_PERIODS,
    })


@login_required
@require_POST
def reorder(request, pk):
    order = get_object_or_404(request.user.orders, pk=pk)
    cart = request.session.get("cart", {})
    added, skipped = 0, 0
    for item in order.items.select_related("product"):
        product = item.product
        if product is None:
            skipped += item.quantity
            continue
        key = str(product.pk)
        current = cart.get(key, 0)
        quantity = min(item.quantity, max(0, product.stock - current))
        if quantity:
            cart[key] = current + quantity
            added += quantity
        skipped += item.quantity - quantity
    if added:
        _save_cart(request, cart)
        messages.success(request, f"Added {added} {'item' if added == 1 else 'items'} from order #{order.pk} to your cart.")
    if skipped:
        messages.warning(request, f"{skipped} {'unit could' if skipped == 1 else 'units could'} not be added due to availability.")
    return redirect("cart" if added else "orders")


# ---------- Auth & profile ----------

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            _claim_wishlist(request)
            messages.success(request, f"Welcome, {user.username}! Your account is ready.")
            return redirect("home")
    else:
        form = RegisterForm()
    return render(request, "store/register.html", {"form": form})


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)
    stats = {
        "orders": request.user.orders.count(),
        "tickets": request.user.tickets.count(),
        "reviews": Review.objects.filter(user=request.user).count(),
    }
    return render(request, "store/profile.html", {"form": form, "stats": stats})


# ---------- Support tickets ----------

@login_required
def tickets(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.user = request.user
            ticket.save()
            messages.success(request, "Ticket submitted — we'll get back to you soon!")
            return redirect("tickets")
    else:
        form = TicketForm()
    return render(request, "store/tickets.html", {
        "form": form,
        "tickets": request.user.tickets.all(),
    })


@require_safe
def api_guide(request):
    return render(request, "store/community/api.html")
