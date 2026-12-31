import base64
import json
import os
import re
import urllib.error
import urllib.request
from decimal import Decimal
from difflib import SequenceMatcher

GEMINI_MODEL = os.environ.get("GEMINI_VISION_MODEL", "gemini-2.5-flash")


class ScannerError(Exception):
    """Raised when Gemini Vision extraction fails or is misconfigured."""


def _normalize(text: str) -> str:
    if not text:
        return ""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _score_product_match(extracted: dict, product) -> int:
    """Return a 0-100 confidence score matching an extracted label item to a Product."""
    raw_name = extracted.get("raw_name") or ""
    brand = extracted.get("brand") or ""
    size_label = extracted.get("size_label") or ""

    query_text = _normalize(f"{brand} {raw_name} {size_label}")
    if not query_text:
        return 0

    candidate_primary = _normalize(f"{product.brand} {product.name} {product.size_label}")
    candidate_alt = _normalize(f"{product.name} {product.brand} {product.size_label} {product.search_keywords}")

    seq_score = max(
        SequenceMatcher(None, query_text, candidate_primary).ratio(),
        SequenceMatcher(None, _normalize(raw_name), _normalize(product.name)).ratio(),
    )

    query_tokens = set(query_text.split())
    candidate_tokens = set(candidate_alt.split())
    token_overlap = len(query_tokens & candidate_tokens) / max(len(query_tokens), 1)

    # Slight boost when size label matches directly (e.g. "2kg", "500ml", "1l")
    size_bonus = 0.0
    norm_ext_size = _normalize(size_label).replace(" ", "")
    norm_prod_size = _normalize(product.size_label).replace(" ", "")
    if norm_ext_size and norm_prod_size and (norm_ext_size == norm_prod_size or norm_ext_size in norm_prod_size):
        size_bonus = 0.12

    combined = (0.50 * seq_score) + (0.50 * token_overlap) + size_bonus
    return max(0, min(100, round(combined * 100)))


def match_items_to_inventory(extracted_items: list, products_qs) -> list:
    """Match each extracted item to the best Product in inventory."""
    products = list(products_qs)
    matched = []
    for item in extracted_items:
        best_product = None
        best_score = 0
        for p in products:
            score = _score_product_match(item, p)
            if score > best_score:
                best_score = score
                best_product = p

        qty = item.get("quantity", 1)
        try:
            qty_dec = Decimal(str(qty))
            if qty_dec <= 0:
                qty_dec = Decimal("1")
        except Exception:
            qty_dec = Decimal("1")

        unit_price = item.get("unit_price")
        if unit_price is not None:
            try:
                unit_price = str(Decimal(str(unit_price)).quantize(Decimal("0.01")))
            except Exception:
                unit_price = None

        matched.append(
            {
                "raw_name": item.get("raw_name", ""),
                "brand": item.get("brand", ""),
                "size_label": item.get("size_label", ""),
                "quantity": str(qty_dec.normalize()),
                "unit_price": unit_price,
                "matched_product_id": best_product.id if best_product and best_score >= 30 else None,
                "matched_product_name": best_product.display_name if best_product and best_score >= 30 else None,
                "matched_unit": best_product.unit if best_product and best_score >= 30 else "",
                "current_stock": str(best_product.quantity) if best_product and best_score >= 30 else None,
                "confidence": best_score,
            }
        )
    return matched


def extract_stock_from_image(image_bytes: bytes, mime_type: str, mode: str = "auto") -> dict:
    """Send an image to Gemini Vision API and extract structured stock items."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ScannerError(
            "GEMINI_API_KEY is not configured. Set it in your environment before scanning."
        )

    mode_hint = {
        "single_label": "The image shows a single product label or package. Extract that 1 item (quantity defaults to 1 unless a count like 'x12' or '24 pcs' is visible).",
        "delivery_note": "The image shows a supplier delivery note, invoice, or handwritten/printed list. Extract every line item with its quantity and unit price if visible.",
        "auto": "Determine whether the image is a single product label or a supplier delivery note/invoice, and extract all visible items with their quantities.",
    }.get(mode, "Extract all visible product names, brands, sizes, and quantities.")

    prompt = (
        "You are an inventory assistant for a Kenyan general shop (duka). "
        f"{mode_hint} "
        "Return ONLY valid JSON with this exact schema:\n"
        "{\n"
        '  "source_type": "single_label" | "delivery_note",\n'
        '  "items": [\n'
        "    {\n"
        '      "raw_name": "product name as printed",\n'
        '      "brand": "brand name or empty string",\n'
        '      "size_label": "pack size like 2kg, 500ml, 1L, 96 pages or empty string",\n'
        '      "quantity": 1,\n'
        '      "unit_price": null\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "If no readable product is found, return {\"source_type\": \"single_label\", \"items\": []}."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type or "image/jpeg",
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "response_mime_type": "application/json",
        },
    }

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={api_key}"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise ScannerError(f"Gemini API error ({exc.code}): {body[:200]}") from exc
    except Exception as exc:
        raise ScannerError(f"Failed to reach Gemini Vision API: {exc}") from exc

    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        raise ScannerError("Gemini returned an unexpected response format.") from exc

    if not isinstance(parsed, dict) or not isinstance(parsed.get("items"), list):
        raise ScannerError("Gemini response is missing the 'items' list.")

    return {
        "source_type": parsed.get("source_type", "single_label"),
        "items": parsed["items"],
    }
