from django.urls import path
from . import views

urlpatterns = [
    path("products/<str:barcode>/", views.product_detail),
]