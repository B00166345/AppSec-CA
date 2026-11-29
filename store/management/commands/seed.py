from django.core.management.base import BaseCommand

from store.models import Product

PRODUCTS = [
    ("Aurora Desk Lamp", "Soft-glow lamp with warm dimming for cozy late-night work.", 34.99, "home", "💡"),
    ("Cloud Nine Hoodie", "Cloud-soft fleece hoodie in a dreamy sunset gradient.", 49.90, "fashion", "🧥"),
    ("Pixel Buds Mini", "Feather-light earbuds with surprisingly big sound.", 59.00, "electronics", "🎧"),
    ("Terra Plant Pot", "Hand-glazed terracotta pot that makes any plant happy.", 18.50, "home", "🪴"),
    ("Sunrise Yoga Mat", "Grippy, cushioned mat in warm morning colors.", 29.99, "sports", "🧘"),
    ("The Wanderer's Atlas", "A beautifully illustrated book of hidden places.", 24.00, "books", "📖"),
    ("Retro Snap Camera", "Point, shoot, and print instant memories.", 89.00, "electronics", "📸"),
    ("Mango Tango Sneakers", "Bouncy everyday sneakers with mango-sorbet accents.", 74.50, "fashion", "👟"),
    ("Bubble Tea Kit", "Everything you need to brew café-style boba at home.", 21.99, "home", "🧋"),
    ("Trailblazer Water Bottle", "Keeps drinks cold for 24 hours on any adventure.", 19.95, "sports", "🥤"),
    ("Midnight Poems", "A pocket collection of quiet, glowing verses.", 12.00, "books", "🌙"),
    ("Cozy Knit Scarf", "Chunky hand-knit scarf in pumpkin spice.", 27.00, "fashion", "🧣"),
]


class Command(BaseCommand):
    help = "Seed the shop with demo products."

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("Products already exist — skipping.")
            return
        for name, desc, price, cat, emoji in PRODUCTS:
            Product.objects.create(name=name, description=desc, price=price,
                                   category=cat, emoji=emoji, stock=12)
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(PRODUCTS)} products."))
