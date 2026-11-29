from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from store.models import BlogPost, ForumThread


class Command(BaseCommand):
    help = "Add starter Mango Shop blog posts and a welcome discussion."

    @transaction.atomic
    def handle(self, *args, **options):
        thread, _ = ForumThread.objects.get_or_create(
            title="Welcome to the Mango Shop forum",
            defaults={
                "pinned": True,
                "body": "Introduce yourself, tell us what you like to shop for, or suggest a feature that would make Mango Shop easier to use. Use Product talk for catalog questions and Shop ideas for feature requests.",
            },
        )
        posts = [
            (
                "welcome-to-mango-shop", "Welcome to Mango Shop", BlogPost.Category.NEWS,
                "Use the catalog, wishlist, and community to find products and keep track of what you like.",
                "Start with the catalog search or pick a category. The stock and sale filters work together, and you can compare up to three products when you want to check prices and availability side by side.\n\nThe forum is a place to ask questions, share suggestions, and talk about the catalog.",
            ),
            (
                "make-the-most-of-your-wishlist", "Make the most of your wishlist", BlogPost.Category.GUIDES,
                "Save a product while you browse, or move something from your cart to think about later.",
                "Select Save to wishlist on any product. If you are browsing as a guest, your saves carry over when you create an account or sign in on that browser.\n\nUse Save for later from your cart to move an item to the wishlist. The cart also shows a few of your saved products so you can add them back when you are ready.",
            ),
            (
                "find-receipts-and-reorder", "Find your receipts and reorder", BlogPost.Category.GUIDES,
                "Find past demo orders, print an itemized receipt, and put available items back in your cart.",
                "Open Orders after signing in to see your past Mango Shop demo orders. View receipt opens a printable copy with the original prices and quantities.\n\nReorder adds available products to your cart at current prices. You can review or change the quantities before placing a new order.",
            ),
        ]
        created = 0
        for slug, title, category, summary, body in posts:
            _, added = BlogPost.objects.get_or_create(slug=slug, defaults={
                "title": title, "category": category, "summary": summary, "body": body,
                "published_at": timezone.now(), "featured": slug == "welcome-to-mango-shop",
                "discussion": thread if slug == "welcome-to-mango-shop" else None,
            })
            created += added
        self.stdout.write(self.style.SUCCESS(f"Community starter content is ready ({created} new blog posts)."))
