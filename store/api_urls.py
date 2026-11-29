from django.urls import path

from . import api

app_name = "store_api"

urlpatterns = [
    path("", api.index, name="index"),
    path("products/", api.products),
    path("products/<int:pk>/", api.product),
    path("products/<int:pk>/reviews/", api.reviews),
    path("blog/", api.blog),
    path("blog/<slug:slug>/", api.article),
    path("forum/", api.forum),
    path("forum/<int:pk>/", api.thread),
    path("forum/<int:pk>/replies/", api.replies),
    path("forum/<int:pk>/bookmark/", api.bookmark),
    path("me/", api.profile),
    path("me/dashboard/", api.dashboard),
    path("discover/", api.discover),
    path("me/lists/", api.shopping_lists),
    path("me/lists/<int:pk>/", api.shopping_list),
    path("me/lists/<int:pk>/items/", api.shopping_list_items),
    path("me/lists/<int:pk>/share/", api.shopping_list_share),
    path("lists/shared/<uuid:token>/", api.shared_list),
    path("me/watches/", api.watches),
    path("me/watches/<int:pk>/", api.watch),
    path("community/helpful/<str:kind>/<str:identifier>/", api.helpful),
    path("me/cart/", api.cart),
    path("me/wishlist/", api.wishlist),
    path("me/compare/", api.comparison),
    path("me/recent/", api.recent),
    path("me/orders/", api.orders),
    path("me/orders/<int:pk>/", api.order),
    path("me/orders/<int:pk>/receipt/", api.receipt),
    path("me/tickets/", api.tickets),
    path("me/tickets/<int:pk>/", api.ticket),
    path("me/tickets/<int:pk>/messages/", api.ticket_messages),
    path("me/bookmarks/", api.bookmarks),
    path("staff/overview/", api.staff_overview),
    path("staff/<slug:resource>/", api.staff_records),
]
