from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from scoring.rules import ALLERGEN_WORDS, CONDITIONS
from .models import HealthProfile


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)   # never sent back

    class Meta:
        model = User
        fields = ["username", "password"]

    def validate_password(self, value):
        validate_password(value)                        # reject weak passwords
        return value

    def create(self, data):
        return User.objects.create_user(**data)         # hashes the password


class ProfileSerializer(serializers.ModelSerializer):
    conditions = serializers.ListField(                 # only allowed values
        child=serializers.ChoiceField(choices=list(CONDITIONS)), required=False)
    allergens = serializers.ListField(
        child=serializers.ChoiceField(choices=list(ALLERGEN_WORDS)), required=False)

    class Meta:
        model = HealthProfile
        fields = ["conditions", "allergens", "vegetarian"]