from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, ProductViewSet, StockLogViewSet, summary_view

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("stock-logs", StockLogViewSet, basename="stock-log")

urlpatterns = [
    path("summary/", summary_view, name="inventory-summary"),
    path("", include(router.urls)),
]
