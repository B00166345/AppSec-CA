from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Product(models.Model):
    CATEGORIES = [
        ("electronics", "Electronics"),
        ("fashion", "Fashion"),
        ("home", "Home & Living"),
        ("sports", "Sports"),
        ("books", "Books"),
    ]
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    sale_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORIES, default="home")
    emoji = models.CharField(max_length=8, default="🛍️")
    stock = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def current_price(self):
        return self.sale_price if self.sale_price is not None else self.price

    @property
    def on_sale(self):
        return self.sale_price is not None and self.sale_price < self.price

    @property
    def discount_percent(self):
        if self.on_sale:
            return round((1 - self.sale_price / self.price) * 100)
        return 0

    def average_rating(self):
        ratings = self.reviews.values_list("rating", flat=True)
        return round(sum(ratings) / len(ratings), 1) if ratings else 0


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"{self.product} — {self.rating}★ by {self.user}"


class WishlistItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="unique_wishlist_product"),
        ]


class Order(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders", null=True, blank=True
    )
    checkout_key = models.UUIDField(unique=True, null=True, editable=False)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} by {self.user}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=120)
    emoji = models.CharField(max_length=8, default="🛍️")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.price * self.quantity


class Ticket(models.Model):
    STATUS = [("open", "Open"), ("closed", "Closed")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets")
    subject = models.CharField(max_length=140)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.pk} {self.subject}"



class ForumThread(models.Model):
    class Topic(models.TextChoices):
        GENERAL = "general", "General"
        PRODUCTS = "products", "Product talk"
        IDEAS = "ideas", "Shop ideas"
        HELP = "help", "Help and tips"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    topic = models.CharField(max_length=16, choices=Topic.choices, default=Topic.GENERAL)
    title = models.CharField(max_length=140)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(default=timezone.now, db_index=True)
    pinned = models.BooleanField(default=False)
    locked = models.BooleanField(default=False)
    hidden = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pinned", "-last_activity", "-pk"]

    def __str__(self):
        return self.title


class ForumReply(models.Model):
    thread = models.ForeignKey(ForumThread, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    hidden = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"Reply #{self.pk} to {self.thread}"


class ForumBookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="forum_bookmarks")
    thread = models.ForeignKey(ForumThread, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "thread"], name="unique_forum_bookmark")]


class BlogPost(models.Model):
    class Category(models.TextChoices):
        GUIDES = "guides", "Guides"
        NEWS = "news", "Shop news"
        STORIES = "stories", "Stories"

    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    discussion = models.ForeignKey(ForumThread, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    category = models.CharField(max_length=16, choices=Category.choices, default=Category.NEWS)
    summary = models.CharField(max_length=280)
    body = models.TextField()
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["-published_at", "-pk"]

    def __str__(self):
        return self.title



class SupportMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    body = models.TextField(max_length=6000)
    from_support = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"Reply #{self.pk} to ticket #{self.ticket_id}"


class HelpfulVote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    article = models.ForeignKey(BlogPost, null=True, blank=True, on_delete=models.CASCADE, related_name="helpful_votes")
    reply = models.ForeignKey(ForumReply, null=True, blank=True, on_delete=models.CASCADE, related_name="helpful_votes")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(article__isnull=False, reply__isnull=True) |
                           models.Q(article__isnull=True, reply__isnull=False)),
                name="helpful_vote_single_target",
            ),
            models.UniqueConstraint(fields=["user", "article"], name="unique_article_helpful_vote"),
            models.UniqueConstraint(fields=["user", "reply"], name="unique_reply_helpful_vote"),
        ]



class ShoppingList(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shopping_lists")
    name = models.CharField(max_length=70)
    description = models.CharField(max_length=240, blank=True)
    share_token = models.UUIDField(null=True, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["user", "name"], name="unique_shopping_list_name")]

    def __str__(self):
        return self.name


class ShoppingListItem(models.Model):
    collection = models.ForeignKey(ShoppingList, on_delete=models.CASCADE, related_name="entries")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["collection", "product"], name="unique_shopping_list_item")]


class ProductWatch(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="product_watches")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="watches")
    watch_price = models.BooleanField(default=True)
    watch_stock = models.BooleanField(default=True)
    reference_price = models.DecimalField(max_digits=8, decimal_places=2)
    awaiting_restock = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["user", "product"], name="unique_product_watch")]

    @classmethod
    def record_stockout(cls, product_id):
        cls.objects.filter(
            product_id=product_id, product__stock=0, watch_stock=True, awaiting_restock=False,
        ).update(awaiting_restock=True)

    @property
    def price_dropped(self):
        return self.watch_price and self.product.current_price < self.reference_price

    @property
    def restocked(self):
        return self.watch_stock and self.awaiting_restock and self.product.stock > 0
