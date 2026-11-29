from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import BooleanField, Count, Exists, OuterRef, Q, Value
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods, require_safe

from .forms import ReplyForm, ThreadForm
from .models import BlogPost, ForumReply, ForumThread, HelpfulVote


def published_posts(query="", category=""):
    posts = BlogPost.objects.filter(published_at__lte=timezone.now()).select_related("author", "discussion")
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(summary__icontains=query) | Q(body__icontains=query))
    if category:
        posts = posts.filter(category=category)
    return posts


def visible_threads(query="", topic=""):
    threads = ForumThread.objects.filter(hidden=False).select_related("author").annotate(
        reply_count=Count("replies", filter=Q(replies__hidden=False))
    ).order_by("-pinned", "-last_activity", "-pk")
    if query:
        threads = threads.filter(Q(title__icontains=query) | Q(body__icontains=query))
    if topic:
        threads = threads.filter(topic=topic)
    return threads


def with_helpful_votes(records, viewer, target):
    marked = (
        Exists(HelpfulVote.objects.filter(user=viewer, **{target: OuterRef("pk")}))
        if viewer.is_authenticated else Value(False, output_field=BooleanField())
    )
    return records.annotate(helpful_count=Count("helpful_votes"), marked_helpful=marked)


def visible_replies(thread):
    return thread.replies.filter(hidden=False).select_related("author")


def search_term(request):
    return request.GET.get("q", "").strip()[:120]


class ThreadClosed(Exception):
    pass


def save_reply(thread, user, body):
    with transaction.atomic():
        if not ForumThread.objects.filter(pk=thread.pk, locked=False, hidden=False).update(last_activity=timezone.now()):
            raise ThreadClosed
        return ForumReply.objects.create(thread=thread, author=user, body=body)


def set_bookmarked(user, thread, saved):
    if saved:
        user.forum_bookmarks.get_or_create(thread=thread)
    else:
        user.forum_bookmarks.filter(thread=thread).delete()


@require_safe
def community_home(request):
    query = search_term(request)
    blogs = published_posts(query)
    if not query:
        blogs = blogs.order_by("-featured", "-published_at", "-pk")
    return render(request, "store/community/index.html", {
        "community_query": query,
        "posts": blogs[:4],
        "threads": visible_threads(query)[:5],
    })


@require_safe
def blog(request):
    query = search_term(request)
    category = request.GET.get("category", "")
    posts = published_posts(query, category)
    if not query and not category:
        posts = posts.order_by("-featured", "-published_at", "-pk")
    return render(request, "store/community/blog.html", {
        "page": Paginator(posts, 9).get_page(request.GET.get("page")),
        "category": category, "categories": BlogPost.Category.choices, "community_query": query,
    })


@require_safe
def article(request, slug):
    post = get_object_or_404(with_helpful_votes(published_posts(), request.user, "article").order_by("-pk"), slug=slug)
    related = published_posts(category=post.category).exclude(pk=post.pk)[:3]
    discussion = post.discussion if post.discussion and not post.discussion.hidden else None
    minutes = max(1, (len(post.body.split()) + 199) // 200)
    return render(request, "store/community/article.html", {
        "post": post, "related": related, "discussion": discussion, "minutes": minutes,
    })


@require_safe
def forum(request):
    query = search_term(request)
    topic = request.GET.get("topic", "")
    return render(request, "store/community/forum.html", {
        "page": Paginator(visible_threads(query, topic), 12).get_page(request.GET.get("page")),
        "topic": topic, "topics": ForumThread.Topic.choices, "community_query": query,
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def create_thread(request):
    form = ThreadForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        thread = form.save(commit=False)
        thread.author = request.user
        thread.save()
        messages.success(request, "Discussion posted.")
        return redirect("forum_thread", pk=thread.pk)
    return render(request, "store/community/new_thread.html", {"form": form})


def _render_thread(request, thread, form=None, status=200):
    replies = with_helpful_votes(visible_replies(thread), request.user, "reply").order_by("created_at", "pk")
    page = Paginator(replies, 20).get_page(request.GET.get("page"))
    saved = request.user.is_authenticated and request.user.forum_bookmarks.filter(thread=thread).exists()
    return render(request, "store/community/thread.html", {
        "thread": thread, "page": page, "bookmarked": saved,
        "form": form if form is not None else ReplyForm(),
    }, status=status)


@require_safe
def thread_detail(request, pk):
    return _render_thread(request, get_object_or_404(visible_threads(), pk=pk))


@login_required
@require_POST
def reply(request, pk):
    thread = get_object_or_404(visible_threads(), pk=pk)
    if thread.locked:
        messages.info(request, "This discussion is closed to new replies.")
        return redirect("forum_thread", pk=pk)
    form = ReplyForm(request.POST)
    if not form.is_valid():
        return _render_thread(request, thread, form, status=400)
    try:
        posted = save_reply(thread, request.user, form.cleaned_data["body"])
    except ThreadClosed:
        messages.info(request, "This discussion is closed to new replies.")
        return redirect("forum_thread", pk=pk)
    position = visible_replies(thread).filter(
        Q(created_at__lt=posted.created_at) | Q(created_at=posted.created_at, pk__lte=posted.pk)
    ).count()
    return redirect(f"{reverse('forum_thread', args=[pk])}?page={max(1, (position + 19) // 20)}#reply-{posted.pk}")


@login_required
@require_POST
def bookmark(request, pk):
    thread = get_object_or_404(visible_threads(), pk=pk)
    saved = request.POST.get("intent") != "remove"
    set_bookmarked(request.user, thread, saved)
    messages.info(request, "Discussion saved." if saved else "Discussion removed from saved threads.")
    if request.POST.get("return_to") == "bookmarks":
        return redirect("forum_bookmarks")
    return redirect("forum_thread", pk=pk)


@login_required
@require_safe
def bookmarks(request):
    threads = visible_threads().filter(bookmarks__user=request.user).order_by("-bookmarks__created_at", "-pk")
    return render(request, "store/community/bookmarks.html", {
        "page": Paginator(threads, 12).get_page(request.GET.get("page")),
    })
