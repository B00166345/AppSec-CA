from django.urls import path

from . import gift_studio

app_name = "gift_studio"
urlpatterns = [
    path("", gift_studio.index, name="index"),
    path("finder/", gift_studio.finder, name="finder"),
    path("bundle/", gift_studio.bundle, name="bundle"),
    path("note/", gift_studio.note, name="note"),
]
