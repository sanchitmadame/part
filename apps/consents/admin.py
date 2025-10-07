from django.contrib import admin

from .models import ConsentType, UserConsent


@admin.register(ConsentType)
class ConsentTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "description", "latest_version", "is_active", "created_at")
    search_fields = ("code",)


@admin.register(UserConsent)
class UserConsentAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "consent_type", "status", "version", "timestamp")
    search_fields = ("user__primary_email", "consent_type__code")
    list_filter = ("status", "version")
    ordering = ("-timestamp",)
