from django.contrib import admin
from apps.reference.models.persona import Persona
from apps.reference.models.profile import Profile
from apps.reference.models.country import Country
from apps.reference.models.currency import Currency
from apps.reference.models.notification_type import NotificationType
from apps.reference.models.consent_type import ConsentType
from apps.reference.models import (
    AddressType, PaymentMethodType, PaymentMethodStatus, PaymentMethodPurpose,
    OccasionType, OccasionRelation, PaymentContextType, VerificationType, VerificationStatus,
    DocumentType, DocumentStatus, StorageProviderType, NotificationChannelType,
    ProfileStatus, EmailType, AuthType,
)

class ReadOnlyAdmin(admin.ModelAdmin):
    readonly_fields = tuple()
    def has_add_permission(self, request):
        return True  # Allow adding if you want to manage via admin
    def has_delete_permission(self, request, obj=None):
        return True  # Allow deleting if you want to manage via admin

for model in [
    AddressType, PaymentMethodType, PaymentMethodStatus, PaymentMethodPurpose,
    OccasionType, OccasionRelation, PaymentContextType, VerificationType, VerificationStatus,
    DocumentType, DocumentStatus, StorageProviderType, NotificationChannelType,
    ProfileStatus, EmailType, AuthType, ConsentType, Country, Currency, NotificationType, Persona, Profile
]:
    admin.site.register(model, ReadOnlyAdmin) 