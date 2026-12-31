from decimal import Decimal
from rest_framework import serializers
from .models import Category, Product, StockLog


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(source="products.count", read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "product_count"]


class StockLogSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.display_name", read_only=True)
    product_unit = serializers.CharField(source="product.unit", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)

    class Meta:
        model = StockLog
        fields = [
            "id",
            "product",
            "product_name",
            "product_unit",
            "change_amount",
            "reason",
            "reason_display",
            "unit_price",
            "note",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    display_name = serializers.CharField(read_only=True)
    profit_per_unit = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    profit_margin_pct = serializers.DecimalField(
        max_digits=6, decimal_places=1, read_only=True
    )
    stock_status = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "brand",
            "display_name",
            "category",
            "category_name",
            "category_slug",
            "unit",
            "size_label",
            "allow_fractional",
            "buying_price",
            "selling_price",
            "profit_per_unit",
            "profit_margin_pct",
            "quantity",
            "low_stock_threshold",
            "stock_status",
            "search_keywords",
            "is_active",
            "updated_at",
        ]

    def validate(self, attrs):
        allow_fractional = attrs.get(
            "allow_fractional",
            self.instance.allow_fractional if self.instance else False,
        )
        quantity = attrs.get(
            "quantity",
            self.instance.quantity if self.instance else Decimal("0.000"),
        )
        if not allow_fractional and quantity != quantity.to_integral_value():
            raise serializers.ValidationError(
                {"quantity": "Whole numbers only unless 'allow_fractional' is enabled."}
            )
        return attrs


class ProductSuggestSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    stock_status = serializers.CharField(read_only=True)
    profit_per_unit = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "brand",
            "display_name",
            "size_label",
            "unit",
            "category_name",
            "selling_price",
            "profit_per_unit",
            "quantity",
            "allow_fractional",
            "stock_status",
        ]


class QuickSaleSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        min_value=Decimal("0.001"),
        default=Decimal("1"),
    )
    unit_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.00"),
        required=False,
    )
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class RestockSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(
        max_digits=10,
        decimal_places=3,
        min_value=Decimal("0.001"),
    )
    buying_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.00"),
        required=False,
    )
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
