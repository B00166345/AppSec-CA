from .models import Product


def cart_count(request):
    cart = request.session.get("cart", {})
    if request.user.is_authenticated:
        wishlist_ids = set(request.user.wishlist_items.values_list("product_id", flat=True))
    else:
        guest_ids = request.session.get("wishlist", [])
        wishlist_ids = set(Product.objects.filter(pk__in=guest_ids).values_list("pk", flat=True)) if guest_ids else set()
    compare_ids = request.session.get("compare_ids", [])
    compared = set(Product.objects.filter(pk__in=compare_ids).values_list("pk", flat=True)) if compare_ids else set()
    return {
        "cart_count": sum(cart.values()),
        "wishlist_ids": wishlist_ids,
        "wishlist_count": len(wishlist_ids),
        "compare_ids": compared,
        "compare_count": len(compared),
    }
