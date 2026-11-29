import json
from functools import wraps

from django.contrib.auth import get_user_model
from django.core.exceptions import RequestDataTooBig
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views import csrf
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie

from .community import (
    ThreadClosed, published_posts, save_reply, search_term, set_bookmarked, visible_replies, visible_threads,
)
from .discovery import (
    DuplicateList, account_lists, acknowledge_watch, active_watches, collection_entries, configure_watch,
    discovery_data, product_watches, save_collection, set_collection_sharing,
)
from .experience import TicketClosed, add_ticket_reply, dashboard_data, helpful_state, helpful_target
from .forms import PriceFilterForm, ProductWatchForm, ProfileForm, ReplyForm, ReviewForm, ShoppingListForm, SupportMessageForm, ThreadForm, TicketForm
from .models import BlogPost, ForumReply, ForumThread, Order, Product, Review, ShoppingList, Ticket
from .views import (
    SORTS, _cart_items, _recent_products, _update_wishlist, catalog_products, filtered_orders, receipt_orders, wishlist_products,
)


class APIError(Exception):
    def __init__(self, status, message, fields=None):
        self.status, self.message, self.fields = status, message, fields


def error_response(error):
    data = {"error": error.message}
    if error.fields:
        data["fields"] = error.fields
    return JsonResponse(data, status=error.status)


def csrf_failure(request, reason=""):
    if request.path_info.startswith("/api/v1/"):
        return error_response(APIError(403, "A matching CSRF cookie and X-CSRFToken header are required."))
    return csrf.csrf_failure(request, reason=reason)


def endpoint(*methods, account=False):
    allowed = tuple(dict.fromkeys(("GET", "HEAD", *methods)))

    def decorate(view):
        @never_cache
        @wraps(view)
        def serve(request, *args, **kwargs):
            if request.method not in allowed:
                response = error_response(APIError(405, "Method not allowed."))
                response["Allow"] = ", ".join(allowed)
                return response
            try:
                if account:
                    require_user(request)
                data = view(request, *args, **kwargs)
                return data if isinstance(data, JsonResponse) else JsonResponse(data)
            except Http404:
                return error_response(APIError(404, "Resource not found."))
            except APIError as error:
                return error_response(error)
        return serve
    return decorate


def require_user(request):
    if not request.user.is_authenticated:
        raise APIError(401, "Sign in to access this resource.")


def payload(request, *, text_fields=()):
    if request.content_type != "application/json":
        raise APIError(415, "Send JSON with Content-Type: application/json.")
    try:
        body = request.body
        if len(body) > 16_384:
            raise APIError(413, "JSON request exceeds 16 KB.")
        data = json.loads(body)
    except RequestDataTooBig:
        raise APIError(413, "JSON request exceeds 16 KB.")
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise APIError(400, "Request contains invalid JSON.")
    if not isinstance(data, dict):
        raise APIError(400, "Send a JSON object.")
    for field in text_fields:
        if field in data and not isinstance(data[field], str):
            raise APIError(400, f"{field} must be a JSON string.")
    return data


def validate(form):
    if not form.is_valid():
        raise APIError(400, "Check the submitted fields.", form.errors.get_json_data())
    return form


def field_boolean(data, name):
    value = data.get(name)
    if type(value) is not bool:
        raise APIError(400, f"{name} must be a JSON boolean.")
    return value


def product_id(data):
    value = data.get("product_id")
    if type(value) is not int or not 0 < value < 2**63:
        raise APIError(400, "product_id must be a positive integer.")
    return value


def paginated(request, objects, serialize):
    try:
        size = min(50, max(1, int(request.GET.get("limit", 20))))
    except ValueError:
        raise APIError(400, "limit must be an integer.")
    page = Paginator(objects, size).get_page(request.GET.get("page"))
    return {
        "results": [serialize(obj) for obj in page],
        "count": page.paginator.count,
        "page": page.number,
        "pages": page.paginator.num_pages,
    }


def money(amount):
    return format(amount, ".2f")


def author_name(record):
    return record.author.get_username() if record.author_id else None


