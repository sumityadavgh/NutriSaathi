from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from . import views

urlpatterns = [
    path("auth/signup/", views.SignupView.as_view()),
    path("auth/login/", TokenObtainPairView.as_view()),   # returns the token
    path("profile/", views.ProfileView.as_view()),
]