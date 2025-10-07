from django.contrib import admin

from apps.audit.models import AuditLog, AuditLogPII, AuditLogBusiness


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "event_id",
        "user_id",
        "target_user_id",
        "impersonator_user_id",
        "event_type",
        "timestamp",
    )
    search_fields = (
        "event_id",
        "user_id__email",
        "target_user_id__email",
        "impersonator_user_id__email",
        "event_type",
        "target_entity_type",
    )
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLogPII)
class AuditLogPIIAdmin(admin.ModelAdmin):
    list_display = (
        "event_id",
        "actor_user_id",
        "target_user_id",
        "impersonator_user_id",
        "event_type",
        "timestamp",
        "success",
    )
    search_fields = (
        "event_id",
        "actor_user_id__email",
        "target_user_id__email",
        "impersonator_user_id__email",
        "event_type",
        "target_entity_type",
    )
    readonly_fields = [f.name for f in AuditLogPII._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditLogBusiness)
class AuditLogBusinessAdmin(admin.ModelAdmin):
    list_display = (
        "event_id",
        "actor_user_id",
        "is_impersonated_action",
        "impersonator_user_id",
        "event_type",
        "timestamp",
        "target_entity_type",
        "target_entity_id",
    )
    search_fields = (
        "event_id",
        "actor_user_id__email",
        "impersonator_user_id__email",
        "event_type",
        "target_entity_type",
        "target_entity_id",
    )
    readonly_fields = [f.name for f in AuditLogBusiness._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