def product_data(product):
    return {
        "id": product.pk, "name": product.name, "category": product.category, "description": product.description,
        "price": money(product.current_price), "original_price": money(product.price),
        "on_sale": product.on_sale, "stock": product.stock, "emoji": product.emoji,
        "url": reverse("product_detail", args=[product.pk]),
    }


def review_data(review):
    return {
        "id": review.pk, "author": review.user.get_username(), "rating": review.rating,
        "comment": review.comment, "created_at": review.created_at,
    }


def blog_data(post):
    return {
        "slug": post.slug, "title": post.title, "summary": post.summary, "category": post.category,
        "author": author_name(post), "published_at": post.published_at, "featured": post.featured,
        "url": reverse("blog_article", args=[post.slug]),
    }


def thread_data(thread):
    return {
        "id": thread.pk, "title": thread.title, "topic": thread.topic, "author": author_name(thread),
        "created_at": thread.created_at, "updated_at": thread.last_activity,
        "pinned": thread.pinned, "locked": thread.locked, "reply_count": thread.reply_count,
        "url": reverse("forum_thread", args=[thread.pk]),
    }


def reply_data(reply):
    return {"id": reply.pk, "author": author_name(reply), "body": reply.body, "created_at": reply.created_at}


def order_data(order):
    return {
        "id": order.pk, "created_at": order.created_at, "total": money(order.total), "currency": "EUR",
        "receipt": reverse("order_receipt", args=[order.pk]),
    }


def order_detail(order):
    return {**order_data(order), "items": [
        {"product_id": item.product_id, "name": item.product_name, "unit_price": money(item.price),
         "quantity": item.quantity, "subtotal": money(item.subtotal)}
        for item in order.items.all()
    ]}


def ticket_data(ticket):
    return {
        "id": ticket.pk, "subject": ticket.subject, "message": ticket.message,
        "status": ticket.status, "created_at": ticket.created_at,
    }


@ensure_csrf_cookie
@endpoint()
def index(request):
    resources = (
        "products/", "blog/", "forum/", "me/", "me/cart/", "me/wishlist/", "me/compare/", "me/recent/",
        "me/orders/", "me/tickets/", "me/bookmarks/", "me/dashboard/", "discover/",
        "me/lists/", "me/watches/", "staff/overview/",
    )
    base = reverse("store_api:index")
    return {
        "version": 1, "currency": "EUR", "authenticated": request.user.is_authenticated,
        "documentation": reverse("api_guide"),
        "resources": [base + resource for resource in resources],
    }


@endpoint()
def products(request):
    filters = validate(PriceFilterForm(request.GET))
    sort = request.GET.get("sort", "newest")
    if sort not in SORTS:
        raise APIError(400, "Unknown sort. Use newest, price-asc, price-desc or name.")
    results = catalog_products(search_term(request), request.GET.get("category", ""), sort,
                               request.GET.get("in_stock") == "1", request.GET.get("on_sale") == "1", filters)
    return paginated(request, results, product_data)


@endpoint()
def product(request, pk):
    return product_data(get_object_or_404(Product, pk=pk))


