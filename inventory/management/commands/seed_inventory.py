from decimal import Decimal
from django.core.management.base import BaseCommand
from inventory.models import Category, Product, StockLog


SEED_DATA = [
    # Household & Cleaning
    ("Household & Cleaning", "Matchboxes (60 sticks)", "Kifaru Kubwa", "60 sticks", "box", False, "3.50", "5.00", "20", "5", "kiberiti, kibiriti, matches, kifaru"),
    ("Household & Cleaning", "Steelwool (30 pcs)", "Sokoni", "30 pcs", "packet", False, "180.00", "220.00", "5", "2", "stiliwuli, steel wool, scrubber, sokoni"),
    ("Household & Cleaning", "Hand Napkins (12 pcs)", "UMA", "12 pcs", "packet", False, "120.00", "150.00", "10", "3", "napkins, serviettes, uma"),
    ("Household & Cleaning", "Soft Serviettes", "Fau", "1 pack", "packet", False, "45.00", "60.00", "15", "5", "serviettes, tissue, fau"),
    ("Household & Cleaning", "Paper Towels / Serviettes", "Toasty", "1 pack", "packet", False, "65.00", "85.00", "12", "4", "toasty, toat, paper towel, serviettes"),
    ("Household & Cleaning", "Toilet Rolls (2-ply)", "Dawn", "1 roll", "piece", False, "30.00", "40.00", "24", "8", "toilet paper, tissue, tishu, dawn"),
    ("Household & Cleaning", "60W Bulb", "Osram", "60W", "piece", False, "55.00", "80.00", "10", "3", "taa, bulb, globe, osram"),
    ("Household & Cleaning", "Black Padlock with Keys", "Generic", "Medium", "piece", False, "150.00", "220.00", "6", "2", "kufuli, padlock, lock, funguo"),
    # Flour, Oils & Food
    ("Flour, Oils & Food", "Cooking Oil", "Postman", "1L", "L", False, "240.00", "280.00", "10", "3", "mafuta, kupika, oil, postman"),
    ("Flour, Oils & Food", "Premium Wheat Flour", "Raha", "2kg", "packet", False, "165.00", "190.00", "12", "4", "unga, unga ya ngano, chapati, raha"),
    ("Flour, Oils & Food", "Wheat Flour (Laini)", "Dola", "2kg", "packet", False, "160.00", "185.00", "12", "4", "unga, unga ya ngano, laini, dola"),
    ("Flour, Oils & Food", "Koko Coffee Biscuits", "Sunveat", "33g", "packet", False, "15.00", "20.00", "30", "10", "biskuti, biscuits, koko, coffee, sunveat"),
    ("Flour, Oils & Food", "Empty Returnable Glass Soda Bottles", "Krest / Fanta", "300ml", "piece", False, "15.00", "25.00", "24", "6", "chupa, soda, bottle, krest, fanta, glass"),
    # Personal Care
    ("Personal Care", "Sanitary Pads", "My Girl", "1 pack", "packet", False, "65.00", "85.00", "15", "5", "pads, sanitary, sodo, my girl"),
    ("Personal Care", "Sanitary Pads", "Sunny Girl", "1 pack", "packet", False, "65.00", "85.00", "15", "5", "pads, sanitary, sodo, sunny girl"),
    ("Personal Care", "Shoe Cream (Black)", "Smaton", "70g", "piece", False, "95.00", "130.00", "10", "3", "rangi ya viatu, polish, kiwi, shoe cream, smaton"),
    # Clothing & Accessories
    ("Clothing & Accessories", "Baby/Toddler Clothing (Pink/Blue/White)", "Assorted", "Assorted", "piece", False, "150.00", "250.00", "12", "3", "nguo za mtoto, baby, toddler, pink, blue, white"),
    ("Clothing & Accessories", "White Cloth / Towel (Black & Gold Border)", "Assorted", "1 piece", "piece", False, "120.00", "180.00", "8", "2", "taulo, towel, kitambaa, white, gold, black"),
    ("Clothing & Accessories", "Assorted Baby/Kids' Socks", "Assorted", "1 pair", "pair", False, "35.00", "60.00", "20", "5", "soksi, socks, baby, kids"),
    ("Clothing & Accessories", "Women's Underwear / Briefs (8217)", "8217", "Assorted", "piece", False, "70.00", "120.00", "18", "5", "chupi, briefs, underwear, women, 8217"),
    ("Clothing & Accessories", "Hair Scrunchies / Ties", "Assorted", "1 piece", "piece", False, "10.00", "20.00", "30", "10", "nywele, scrunchie, hair tie, band"),
    ("Clothing & Accessories", "Assorted Beaded Bracelets", "Assorted", "1 piece", "piece", False, "30.00", "60.00", "20", "5", "bangili, shanga, bracelet, beads"),
    # Crafts, Sewing & Party
    ("Crafts, Sewing & Party", "Sewing Thread Cones", "Assorted", "1 cone", "piece", False, "45.00", "70.00", "15", "4", "uzi, thread, sewing, kushona, cone"),
    ("Crafts, Sewing & Party", "Plastic Balloon Sticks / Stems", "Assorted", "1 pack", "packet", False, "50.00", "80.00", "10", "3", "puto, balloon, stick, stem, party"),
]


class Command(BaseCommand):
    help = "Seed Nanyuki General Insight with the shop's real inventory items."

    def add_arguments(self, parser):
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Delete existing products, categories, and stock logs before seeding.",
        )

    def handle(self, *args, **options):
        if options["replace"]:
            StockLog.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING("Cleared existing inventory data."))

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
