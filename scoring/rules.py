import re

# Plain Python: no Django here, so it is easy to test
LETTER_SCORE = {"a": 88, "b": 74, "c": 56, "d": 38, "e": 20}

# (points from, points to, best score, worst score) for each letter
FOOD_RANGES = {"a": (-15, 1, 100, 80), "b": (1, 3, 79, 60), "c": (3, 11, 59, 40),
               "d": (11, 19, 39, 20), "e": (19, 40, 19, 0)}
DRINK_RANGES = {"a": (-15, 1, 100, 80), "b": (-15, 2, 79, 60), "c": (2, 6, 59, 40),
                "d": (6, 10, 39, 20), "e": (10, 30, 19, 0)}

NOVA_FACTOR = {1: 1.10, 2: 1.0, 3: 0.95, 4: 0.85}   # more processed = lower

# nutrient: (name, low limit, high limit) per 100 g
LIMITS = {"sugars": ("sugar", 5, 22.5),
          "saturated_fat": ("saturated fat", 1.5, 5),
          "salt": ("salt", 0.3, 1.5)}


def band(score):                      # number to word
    if score is None:
        return "Unknown"
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Mediocre"
    if score >= 20:
        return "Poor"
    return "Bad"


def general_score(product):
    """Return (score out of 100 or None, list of reasons)."""
    nutrition = product.get("nutrition") or {}
    grade = product.get("nutri_score")
    points = product.get("nutri_points")
    reasons = []

    # 1. starting score
    if grade in LETTER_SCORE:
        score = LETTER_SCORE[grade]
        if points is not None:        # place it inside the letter's range
            ranges = DRINK_RANGES if product.get("is_beverage") else FOOD_RANGES
            start, end, top, bottom = ranges[grade]
            position = max(0, min(1, (points - start) / (end - start)))
            score = top - position * (top - bottom)
        reasons.append(f"Nutri-Score {grade.upper()}: starts at {round(score)}")
    elif any(nutrition.get(key) is not None for key in LIMITS):
        score = 65                    # no grade, so estimate from nutrients
        reasons.append("No Nutri-Score, estimated from nutrition")
        for key, (name, low, high) in LIMITS.items():
            value = nutrition.get(key)
            if value is None:
                continue              # unknown is skipped, never treated as 0
            score += -12 if value > high else -4 if value > low else 2
    else:
        return None, ["Not enough data to rate this product"]

    # 2. adjustments
    nova = product.get("nova")
    if nova in NOVA_FACTOR and nova != 2:
        score *= NOVA_FACTOR[nova]
        reasons.append(f"Processing level (NOVA {nova})")

    additives = len(product.get("additives") or [])
    if additives:
        score *= max(0.90, 1 - 0.02 * additives)   # at most 10% off
        reasons.append(f"{additives} additive(s)")

    if "en:organic" in (product.get("labels") or []):
        score *= 1.03
        reasons.append("Organic")

    return max(0, min(100, round(score))), reasons


def insights(product):
    """Plain-language points, only from data we actually have."""
    nutrition = product.get("nutrition") or {}
    watch_out, good_points = [], []

    for key, (name, low, high) in LIMITS.items():
        value = nutrition.get(key)
        if value is None:
            continue
        if value > high:
            watch_out.append(f"High in {name}")
        elif value > low:
            watch_out.append(f"Moderate {name}")
        else:
            good_points.append(f"Low in {name}")

    if product.get("nova") == 4:
        watch_out.append("Ultra-processed")
    if product.get("additives"):
        watch_out.append(f"Contains {len(product['additives'])} additive(s)")
    if (nutrition.get("fiber") or 0) >= 3:
        good_points.append("Source of fibre")
    if (nutrition.get("proteins") or 0) >= 8:
        good_points.append("Good source of protein")

    return {"watch_out": watch_out, "good_points": good_points}


# condition: (nutrient, [(above this, points), ...] highest first)
CONDITIONS = {
    "diabetes": ("sugars", [(10, -15), (5, -7)]),
    "hypertension": ("salt", [(1.5, -15), (0.3, -5)]),
    "heart": ("saturated_fat", [(5, -12), (1.5, -5)]),
    "weight_loss": ("energy_kcal", [(400, -10), (250, -4)]),
}

ALLERGEN_WORDS = {
    "en:milk": ["milk", "whey", "casein", "lactose", "butter", "cheese", "cream",
                "curd", "ghee", "paneer", "khoya"],
    "en:gluten": ["wheat", "barley", "rye", "gluten", "maida", "atta", "semolina"],
    "en:peanuts": ["peanut", "groundnut"],
    "en:nuts": ["almond", "cashew", "walnut", "pistachio", "hazelnut"],
    "en:soybeans": ["soy", "soya", "soybean"],
    "en:eggs": ["egg", "albumen"],
}

# these contain a milk word but no milk
NOT_MILK = ["coconut milk", "soy milk", "soya milk", "almond milk", "cocoa butter",
            "peanut butter", "shea butter", "cream of tartar"]


def find_allergens(text):
    """Return {allergen: word found in the ingredients}."""
    text = (text or "").lower()
    found = {}
    for tag, words in ALLERGEN_WORDS.items():
        searched = text
        if tag == "en:milk":
            for phrase in NOT_MILK:
                searched = searched.replace(phrase, " ")
        for word in words:
            if re.search(rf"\b{word}(s|es)?\b", searched):   # whole words only
                found[tag] = word
                break
    return found


def safety_check(product, profile):
    avoid, warnings = [], []
    detected = find_allergens(product.get("ingredients"))
    wanted = profile.get("allergens") or []

    for tag in wanted:
        name = tag.replace("en:", "")
        if tag in (product.get("allergens") or []) or tag in detected:
            avoid.append(f"Contains or mentions {name}")
        elif tag in (product.get("traces") or []):
            warnings.append(f"May contain {name}")

    if wanted and not product.get("ingredients"):     # missing data is never "ok"
        warnings.append("No ingredient list, allergies not fully checked")

    if profile.get("vegetarian"):
        tags = product.get("diet_tags") or []
        if "en:non-vegetarian" in tags:
            avoid.append("Not vegetarian")
        elif "en:vegetarian" not in tags:
            warnings.append("Could not confirm it is vegetarian")

    level = "avoid" if avoid else "warning" if warnings else "ok"
    return {"level": level, "alerts": avoid + warnings}


def rate_product(product, profile=None):
    general, reasons = general_score(product)
    score, safety, unchecked = general, None, []

    if profile:
        nutrition = product.get("nutrition") or {}
        for condition in profile.get("conditions") or []:
            if score is None or condition not in CONDITIONS:
                continue
            key, tiers = CONDITIONS[condition]
            value = nutrition.get(key)
            if value is None:
                unchecked.append(condition)
                continue
            points = next((p for above, p in tiers if value > above), 0)
            score = max(0, score + points)
            if points:
                reasons.append(f"{condition}: {points}")
        safety = safety_check(product, profile)

    label = band(score)
    if safety and safety["level"] == "avoid":         # safety overrides score
        score, label = 0, "Avoid"

    return {"general_score": general, "score": score, "band": label,
            "reasons": reasons, "safety": safety, "unchecked": unchecked,
            **insights(product)}