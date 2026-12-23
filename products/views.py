import requests
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import ProductSerializer
from .services import get_product
from scoring.rules import rate_product


@api_view(["GET"])
def product_detail(request, barcode):
    if not (barcode.isdigit() and 8 <= len(barcode) <= 14):
        return Response({"error": "Barcode must be 8 to 14 digits."}, status=400)
    try:
        product = get_product(barcode)
    except (requests.RequestException, ValueError):
        return Response({"error": "Could not reach Open Food Facts."}, status=502)
    if product is None:
        return Response({"error": "Product not found."}, status=404)
    profile = None
    if request.user.is_authenticated:
        saved = getattr(request.user, "health_profile", None)
        if saved:
            profile = {"conditions": saved.conditions, "allergens": saved.allergens,
                       "vegetarian": saved.vegetarian}

    rating = rate_product(ProductSerializer(product).data, profile)

    # save the GENERAL score only, because the product is shared by all users
    if product.general_score != rating["general_score"]:
        product.general_score = rating["general_score"]
        product.save()

    return Response({"product": ProductSerializer(product).data, "rating": rating})