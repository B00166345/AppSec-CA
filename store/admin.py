from django.contrib import admin

from django.utils import timezone

from .models import BlogPost, ForumReply, ForumThread, Order, OrderItem, Product, ProductWatch, Review, SupportMessage, Ticket


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]
    list_display = ("id", "user", "total", "created_at")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.stock == 0:
            ProductWatch.record_stockout(obj.pk)

admin.site.register(Review)
admin.site.register(Order, OrderAdmin)



@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "published_at", "featured")
    list_filter = ("category", "featured", "published_at")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("discussion",)
    readonly_fields = ("author",)
    actions = ["publish_selected"]

    def save_model(self, request, obj, form, change):
        if not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Publish selected drafts")
    def publish_selected(self, request, queryset):
        queryset.filter(published_at__isnull=True).update(published_at=timezone.now())


@admin.register(ForumThread)
class ForumThreadAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "author", "pinned", "locked", "hidden", "last_activity")
    list_filter = ("topic", "pinned", "locked", "hidden")
    search_fields = ("title", "body")
    list_editable = ("pinned", "locked", "hidden")
    readonly_fields = ("author", "last_activity")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
        super().save_model(request, obj, form, change)


@admin.register(ForumReply)
class ForumReplyAdmin(admin.ModelAdmin):
    list_display = ("id", "thread", "author", "created_at", "hidden")
    list_filter = ("hidden",)
    search_fields = ("body", "thread__title")
    list_editable = ("hidden",)
    readonly_fields = ("author",)

    def has_add_permission(self, request):
        return False



class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    fields = ("body", "author", "from_support", "created_at")
    readonly_fields = ("author", "from_support", "created_at")
    extra = 1

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    inlines = [SupportMessageInline]
    list_display = ("id", "subject", "user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("subject", "message", "user__username")

    def save_formset(self, request, form, formset, change):
        if formset.model is not SupportMessage:
            return super().save_formset(request, form, formset, change)
        for reply in formset.save(commit=False):
            if reply.pk is None:
                reply.author = request.user
                reply.from_support = True
                reply.save()
        formset.save_m2m()
