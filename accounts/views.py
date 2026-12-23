from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import HealthProfile
from .serializers import ProfileSerializer, SignupSerializer


class SignupView(generics.CreateAPIView):
    serializer_class = SignupSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]          # login required

    def get_object(self):                           # always your own profile
        profile, _ = HealthProfile.objects.get_or_create(user=self.request.user)
        return profile