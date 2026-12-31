from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, StockLog


class StockLogInline(admin.TabularInline):
    model = StockLog
    extra = 1
    fields = ("change_amount", "reason", "unit_price", "note", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "product_count")
    prepopulated_fields = {"slug": ("name",)}

    def product_count(self, obj):
        return obj.products.count()

    product_count.short_description = "Products"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "brand",
        "size_label",
        "category",
        "buying_price",
        "selling_price",
        "profit_display",
        "quantity",
        "unit",
        "status_badge",
        "allow_fractional",
    )
    list_filter = ("category", "unit", "allow_fractional", "is_active")
    search_fields = ("name", "brand", "size_label", "search_keywords")
    list_editable = ("buying_price", "selling_price", "quantity")
    inlines = [StockLogInline]
    fieldsets = (
        (
            "Product Details",
            {
                "fields": (
                    "name",
                    "brand",
                    "category",
                    "size_label",
                    "unit",
                    "allow_fractional",
                    "search_keywords",
                    "is_active",
                )
            },
        ),
        ("Pricing (KES)", {"fields": ("buying_price", "selling_price")}),
        ("Inventory", {"fields": ("quantity", "low_stock_threshold")}),
    )

    def profit_display(self, obj):
        profit = obj.profit_per_unit
        margin = obj.profit_margin_pct
        color = "#15803d" if profit > 0 else "#b91c1c"
        return format_html(
            '<span style="color:{};font-weight:600;">KES {} ({}%)</span>',
            color,
            f"{profit:.2f}",
            f"{margin:.1f}",
        )

    profit_display.short_description = "Profit (Margin)"

    def status_badge(self, obj):
        status = obj.stock_status
        styles = {
            "in_stock": ("#dcfce7", "#166534", "In Stock"),
            "low_stock": ("#fef3c7", "#92400e", "Low Stock"),
            "out_of_stock": ("#fee2e2", "#991b1b", "Out of Stock"),
        }
        bg, fg, label = styles[status]
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;">{}</span>',
            bg,
            fg,
            label,
        )

    status_badge.short_description = "Status"


@admin.register(StockLog)
class StockLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "product", "change_amount", "reason", "unit_price", "note")
    list_filter = ("reason", "created_at")
    search_fields = ("product__name", "product__brand", "note")
    readonly_fields = ("created_at",)
