import requests
from .models import Product


def number(value):                       # clean number, or None if unknown
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def get_product(barcode):
    
    # 1. check our own database first
    product = Product.objects.filter(barcode=barcode).first()
    if product:
        return product

    # 2. reqest Open Food Facts
    response = requests.get(
        f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json",
        headers={"User-Agent": "FoodScan/1.0 (student project)"},
        timeout=8,                       # don't wait forever
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()          # raise an error on other failures
    body = response.json()
    if body.get("status") != 1:          # 1 means found
        return None

    raw = body["product"]
    n = raw.get("nutriments") or {}
    nutrition = {
        "energy_kcal": number(n.get("energy-kcal_100g")),
        "sugars": number(n.get("sugars_100g")),
        "saturated_fat": number(n.get("saturated-fat_100g")),
        "salt": number(n.get("salt_100g")),
        "fiber": number(n.get("fiber_100g")),
        "proteins": number(n.get("proteins_100g")),
    }
    grade = raw.get("nutriscore_grade")
    grade = grade if grade in ("a", "b", "c", "d", "e") else ""
    nova = number(raw.get("nova_group"))
    points = number(raw.get("nutriscore_score"))

    # nothing to rate: don't save an empty product
    if not grade and nova is None and all(v is None for v in nutrition.values()):
        return None

    categories = raw.get("categories_tags") or []   # ordered broad to specific

    # 3. save it the product
    product, _ = Product.objects.get_or_create(barcode=barcode, defaults={
        "name": (raw.get("product_name") or "Unknown product")[:300],
        "brand": (raw.get("brands") or "")[:300],
        "image_url": raw.get("image_front_url") or "",
        "ingredients": raw.get("ingredients_text") or "",
        "category": categories[-1][:200] if categories else "",
        "parent_category": categories[-2][:200] if len(categories) > 1 else "",
        "is_beverage": (raw.get("nutriscore_data") or {}).get("is_beverage") == 1,
        "nutrition": nutrition,
        "nutri_score": grade,
        "nutri_points": None if points is None else int(points),
        "nova": None if nova is None else int(nova),
        "additives": raw.get("additives_tags") or [],
        "labels": raw.get("labels_tags") or [],
        "allergens": raw.get("allergens_tags") or [],
        "traces": raw.get("traces_tags") or [],
        "diet_tags": raw.get("ingredients_analysis_tags") or [],
    })
    return product