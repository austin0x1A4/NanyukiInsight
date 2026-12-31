from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    UNIT_CHOICES = [
        ("kg", "Kilogram (kg)"),
        ("g", "Gram (g)"),
        ("L", "Litre (L)"),
        ("ml", "Millilitre (ml)"),
        ("piece", "Piece"),
        ("packet", "Packet"),
        ("pair", "Pair"),
        ("dozen", "Dozen"),
        ("box", "Box"),
    ]

    name = models.CharField(max_length=150)
    brand = models.CharField(max_length=100, blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default="piece")
    size_label = models.CharField(
        max_length=50, blank=True, help_text="e.g., 2kg, 500ml, 96 pages, Size 42"
    )
    allow_fractional = models.BooleanField(
        default=False,
        help_text="Allow decimal quantities such as 0.25kg or 0.5kg for loose goods.",
    )
    buying_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Cost price per unit in KES",
    )
    selling_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Selling price per unit in KES",
    )
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=Decimal("0.000"),
        validators=[MinValueValidator(Decimal("0.000"))],
        help_text="Current stock on hand (supports decimals for loose goods).",
    )
    low_stock_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=Decimal("5.000"),
        validators=[MinValueValidator(Decimal("0.000"))],
        help_text="Alert when stock falls to or below this level.",
    )
    search_keywords = models.CharField(
        max_length=255,
        blank=True,
        help_text="Local/Swahili aliases, comma-separated (e.g., unga, mafuta, sukari, dawa ya meno).",
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "brand", "size_label"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["brand"]),
            models.Index(fields=["is_active", "category"]),
        ]

    @property
    def display_name(self):
        parts = [p for p in (self.brand, self.name, self.size_label) if p]
        return " ".join(parts)

    @property
    def profit_per_unit(self):
        return (self.selling_price - self.buying_price).quantize(Decimal("0.01"))

    @property
    def profit_margin_pct(self):
        if not self.selling_price or self.selling_price <= 0:
            return Decimal("0.0")
        return ((self.profit_per_unit / self.selling_price) * Decimal("100")).quantize(
            Decimal("0.1")
        )

    @property
    def stock_status(self):
        if self.quantity <= 0:
            return "out_of_stock"
        if self.quantity <= self.low_stock_threshold:
            return "low_stock"
        return "in_stock"

    def clean(self):
        if not self.allow_fractional and self.quantity is not None:
            if self.quantity != self.quantity.to_integral_value():
                raise ValidationError(
                    {"quantity": "Whole numbers only unless 'Allow fractional' is enabled."}
                )

    def __str__(self):
        return self.display_name


class StockLog(models.Model):
    REASON_CHOICES = [
        ("restock", "Delivery / Restock"),
        ("sale", "Sale"),
        ("adjustment", "Stock Adjustment"),
        ("damaged", "Damaged / Expired"),
    ]

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="stock_logs"
    )
    change_amount = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        help_text="Positive for incoming stock, negative for sales/deductions.",
    )
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, default="sale")
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Unit buying price (restock) or selling price (sale) in KES.",
    )
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Stock Log"
        verbose_name_plural = "Stock Logs"

    def __str__(self):
        sign = "+" if self.change_amount > 0 else ""
        return f"{self.product.display_name}: {sign}{self.change_amount} ({self.get_reason_display()})"
