from django.contrib.auth import views as auth_views
from django.urls import include, path

from . import discovery, experience, views

urlpatterns = [
    path("", include("store.community_urls")),
    path("api/v1/", include("store.api_urls")),
    path("api/", views.api_guide, name="api_guide"),
    path("", views.home, name="home"),
    path("discover/", discovery.discover, name="shop_discover"),
    path("lists/", discovery.collections, name="shopping_lists"),
    path("lists/shared/<uuid:token>/", discovery.collections_shared, name="shopping_list_shared"),
    path("lists/add/<int:product_id>/", discovery.collection_add, name="shopping_list_add"),
    path("lists/<int:pk>/", discovery.collection_detail, name="shopping_list"),
    path("lists/<int:pk>/copy-wishlist/", discovery.collection_import, name="shopping_list_import"),
    path("lists/<int:pk>/share/", discovery.collection_share, name="shopping_list_share"),
    path("lists/<int:pk>/remove/<int:product_id>/", discovery.collection_remove, name="shopping_list_remove"),
    path("alerts/", discovery.watches, name="product_watches"),
    path("alerts/product/<int:product_id>/", discovery.watch_configure, name="product_watch_configure"),
    path("alerts/<int:pk>/", discovery.watch_action, name="product_watch_action"),
    path("product/<int:pk>/", views.product_detail, name="product_detail"),
    path("product/<int:pk>/quick-view/", views.product_quick_view, name="quick_view"),
    path("compare/", views.comparison, name="compare"),
    path("compare/clear/", views.compare_clear, name="compare_clear"),
    path("compare/<int:pk>/", views.compare_update, name="compare_update"),
    # Cart & checkout
    path("cart/", views.cart_view, name="cart"),
    path("cart/preview/", experience.cart_preview, name="cart_preview"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/quantity/<int:pk>/", views.cart_quantity, name="cart_quantity"),
    path("cart/save-for-later/<int:pk>/", views.cart_save_for_later, name="cart_save_for_later"),
    path("cart/checkout/", views.checkout, name="checkout"),
    # Wishlist
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("wishlist/toggle/<int:pk>/", views.wishlist_toggle, name="wishlist_toggle"),
    # Orders
    path("orders/", views.orders, name="orders"),
    path("orders/<int:pk>/receipt/", views.order_receipt, name="order_receipt"),
    path("orders/<int:pk>/reorder/", views.reorder, name="reorder"),
    # Auth
    path("register/", views.register, name="register"),
    path("login/", views.ShopLoginView.as_view(template_name="store/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Profile
    path("profile/", views.profile, name="profile"),
    path("account/", experience.dashboard, name="account_dashboard"),
    # Tickets
    path("tickets/", views.tickets, name="tickets"),
    path("tickets/<int:pk>/", experience.ticket_detail, name="ticket_detail"),
    path("tickets/<int:pk>/status/", experience.ticket_status, name="ticket_status"),
    path("community/helpful/<str:kind>/<str:identifier>/", experience.helpful, name="community_helpful"),
    # Forgot password (emails printed to console in dev)
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="store/password_reset.html"), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="store/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="store/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="store/password_reset_complete.html"), name="password_reset_complete"),
]
