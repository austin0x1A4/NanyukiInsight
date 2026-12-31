import django_filters
from django.db.models import F, Q
from .models import Product


class ProductFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name="category__slug", lookup_expr="iexact")
    min_price = django_filters.NumberFilter(field_name="selling_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="selling_price", lookup_expr="lte")
    in_stock = django_filters.BooleanFilter(method="filter_in_stock")
    low_stock = django_filters.BooleanFilter(method="filter_low_stock")
    out_of_stock = django_filters.BooleanFilter(method="filter_out_of_stock")
    q = django_filters.CharFilter(method="filter_search")

    class Meta:
        model = Product
        fields = [
            "category",
            "allow_fractional",
            "is_active",
            "min_price",
            "max_price",
            "in_stock",
            "low_stock",
            "out_of_stock",
            "q",
        ]

    def filter_in_stock(self, queryset, name, value):
        if value is True:
            return queryset.filter(quantity__gt=0)
        if value is False:
            return queryset.filter(quantity__lte=0)
        return queryset

    def filter_low_stock(self, queryset, name, value):
        if value is True:
            return queryset.filter(quantity__gt=0, quantity__lte=F("low_stock_threshold"))
        return queryset

    def filter_out_of_stock(self, queryset, name, value):
        if value is True:
            return queryset.filter(quantity__lte=0)
        return queryset

    def filter_search(self, queryset, name, value):
        query = (value or "").strip()
        if not query:
            return queryset
        terms = query.split()
        for term in terms:
            queryset = queryset.filter(
                Q(name__icontains=term)
                | Q(brand__icontains=term)
                | Q(size_label__icontains=term)
                | Q(search_keywords__icontains=term)
                | Q(category__name__icontains=term)
            )
        return queryset
