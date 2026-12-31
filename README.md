# Nanyuki General Insight

Inventory, Progressive Suggestive Search & Stock Management app for Kenyan general shops (*duka*), built with Django, Django REST Framework, `django-filter`, SQLite, and lightweight Vanilla JS.

## Core Features
- **Fractional quantities** for loose goods (e.g., `0.25 kg` rice, `0.5 kg` sugar, `ndengu`).
- **Buying vs. selling price tracking** with automatic profit-per-unit (KES) and margin % calculations.
- **Quick Record Sale** (`-1`, `-0.5`, `-0.25`, or custom quantity) directly from search results and the autocomplete dropdown, atomically deducting stock and logging a `StockLog` entry.
- **Progressive suggestive search** with Swahili/local alias matching (`unga`, `mafuta`, `sukari`, `dawa ya meno`, `kasuku`, `ndengu`, etc.).
- **Restock workflow** (`POST /api/products/<id>/restock/`) with optional buying price update and automatic audit log.
- **Live KPI summary** (`GET /api/summary/`) showing active products, low stock, out of stock, today's revenue, and today's profit.
- **Activity Log drawer** displaying recent `StockLog` entries.
- **Branded Django Admin** with inline editing (`buying_price`, `selling_price`, `quantity`), color-coded status badges, profit display, and `StockLogInline`.

## Quick Start

```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\nanyuki_general_insight
.\venv\Scripts\activate
python manage.py runserver
```

- **Shop Interface:** `http://127.0.0.1:8000/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`
- **API Root:** `http://127.0.0.1:8000/api/`

Create a superuser anytime with:
```powershell
python manage.py createsuperuser
```
