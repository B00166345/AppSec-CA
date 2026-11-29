from django.conf import settings
from django.db import models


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
    category = models.CharField(max_length=20, choices=CATEGORIES, default="home")
    emoji = models.CharField(max_length=8, default="🛍️")
    stock = models.PositiveIntegerField(default=10)

    def __str__(self):
        return self.name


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
