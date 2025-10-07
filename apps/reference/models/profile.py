import uuid
from django.db import models
from apps.reference.models.persona import Persona
from apps.common.models.common import TimestampedModel

class Profile(TimestampedModel):
    profile_id = models.CharField(max_length=50, primary_key=True)
    persona = models.ForeignKey(
        Persona, on_delete=models.PROTECT, related_name="profiles"
    )
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "profile"
        verbose_name = "Profile"
        verbose_name_plural = "Profiles"

    def __str__(self):
        return self.display_name 