from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProfileForm, RegisterForm, TicketForm
from .models import Product


def home(request):
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    products = Product.objects.all()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        products = products.filter(category=category)
    return render(request, "store/home.html", {
        "products": products,
        "query": query,
        "category": category,
        "categories": Product.CATEGORIES,
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "store/product_detail.html", {"product": product})


# ---------- Cart (session-based) ----------

def _cart(request):
    return request.session.setdefault("cart", {})


def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = _cart(request)
    key = str(product.pk)
    cart[key] = cart.get(key, 0) + 1
    request.session.modified = True
    messages.success(request, f"{product.name} added to your cart.")
    return redirect(request.META.get("HTTP_REFERER", "home"))


def cart_remove(request, pk):
    cart = _cart(request)
    cart.pop(str(pk), None)
    request.session.modified = True
    return redirect("cart")


def cart_view(request):
    cart = _cart(request)
    items, total = [], 0
    for pk, qty in cart.items():
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            continue
        subtotal = product.price * qty
        total += subtotal
        items.append({"product": product, "qty": qty, "subtotal": subtotal})
    return render(request, "store/cart.html", {"items": items, "total": total})


def checkout(request):
    request.session["cart"] = {}
    messages.success(request, "🎉 Order placed! Thank you for shopping with us.")
    return redirect("home")


# ---------- Auth & profile ----------

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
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
    return render(request, "store/profile.html", {"form": form})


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
