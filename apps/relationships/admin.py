from django.contrib import admin

from .models import RelationshipApp


@admin.register(RelationshipApp)
class RelationshipAppAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "email_address",
        "relationship",
        "personal_message",
        "created_at",
    )
    search_fields = ("name", "email_address", "relationship")
    ordering = ("-created_at",)
