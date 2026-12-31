from decimal import Decimal
from django.db import transaction
from django.db.models import Case, DecimalField, F, IntegerField, Q, Sum, Value, When
from django.shortcuts import render
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from .filters import ProductFilter
from .models import Category, Product, StockLog
from .scanner import ScannerError, extract_stock_from_image, match_items_to_inventory
from .serializers import (
    CategorySerializer,
    ProductSerializer,
    ProductSuggestSerializer,
    QuickSaleSerializer,
    RestockSerializer,
    StockLogSerializer,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allow anyone to read; require staff for write operations."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


def home_view(request):
    """Serve the lightweight Nanyuki General Insight frontend."""
    return render(
        request,
        "inventory/index.html",
        {
            "is_staff": bool(request.user.is_authenticated and request.user.is_staff),
            "is_superuser": bool(request.user.is_authenticated and request.user.is_superuser),
        },
    )


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None


class StockLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockLog.objects.select_related("product").all()
    serializer_class = StockLogSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ["product", "reason"]


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    filterset_class = ProductFilter
    permission_classes = [IsAdminOrReadOnly]
    ordering_fields = ["name", "selling_price", "buying_price", "quantity", "updated_at"]
    ordering = ["name", "brand", "size_label"]

    def get_queryset(self):
        return Product.objects.select_related("category").filter(is_active=True)

    @action(detail=False, methods=["get"], url_path="suggest", permission_classes=[permissions.AllowAny])
    def suggest(self, request):
        """Fast progressive autocomplete returning top 10 ranked matches."""
        q = (request.query_params.get("q") or "").strip()
        qs = self.get_queryset()
        if not q:
            return Response([])

        filtered = qs.filter(
            Q(name__icontains=q)
            | Q(brand__icontains=q)
            | Q(size_label__icontains=q)
            | Q(search_keywords__icontains=q)
            | Q(category__name__icontains=q)
        ).annotate(
            rank=Case(
                When(name__istartswith=q, then=Value(1)),
                When(brand__istartswith=q, then=Value(2)),
                When(search_keywords__istartswith=q, then=Value(3)),
                When(name__icontains=q, then=Value(4)),
                When(brand__icontains=q, then=Value(5)),
                default=Value(6),
                output_field=IntegerField(),
            )
        ).order_by("rank", "name", "brand", "size_label")[:10]

        return Response(ProductSuggestSerializer(filtered, many=True).data)

    @action(detail=True, methods=["post"], url_path="sell", permission_classes=[permissions.IsAdminUser])
    def sell(self, request, pk=None):
        """Quick Record Sale: atomically deduct stock and log sale."""
        serializer = QuickSaleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        qty = serializer.validated_data["quantity"]
        note = serializer.validated_data.get("note", "")

        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk, is_active=True)

            if not product.allow_fractional and qty != qty.to_integral_value():
                return Response(
                    {"detail": f"'{product.display_name}' only allows whole-unit quantities."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if product.quantity < qty:
                return Response(
                    {
                        "detail": (
                            f"Insufficient stock for '{product.display_name}'. "
                            f"Available: {product.quantity} {product.unit}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            unit_price = serializer.validated_data.get("unit_price", product.selling_price)
            product.quantity = (product.quantity - qty).quantize(Decimal("0.001"))
            product.save(update_fields=["quantity", "updated_at"])

            log = StockLog.objects.create(
                product=product,
                change_amount=-qty,
                reason="sale",
                unit_price=unit_price,
                note=note or "Quick sale from search interface",
            )

        return Response(
            {
                "product": ProductSerializer(product).data,
                "log": StockLogSerializer(log).data,
                "sale_total": str((unit_price * qty).quantize(Decimal("0.01"))),
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="restock", permission_classes=[permissions.IsAdminUser])
    def restock(self, request, pk=None):
        """Add incoming deliveries and automatically record a StockLog entry."""
        serializer = RestockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        qty = serializer.validated_data["quantity"]
        new_buying_price = serializer.validated_data.get("buying_price")
        note = serializer.validated_data.get("note", "")

        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk, is_active=True)

            if not product.allow_fractional and qty != qty.to_integral_value():
                return Response(
                    {"detail": f"'{product.display_name}' only allows whole-unit quantities."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            product.quantity = (product.quantity + qty).quantize(Decimal("0.001"))
            update_fields = ["quantity", "updated_at"]
            if new_buying_price is not None:
                product.buying_price = new_buying_price
                update_fields.append("buying_price")
            product.save(update_fields=update_fields)

            log = StockLog.objects.create(
                product=product,
                change_amount=qty,
                reason="restock",
                unit_price=product.buying_price,
                note=note or "Incoming stock delivery",
            )

        return Response(
            {
                "product": ProductSerializer(product).data,
                "log": StockLogSerializer(log).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="scan-extract",
        permission_classes=[permissions.IsAdminUser],
        parser_classes=[MultiPartParser, FormParser],
    )
    def scan_extract(self, request):
        """Extract product names & quantities from a label or delivery note via Gemini Vision."""
        image = request.FILES.get("image")
        if not image:
            return Response(
                {"detail": "Please upload or capture an image file."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if image.size > 10 * 1024 * 1024:
            return Response(
                {"detail": "Image is too large (max 10 MB)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        mode = request.data.get("mode", "auto")
        try:
            extracted = extract_stock_from_image(
                image.read(), image.content_type or "image/jpeg", mode=mode
            )
        except ScannerError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        matched_items = match_items_to_inventory(extracted["items"], self.get_queryset())
        return Response(
            {
                "source_type": extracted["source_type"],
                "items": matched_items,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="scan-confirm",
        permission_classes=[permissions.IsAdminUser],
        parser_classes=[JSONParser],
    )
    def scan_confirm(self, request):
        """Atomically restock multiple confirmed items matched from a scan."""
        items = request.data.get("items")
        if not isinstance(items, list) or not items:
            return Response(
                {"detail": "Provide a non-empty 'items' list to restock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        updated = []
        errors = []
        with transaction.atomic():
            for idx, item in enumerate(items):
                product_id = item.get("product_id")
                raw_qty = item.get("quantity")
                raw_price = item.get("buying_price")
                note = (item.get("note") or "Added via AI stock scan").strip()[:255]

                try:
                    qty = Decimal(str(raw_qty))
                    if qty <= 0:
                        raise ValueError()
                except Exception:
                    errors.append(f"Row {idx + 1}: invalid quantity.")
                    continue

                try:
                    product = Product.objects.select_for_update().get(pk=product_id, is_active=True)
                except Product.DoesNotExist:
                    errors.append(f"Row {idx + 1}: product not found.")
                    continue

                if not product.allow_fractional and qty != qty.to_integral_value():
                    errors.append(
                        f"Row {idx + 1}: '{product.display_name}' only allows whole-unit quantities."
                    )
                    continue

                update_fields = ["quantity", "updated_at"]
                # Only superusers may overwrite buying_price during scan confirmation.
                if request.user.is_superuser and raw_price not in (None, ""):
                    try:
                        bp = Decimal(str(raw_price))
                        if bp >= 0:
                            product.buying_price = bp.quantize(Decimal("0.01"))
                            update_fields.append("buying_price")
                    except Exception:
                        pass

                product.quantity = (product.quantity + qty).quantize(Decimal("0.001"))
                product.save(update_fields=update_fields)
                StockLog.objects.create(
                    product=product,
                    change_amount=qty,
                    reason="restock",
                    unit_price=product.buying_price,
                    note=note,
                )
                updated.append(
                    {
                        "id": product.id,
                        "display_name": product.display_name,
                        "added": str(qty),
                        "new_quantity": str(product.quantity),
                        "unit": product.unit,
                    }
                )

            if errors and not updated:
                return Response(
                    {"detail": " ".join(errors), "errors": errors},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return Response(
            {
                "updated_count": len(updated),
                "updated": updated,
                "errors": errors,
            },
            status=status.HTTP_200_OK,
        )


@api_view(["GET"])
def summary_view(request):
    """Dashboard KPI summary for stock levels, valuation, and today's sales."""
    products = Product.objects.filter(is_active=True)
    total_products = products.count()
    out_of_stock_count = products.filter(quantity__lte=0).count()
    low_stock_count = products.filter(quantity__gt=0, quantity__lte=F("low_stock_threshold")).count()

    stock_cost_value = products.aggregate(
        total=Sum(F("quantity") * F("buying_price"), output_field=DecimalField(max_digits=14, decimal_places=2))
    )["total"] or Decimal("0.00")
    stock_retail_value = products.aggregate(
        total=Sum(F("quantity") * F("selling_price"), output_field=DecimalField(max_digits=14, decimal_places=2))
    )["total"] or Decimal("0.00")

    today = timezone.localdate()
    today_sales = StockLog.objects.filter(reason="sale", created_at__date=today).select_related("product")
    today_revenue = Decimal("0.00")
    today_profit = Decimal("0.00")
    for log in today_sales:
        qty_sold = abs(log.change_amount)
        sp = log.unit_price if log.unit_price is not None else log.product.selling_price
        today_revenue += sp * qty_sold
        today_profit += (sp - log.product.buying_price) * qty_sold

    return Response(
        {
            "total_products": total_products,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "stock_cost_value": str(stock_cost_value.quantize(Decimal("0.01"))),
            "stock_retail_value": str(stock_retail_value.quantize(Decimal("0.01"))),
            "today_sales_count": today_sales.count(),
            "today_revenue": str(today_revenue.quantize(Decimal("0.01"))),
            "today_profit": str(today_profit.quantize(Decimal("0.01"))),
        }
    )
