from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Category, Product, StockLog
from .scanner import match_items_to_inventory


class InventoryAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.cat = Category.objects.create(name="Flour & Cereals")
        self.sugar = Product.objects.create(
            name="Sugar (Loose)",
            brand="Kabras",
            category=self.cat,
            unit="kg",
            size_label="per kg",
            allow_fractional=True,
            buying_price=Decimal("130.00"),
            selling_price=Decimal("155.00"),
            quantity=Decimal("10.000"),
            low_stock_threshold=Decimal("3.000"),
            search_keywords="sukari, sugar, loose",
        )
        self.flour = Product.objects.create(
            name="Maize Flour",
            brand="Pembe",
            category=self.cat,
            unit="packet",
            size_label="2kg",
            allow_fractional=False,
            buying_price=Decimal("135.00"),
            selling_price=Decimal("160.00"),
            quantity=Decimal("2.000"),
            low_stock_threshold=Decimal("5.000"),
            search_keywords="unga, sembe, ugali",
        )

    def test_profit_and_margin_calculation(self):
        self.assertEqual(self.sugar.profit_per_unit, Decimal("25.00"))
        self.assertEqual(self.sugar.profit_margin_pct, Decimal("16.1"))
        self.assertEqual(self.flour.stock_status, "low_stock")

    def test_suggest_endpoint_supports_swahili_alias(self):
        res = self.client.get("/api/products/suggest/?q=unga")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], self.flour.id)

    def test_quick_sale_fractional_and_log(self):
        User = get_user_model()
        staff = User.objects.create_user("staff1", "s1@example.com", "pass1234", is_staff=True)
        self.client.force_authenticate(user=staff)
        res = self.client.post(f"/api/products/{self.sugar.id}/sell/", {"quantity": "0.5"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.sugar.refresh_from_db()
        self.assertEqual(self.sugar.quantity, Decimal("9.500"))
        self.assertEqual(res.data["sale_total"], "77.50")
        self.assertEqual(StockLog.objects.filter(product=self.sugar, reason="sale").count(), 1)

    def test_reject_fractional_sale_on_whole_item(self):
        User = get_user_model()
        staff = User.objects.create_user("staff2", "s2@example.com", "pass1234", is_staff=True)
        self.client.force_authenticate(user=staff)
        res = self.client.post(f"/api/products/{self.flour.id}/sell/", {"quantity": "0.5"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_reject_oversell(self):
        User = get_user_model()
        staff = User.objects.create_user("staff3", "s3@example.com", "pass1234", is_staff=True)
        self.client.force_authenticate(user=staff)
        res = self.client.post(f"/api/products/{self.flour.id}/sell/", {"quantity": "5"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_restock_updates_quantity_and_buying_price(self):
        User = get_user_model()
        staff = User.objects.create_user("staff4", "s4@example.com", "pass1234", is_staff=True)
        self.client.force_authenticate(user=staff)
        res = self.client.post(
            f"/api/products/{self.flour.id}/restock/",
            {"quantity": "10", "buying_price": "140.00"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.flour.refresh_from_db()
        self.assertEqual(self.flour.quantity, Decimal("12.000"))
        self.assertEqual(self.flour.buying_price, Decimal("140.00"))
        self.assertEqual(StockLog.objects.filter(product=self.flour, reason="restock").count(), 1)

    def test_filters_and_summary(self):
        res = self.client.get("/api/products/?low_stock=true")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)

        summary = self.client.get("/api/summary/")
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.data["total_products"], 2)
        self.assertEqual(summary.data["low_stock_count"], 1)

    def test_fuzzy_match_inventory(self):
        extracted = [
            {"raw_name": "Maize Meal", "brand": "Pembe", "size_label": "2kg", "quantity": 10},
        ]
        matched = match_items_to_inventory(extracted, Product.objects.all())
        self.assertEqual(matched[0]["matched_product_id"], self.flour.id)
        self.assertGreaterEqual(matched[0]["confidence"], 60)

    def test_scan_endpoints_require_admin(self):
        img = SimpleUploadedFile("label.jpg", b"fake-image-bytes", content_type="image/jpeg")
        res = self.client.post("/api/products/scan-extract/", {"image": img}, format="multipart")
        self.assertIn(res.status_code, (401, 403))

        res2 = self.client.post("/api/products/scan-confirm/", {"items": []}, format="json")
        self.assertIn(res2.status_code, (401, 403))

    @patch("inventory.views.extract_stock_from_image")
    def test_scan_extract_and_confirm_as_admin(self, mock_extract):
        User = get_user_model()
        admin_user = User.objects.create_superuser("admin", "admin@example.com", "pass1234")
        self.client.force_authenticate(user=admin_user)

        mock_extract.return_value = {
            "source_type": "delivery_note",
            "items": [
                {"raw_name": "Maize Flour", "brand": "Pembe", "size_label": "2kg", "quantity": 6},
                {"raw_name": "Sugar", "brand": "Kabras", "size_label": "kg", "quantity": 2.5},
            ],
        }
        img = SimpleUploadedFile("note.jpg", b"fake-image-bytes", content_type="image/jpeg")
        extract_res = self.client.post("/api/products/scan-extract/", {"image": img}, format="multipart")
        self.assertEqual(extract_res.status_code, 200)
        self.assertEqual(extract_res.data["source_type"], "delivery_note")
        self.assertEqual(len(extract_res.data["items"]), 2)

        confirm_res = self.client.post(
            "/api/products/scan-confirm/",
            {
                "items": [
                    {"product_id": self.flour.id, "quantity": "6"},
                    {"product_id": self.sugar.id, "quantity": "2.5"},
                ]
            },
            format="json",
        )
        self.assertEqual(confirm_res.status_code, 200)
        self.assertEqual(confirm_res.data["updated_count"], 2)
        self.flour.refresh_from_db()
        self.sugar.refresh_from_db()
        self.assertEqual(self.flour.quantity, Decimal("8.000"))
        self.assertEqual(self.sugar.quantity, Decimal("12.500"))
        self.assertEqual(StockLog.objects.filter(reason="restock").count(), 2)

    def test_staff_can_scan_confirm_qty_but_cannot_change_buying_price(self):
        User = get_user_model()
        staff_user = User.objects.create_user("attendant", "attendant@example.com", "pass1234", is_staff=True)
        self.client.force_authenticate(user=staff_user)

        original_price = self.flour.buying_price
        res = self.client.post(
            "/api/products/scan-confirm/",
            {"items": [{"product_id": self.flour.id, "quantity": "4", "buying_price": "999.00"}]},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.flour.refresh_from_db()
        self.assertEqual(self.flour.quantity, Decimal("6.000"))
        self.assertEqual(self.flour.buying_price, original_price)
