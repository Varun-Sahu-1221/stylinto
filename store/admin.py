from django.contrib import admin
from .models import (
    Category,
    ProductType,
    Product,
    ProductImage,
    ContactMessage,
    Promotion,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(ProductType)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "product_type",
        "price",
        "discount_price",
        "stock",
        "available",
    )
    list_filter = ("available", "category", "product_type")
    list_editable = ("price", "stock", "available")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")
    inlines = [ProductImageInline]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at")
    list_filter = ("subject", "created_at")
    search_fields = ("name", "email", "order_number", "message")
    readonly_fields = ("created_at",)


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ("name", "discount_percentage", "active", "created_at")
    list_filter = ("active", "discount_percentage")
    search_fields = ("name",)
    filter_horizontal = ("products",)
