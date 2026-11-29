from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Sum
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods, require_safe

from .community import published_posts, visible_threads
from .discovery import active_watches
from .forms import SupportMessageForm
from .models import ForumReply
from .views import _back_to_shop, _cart_items, _recent_products, _wishlist_products


def dashboard_data(request):
    user = request.user
    items, cart_total = _cart_items(request)
    orders = user.orders.order_by("-created_at", "-pk")
    tickets = user.tickets.filter(status="open")
    saved = visible_threads().filter(bookmarks__user=user).order_by("-bookmarks__created_at", "-pk")
    return {
        "order_count": orders.count(),
        "total_ordered": orders.aggregate(total=Sum("total"))["total"] or 0,
        "open_ticket_count": tickets.count(),
        "list_count": user.shopping_lists.count(),
        "active_watch_count": active_watches(user).count(),
        "cart_units": sum(item["qty"] for item in items),
        "cart_total": cart_total,
        "recent_orders": list(orders[:3]),
        "saved_products": _wishlist_products(request, limit=4),
        "open_tickets": list(tickets[:3]),
        "saved_threads": list(saved[:3]),
        "recent_products": _recent_products(request),
    }


@login_required
@require_safe
@never_cache
def dashboard(request):
    return render(request, "store/account_dashboard.html", dashboard_data(request))


@require_safe
@never_cache
def cart_preview(request):
    items, total = _cart_items(request)
    return render(request, "store/partials/cart_preview.html", {"items": items, "total": total})


class TicketClosed(Exception):
    pass


def add_ticket_reply(ticket, user, body):
    with transaction.atomic():
        open_ticket = user.tickets.filter(pk=ticket.pk, status="open")
        if not open_ticket.update(status=F("status")):
            raise TicketClosed
        return ticket.replies.create(author=user, body=body)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def ticket_detail(request, pk):
    ticket = get_object_or_404(request.user.tickets, pk=pk)
    form = SupportMessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            add_ticket_reply(ticket, request.user, form.cleaned_data["body"])
        except TicketClosed:
            messages.info(request, "Reopen the ticket to send another message.")
        else:
            messages.success(request, "Message added to your ticket.")
        return redirect("ticket_detail", pk=pk)
    return render(request, "store/ticket_detail.html", {
        "ticket": ticket, "replies": ticket.replies.select_related("author"), "form": form,
    })


@login_required
@require_POST
def ticket_status(request, pk):
    ticket = get_object_or_404(request.user.tickets, pk=pk)
    status = request.POST.get("status")
    if status in ("open", "closed") and status != ticket.status:
        request.user.tickets.filter(pk=pk).update(status=status)
        messages.info(request, "Ticket reopened." if status == "open" else "Ticket closed.")
    return redirect("ticket_detail", pk=pk)


def helpful_target(kind, identifier):
    if kind == "article":
        return get_object_or_404(published_posts(), slug=identifier)
    if kind == "reply" and identifier.isascii() and identifier.isdecimal() and len(identifier) <= 18:
        return get_object_or_404(ForumReply, pk=int(identifier), hidden=False, thread__hidden=False)
    raise Http404


def helpful_state(target, user, marked=None):
    if marked is True:
        target.helpful_votes.get_or_create(user=user)
    elif marked is False:
        target.helpful_votes.filter(user=user).delete()
    else:
        marked = user.is_authenticated and target.helpful_votes.filter(user=user).exists()
    return {"marked": marked, "count": target.helpful_votes.count()}


@login_required
@require_POST
def helpful(request, kind, identifier):
    target = helpful_target(kind, identifier)
    marked = request.POST.get("intent") == "mark"
    result = helpful_state(target, request.user, marked=marked)
    if request.headers.get("X-Mango-Fragment") == "helpful":
        return JsonResponse(result)
    messages.success(request, "Marked as helpful." if marked else "Helpful vote removed.")
    return _back_to_shop(request)
