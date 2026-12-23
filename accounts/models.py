from django.conf import settings
from django.db import models


class HealthProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="health_profile")   
    conditions = models.JSONField(default=list, blank=True)
    allergens = models.JSONField(default=list, blank=True)
    vegetarian = models.BooleanField(default=False)