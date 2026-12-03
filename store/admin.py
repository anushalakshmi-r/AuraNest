from django.contrib import admin

from .models import Category, ContactMessage, Coupon, Order, OrderItem, PaymentTransaction, Product, SitePage, SiteSettings


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "position", "is_visible")
    list_editable = ("position", "is_visible")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_visible", "is_featured")
    list_editable = ("price", "stock", "is_visible", "is_featured")
    list_filter = ("category", "is_visible", "is_featured", "is_bestseller", "is_new_arrival")
    search_fields = ("name", "description", "category__name")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "discount_value", "uses", "usage_limit", "is_active")
    list_editable = ("is_active",)
    list_filter = ("discount_type", "is_active")
    search_fields = ("code",)
    readonly_fields = ("uses",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    fields = ("product_name", "product", "quantity", "unit_price")
    readonly_fields = fields


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "name", "phone", "total_amount", "payment_method", "status", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("payment_transactions__razorpay_payment_id", "user__username", "phone", "order_number")
    list_select_related = ("user",)
    inlines = (OrderItemInline,)
    readonly_fields = ("id", "order_number", "created_at", "updated_at")

    @admin.display(description="Name", ordering="full_name")
    def name(self, order):
        return order.full_name

    @admin.display(description="Total amount", ordering="total")
    def total_amount(self, order):
        return order.total


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "razorpay_payment_id", "amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = (
        "razorpay_payment_id",
        "razorpay_order_id",
        "order__user__username",
        "order__phone",
        "order__order_number",
    )
    list_select_related = ("order", "order__user")
    readonly_fields = ("razorpay_signature", "created_at", "updated_at")


@admin.register(SitePage)
class SitePageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug")
    search_fields = ("title", "content")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("id", "updated_at")
    readonly_fields = ("updated_at",)
    fields = ("logo", "data", "draft_data", "updated_at")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created_at", "is_read")
    list_editable = ("is_read",)
    list_filter = ("is_read", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "message", "created_at")
