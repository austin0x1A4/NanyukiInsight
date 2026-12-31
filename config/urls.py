from django.contrib import admin
from django.urls import include, path
from inventory.views import home_view

admin.site.site_header = "Nanyuki General Insight — Admin"
admin.site.site_title = "Nanyuki General Insight"
admin.site.index_title = "Inventory & Stock Management"

urlpatterns = [
    path("", home_view, name="home"),
    path("admin/", admin.site.urls),
    path("api/", include("inventory.urls")),
]
