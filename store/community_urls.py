from django.urls import path

from . import community as views

urlpatterns = [
    path("community/", views.community_home, name="community"),
    path("blog/", views.blog, name="blog"),
    path("blog/<slug:slug>/", views.article, name="blog_article"),
    path("forum/", views.forum, name="forum"),
    path("forum/new/", views.create_thread, name="forum_create"),
    path("forum/saved/", views.bookmarks, name="forum_bookmarks"),
    path("forum/<int:pk>/", views.thread_detail, name="forum_thread"),
    path("forum/<int:pk>/reply/", views.reply, name="forum_reply"),
    path("forum/<int:pk>/bookmark/", views.bookmark, name="forum_bookmark"),
]
