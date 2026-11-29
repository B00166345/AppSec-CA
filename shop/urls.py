from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("gift-studio/", include("store.gift_urls")),
    path("", include("store.urls")),
]