@endpoint("POST")
def reviews(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method != "POST":
        return paginated(request, product.reviews.select_related("user").order_by("-created_at", "-pk"), review_data)
    require_user(request)
    form = validate(ReviewForm(payload(request, text_fields=("comment",))))
    review, created = Review.objects.update_or_create(product=product, user=request.user, defaults=form.cleaned_data)
    return JsonResponse(review_data(review), status=201 if created else 200)


@endpoint()
def blog(request):
    return paginated(request, published_posts(search_term(request), request.GET.get("category", "")), blog_data)


@endpoint()
def article(request, slug):
    post = get_object_or_404(published_posts(), slug=slug)
    discussion = post.discussion
    return {**blog_data(post), "body": post.body,
            "discussion_id": discussion.pk if discussion and not discussion.hidden else None}


@endpoint("POST")
def forum(request):
    if request.method != "POST":
        return paginated(request, visible_threads(search_term(request), request.GET.get("topic", "")), thread_data)
    require_user(request)
    form = validate(ThreadForm(payload(request, text_fields=("title", "topic", "body"))))
    thread = form.save(commit=False)
    thread.author = request.user
    thread.save()
    thread.reply_count = 0
    return JsonResponse({**thread_data(thread), "body": thread.body}, status=201)


@endpoint()
def thread(request, pk):
    thread = get_object_or_404(visible_threads(), pk=pk)
    return {**thread_data(thread), "body": thread.body}


@endpoint("POST")
def replies(request, pk):
    thread = get_object_or_404(visible_threads(), pk=pk)
    if request.method != "POST":
        return paginated(request, visible_replies(thread), reply_data)
    require_user(request)
    form = validate(ReplyForm(payload(request, text_fields=("body",))))
    try:
        reply = save_reply(thread, request.user, form.cleaned_data["body"])
    except ThreadClosed:
        raise APIError(409, "This discussion is closed to new replies.")
    return JsonResponse(reply_data(reply), status=201)


@endpoint("POST", account=True)
def bookmark(request, pk):
    thread = get_object_or_404(visible_threads(), pk=pk)
    if request.method == "POST":
        saved = field_boolean(payload(request), "saved")
        set_bookmarked(request.user, thread, saved)
    else:
        saved = request.user.forum_bookmarks.filter(thread=thread).exists()
    return {"thread_id": pk, "saved": saved}


@endpoint("PATCH", account=True)
def profile(request):
    user = request.user
    if request.method == "PATCH":
        allowed = {"first_name", "last_name", "email"}
        data = payload(request, text_fields=allowed)
        if data.keys() - allowed:
            raise APIError(400, "Only first_name, last_name and email can be updated.")
        values = {key: data.get(key, getattr(user, key)) for key in allowed}
        validate(ProfileForm(values, instance=user)).save()
    return {
        "id": user.pk, "username": user.get_username(), "first_name": user.first_name,
        "last_name": user.last_name, "email": user.email, "joined_at": user.date_joined,
    }


@endpoint()
def cart(request):
    items, total = _cart_items(request)
    return {"items": [
        {"product": product_data(item["product"]), "quantity": item["qty"], "subtotal": money(item["subtotal"])}
        for item in items
    ], "total": money(total), "currency": "EUR"}


@endpoint("POST")
def wishlist(request):
    if request.method == "POST":
        data = payload(request)
        saved = field_boolean(data, "saved")
        product = get_object_or_404(Product, pk=product_id(data))
        count = _update_wishlist(request, product, saved)
        return {"product_id": product.pk, "saved": saved, "count": count}
    return paginated(request, wishlist_products(request), product_data)


@endpoint()
def comparison(request):
    ids = request.session.get("compare_ids", [])
    products = Product.objects.in_bulk(ids)
    return {"results": [product_data(products[pk]) for pk in ids if pk in products]}


@endpoint()
def recent(request):
    return {"results": [product_data(product) for product in _recent_products(request)]}


@endpoint(account=True)
def orders(request):
    return paginated(request, filtered_orders(request), order_data)


@endpoint(account=True)
def order(request, pk):
    return order_detail(get_object_or_404(request.user.orders.prefetch_related("items"), pk=pk))


@endpoint()
def receipt(request, pk):
    return order_detail(get_object_or_404(receipt_orders(request), pk=pk))


@endpoint("POST", account=True)
def tickets(request):
    if request.method != "POST":
        return paginated(request, request.user.tickets.order_by("-created_at", "-pk"), ticket_data)
    form = validate(TicketForm(payload(request, text_fields=("subject", "message"))))
    ticket = form.save(commit=False)
    ticket.user = request.user
    ticket.save()
    return JsonResponse(ticket_data(ticket), status=201)


@endpoint(account=True)
def ticket(request, pk):
    return ticket_data(get_object_or_404(request.user.tickets, pk=pk))


@endpoint(account=True)
def bookmarks(request):
    threads = visible_threads().filter(bookmarks__user=request.user).order_by("-bookmarks__created_at", "-pk")
    return paginated(request, threads, thread_data)


@endpoint(account=True)
def staff_overview(request):
    if not request.user.is_staff:
        raise APIError(403, "Staff access is required.")
    sources = (
        ("view_product", "out_of_stock", Product.objects.filter(stock=0)),
        ("view_order", "orders", Order.objects.all()),
        ("view_ticket", "open_tickets", Ticket.objects.filter(status="open")),
        ("view_blogpost", "blog_drafts", BlogPost.objects.filter(published_at__isnull=True)),
        ("view_forumthread", "hidden_threads", ForumThread.objects.filter(hidden=True)),
        ("view_forumreply", "hidden_replies", ForumReply.objects.filter(hidden=True)),
    )
    return {"totals": {name: records.count() for permission, name, records in sources
                       if request.user.has_perm(f"store.{permission}")}}


@endpoint(account=True)
def staff_records(request, resource):
    if not request.user.is_staff:
        raise APIError(403, "Staff access is required.")
    resources = {
        "products": ("store.view_product", Product.objects.order_by("pk"), product_data),
        "reviews": ("store.view_review", Review.objects.select_related("user").order_by("-created_at", "-pk"),
                    lambda review: {**review_data(review), "product_id": review.product_id}),
        "blog": ("store.view_blogpost", BlogPost.objects.select_related("author").order_by("-pk"),
                 lambda post: {**blog_data(post), "body": post.body, "discussion_id": post.discussion_id}),
        "forum": ("store.view_forumthread", ForumThread.objects.select_related("author").annotate(
            reply_count=Count("replies", filter=Q(replies__hidden=False))
        ).order_by("-pinned", "-last_activity", "-pk"), lambda thread: {**thread_data(thread), "body": thread.body, "hidden": thread.hidden}),
        "replies": ("store.view_forumreply", ForumReply.objects.select_related("author"),
                    lambda reply: {**reply_data(reply), "thread_id": reply.thread_id, "hidden": reply.hidden}),
        "orders": ("store.view_order", Order.objects.prefetch_related("items").order_by("-created_at", "-pk"),
                   lambda order: {**order_detail(order), "user_id": order.user_id}),
        "tickets": ("store.view_ticket", Ticket.objects.order_by("-created_at", "-pk"),
                    lambda ticket: {**ticket_data(ticket), "user_id": ticket.user_id}),
        "accounts": ("auth.view_user", get_user_model().objects.order_by("pk"),
                     lambda user: {"id": user.pk, "username": user.get_username(), "email": user.email,
                                   "active": user.is_active, "staff": user.is_staff, "joined_at": user.date_joined}),
    }
    if resource not in resources:
        raise Http404
    permission, records, serialize = resources[resource]
    if not request.user.has_perm(permission):
        raise APIError(403, "Your staff role does not have access to this resource.")
    return paginated(request, records, serialize)



@endpoint(account=True)
def dashboard(request):
    data = dashboard_data(request)
    return {
        "order_count": data["order_count"],
        "total_ordered": money(data["total_ordered"]),
        "open_ticket_count": data["open_ticket_count"],
        "list_count": data["list_count"],
        "active_watch_count": data["active_watch_count"],
        "cart_units": data["cart_units"],
        "cart_total": money(data["cart_total"]),
        "currency": "EUR",
        "recent_orders": [order_data(order) for order in data["recent_orders"]],
        "saved_products": [product_data(product) for product in data["saved_products"]],
        "open_tickets": [ticket_data(ticket) for ticket in data["open_tickets"]],
        "saved_threads": [thread_data(thread) for thread in data["saved_threads"]],
        "recent_products": [product_data(product) for product in data["recent_products"]],
    }


def ticket_message_data(message):
    return {
        "id": message.pk, "body": message.body, "from_support": message.from_support,
        "created_at": message.created_at,
    }


@endpoint("POST", account=True)
def ticket_messages(request, pk):
    ticket = get_object_or_404(request.user.tickets, pk=pk)
    if request.method != "POST":
        return paginated(request, ticket.replies.all(), ticket_message_data)
    form = validate(SupportMessageForm(payload(request, text_fields=("body",))))
    try:
        message = add_ticket_reply(ticket, request.user, form.cleaned_data["body"])
    except TicketClosed:
        raise APIError(409, "Reopen the ticket to send another message.")
    return JsonResponse(ticket_message_data(message), status=201)


@endpoint("POST")
def helpful(request, kind, identifier):
    target = helpful_target(kind, identifier)
    marked = None
    if request.method == "POST":
        require_user(request)
        marked = field_boolean(payload(request), "marked")
    return helpful_state(target, request.user, marked)



def list_data(collection):
    return {
        "id": collection.pk, "name": collection.name, "description": collection.description,
        "item_count": collection.item_count, "created_at": collection.created_at,
        "share_url": reverse("shopping_list_shared", args=[collection.share_token]) if collection.share_token else None,
    }


def list_from_request(request, collection=None):
    data = payload(request, text_fields=("name", "description"))
    if collection is not None:
        data = {field: data.get(field, getattr(collection, field)) for field in ("name", "description")}
    form = validate(ShoppingListForm(data, instance=collection))
    try:
        saved = save_collection(form, request.user)
    except DuplicateList:
        raise APIError(409, "You already have a shopping list with this name.")
    return account_lists(request.user).get(pk=saved.pk)


@endpoint()
def discover(request):
    data = discovery_data(request)
    return {
        "personalized": data["personalized"],
        "categories": data["categories"],
        **{key: [product_data(product) for product in data[key]] for key in ("recommended", "popular", "deals", "recent")},
    }


@endpoint("POST", account=True)
def shopping_lists(request):
    if request.method == "POST":
        return JsonResponse(list_data(list_from_request(request)), status=201)
    return paginated(request, account_lists(request.user), list_data)


@endpoint("PATCH", account=True)
def shopping_list(request, pk):
    collection = get_object_or_404(account_lists(request.user), pk=pk)
    if request.method == "PATCH":
        collection = list_from_request(request, collection)
    return {**list_data(collection), "products": paginated(
        request, collection_entries(collection), lambda entry: product_data(entry.product),
    )}


@endpoint("POST", account=True)
def shopping_list_items(request, pk):
    collection = get_object_or_404(request.user.shopping_lists, pk=pk)
    if request.method != "POST":
        return paginated(request, collection_entries(collection), lambda entry: product_data(entry.product))
    data = payload(request)
    saved = field_boolean(data, "saved")
    product = get_object_or_404(Product, pk=product_id(data))
    if saved:
        collection.entries.get_or_create(product=product)
    else:
        collection.entries.filter(product=product).delete()
    return {"product_id": product.pk, "saved": saved, "item_count": collection.entries.count()}


@endpoint("POST", account=True)
def shopping_list_share(request, pk):
    collection = get_object_or_404(account_lists(request.user), pk=pk)
    if request.method == "POST":
        enabled = field_boolean(payload(request), "enabled")
        set_collection_sharing(collection, enabled)
    return {"share_url": list_data(collection)["share_url"]}


@endpoint()
def shared_list(request, token):
    collection = get_object_or_404(ShoppingList, share_token=token)
    response = JsonResponse({
        "name": collection.name, "description": collection.description,
        "products": paginated(request, collection_entries(collection), lambda entry: product_data(entry.product)),
    })
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


def watch_data(watch):
    return {
        "id": watch.pk, "product": product_data(watch.product), "watch_price": watch.watch_price,
        "watch_stock": watch.watch_stock, "reference_price": money(watch.reference_price),
        "price_dropped": watch.price_dropped, "restocked": watch.restocked,
    }


@endpoint("POST", account=True)
def watches(request):
    if request.method == "POST":
        data = payload(request)
        options = {field: field_boolean(data, field) for field in ("watch_price", "watch_stock")}
        form = validate(ProductWatchForm(options))
        product = get_object_or_404(Product, pk=product_id(data))
        return watch_data(configure_watch(request.user, product, form.cleaned_data))
    rows = active_watches(request.user) if request.GET.get("show") == "active" else product_watches(request.user)
    return paginated(request, rows, watch_data)


@endpoint("POST", account=True)
def watch(request, pk):
    saved = get_object_or_404(product_watches(request.user), pk=pk)
    if request.method == "POST":
        data = payload(request, text_fields=("action",))
        if data.get("action") == "remove":
            saved.delete()
            return {"removed": True}
        if data.get("action") != "acknowledge":
            raise APIError(400, "Use acknowledge or remove for action.")
        acknowledge_watch(saved)
    return watch_data(saved)
