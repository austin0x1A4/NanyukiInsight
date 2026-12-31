from decimal import Decimal
from django.core.management.base import BaseCommand
from inventory.models import Category, Product, StockLog


SEED_DATA = [
    # Flour & Cereals
    ("Flour & Cereals", "Maize Flour", "Pembe", "2kg", "packet", False, "135.00", "160.00", "18", "5", "unga, sembe, ugali, mahindi"),
    ("Flour & Cereals", "Maize Flour", "Jogoo", "1kg", "packet", False, "72.00", "85.00", "4", "6", "unga, sembe, ugali, mahindi"),
    ("Flour & Cereals", "Wheat Flour", "Exe", "2kg", "packet", False, "170.00", "195.00", "12", "4", "unga ya ngano, chapati, mandazi"),
    ("Flour & Cereals", "Wheat Flour", "Ajab", "1kg", "packet", False, "88.00", "105.00", "10", "5", "unga ya ngano, chapati"),
    ("Flour & Cereals", "Pishori Rice (Loose)", "Mwea", "per kg", "kg", True, "165.00", "200.00", "24.5", "5", "mchele, rice, loose"),
    ("Flour & Cereals", "Sugar (Loose)", "Kabras", "per kg", "kg", True, "132.00", "155.00", "18.25", "5", "sukari, sugar, loose"),
    ("Flour & Cereals", "Table Salt", "Kensalt", "500g", "packet", False, "22.00", "30.00", "22", "6", "chumvi, salt"),
    ("Flour & Cereals", "Green Grams (Loose)", "Local", "per kg", "kg", True, "140.00", "175.00", "9.5", "3", "ndengu, pojo, loose"),
    # Oils & Fats
    ("Oils & Fats", "Cooking Oil", "Elianto", "1L", "L", False, "265.00", "310.00", "8", "3", "mafuta, oil, kupika"),
    ("Oils & Fats", "Cooking Oil", "Fresh Fri", "500ml", "ml", False, "140.00", "165.00", "14", "4", "mafuta, oil, kupika"),
    ("Oils & Fats", "Cooking Fat", "Kasuku", "500g", "g", False, "125.00", "150.00", "3", "5", "mafuta, kasuku, fat"),
    ("Oils & Fats", "Cooking Fat", "Kimbo", "250g", "g", False, "68.00", "85.00", "16", "5", "mafuta, kimbo, fat"),
    # Personal Care & Household
    ("Personal Care & Household", "Toothpaste", "Colgate", "100ml", "piece", False, "115.00", "140.00", "15", "4", "dawa ya meno, toothpaste"),
    ("Personal Care & Household", "Toothpaste", "Close-Up", "50ml", "piece", False, "62.00", "80.00", "2", "5", "dawa ya meno, toothpaste"),
    ("Personal Care & Household", "Bar Soap", "Menengai", "1 bar", "piece", False, "145.00", "170.00", "20", "6", "sabuni, bar soap, kipande"),
    ("Personal Care & Household", "Washing Powder", "Omo", "500g", "packet", False, "165.00", "195.00", "11", "4", "sabuni ya unga, detergent"),
    ("Personal Care & Household", "Safety Matches", "Rhino", "1 box", "box", False, "3.50", "5.00", "45", "10", "kiberiti, matches"),
    # Beverages & Breakfast
    ("Beverages & Breakfast", "Tea Leaves", "Ketepa", "100g", "packet", False, "52.00", "65.00", "16", "5", "majani chai, tea"),
    ("Beverages & Breakfast", "Long-Life Milk", "Brookside", "500ml", "packet", False, "55.00", "65.00", "24", "8", "maziwa, milk"),
    ("Beverages & Breakfast", "Margarine", "Blue Band", "250g", "g", False, "95.00", "115.00", "7", "3", "siagi, blue band, margarine"),
    ("Beverages & Breakfast", "White Bread", "Broadways", "400g", "piece", False, "58.00", "65.00", "0", "4", "mkate, bread"),
    # Stationery
    ("Stationery", "Exercise Book", "Kartasi", "96 pages", "piece", False, "35.00", "50.00", "30", "10", "daftari, kitabu, book"),
    ("Stationery", "Ballpoint Pen (Blue)", "Bic", "Single", "piece", False, "10.00", "15.00", "50", "15", "kalamu, biro, pen"),
    ("Stationery", "HB Pencil", "Staedtler", "Single", "piece", False, "8.00", "15.00", "28", "10", "penseli, pencil"),
    # Footwear & Misc
    ("Footwear & Misc", "Open Sandals", "Bata", "Size 42", "pair", False, "380.00", "480.00", "5", "2", "ndara, slippers, sandals, viatu"),
    ("Footwear & Misc", "Gumboots", "Bata", "Size 43", "pair", False, "650.00", "850.00", "3", "2", "gumboots, viatu vya mvua"),
    ("Footwear & Misc", "Plastic Basin", "Kenpoly", "Medium", "piece", False, "140.00", "190.00", "9", "3", "beseni, basin, bucket"),
]


class Command(BaseCommand):
    help = "Seed Nanyuki General Insight with sample Kenyan general shop (duka) products."

    def handle(self, *args, **options):
        created_count = 0
        for cat_name, name, brand, size_label, unit, allow_frac, buy, sell, qty, low, kw in SEED_DATA:
            category, _ = Category.objects.get_or_create(name=cat_name)
            product, created = Product.objects.get_or_create(
                name=name,
                brand=brand,
                size_label=size_label,
                defaults={
                    "category": category,
                    "unit": unit,
                    "allow_fractional": allow_frac,
                    "buying_price": Decimal(buy),
                    "selling_price": Decimal(sell),
                    "quantity": Decimal(qty),
                    "low_stock_threshold": Decimal(low),
                    "search_keywords": kw,
                },
            )
            if created:
                created_count += 1
                if product.quantity > 0:
                    StockLog.objects.create(
                        product=product,
                        change_amount=product.quantity,
                        reason="restock",
                        unit_price=product.buying_price,
                        note="Initial opening stock",
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {created_count} new products added ({Product.objects.count()} total)."
            )
        )
