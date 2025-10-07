from django.db import models


class AddressType(models.Model):
    """Reference table for address types (e.g., PRIMARY, BILLING, SHIPPING)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "address_type"
        verbose_name = "Address Type"
        verbose_name_plural = "Address Types"

    def __str__(self):
        return self.label


class PaymentMethodType(models.Model):
    """Reference table for payment method types (e.g., CARD, BANK_ACCOUNT, DIGITAL_WALLET)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "payment_method_type"
        verbose_name = "Payment Method Type"
        verbose_name_plural = "Payment Method Types"

    def __str__(self):
        return self.label


class PaymentMethodStatus(models.Model):
    """Reference table for payment method statuses (e.g., ACTIVE, EXPIRED)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "payment_method_status"
        verbose_name = "Payment Method Status"
        verbose_name_plural = "Payment Method Statuses"

    def __str__(self):
        return self.label


class PaymentMethodPurpose(models.Model):
    """Reference table for payment method purposes (e.g., PAYIN, PAYOUT, BOTH)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "payment_method_purpose"
        verbose_name = "Payment Method Purpose"
        verbose_name_plural = "Payment Method Purposes"

    def __str__(self):
        return self.label


class OccasionType(models.Model):
    """Reference table for occasion types (e.g., BIRTHDAY, ANNIVERSARY)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "occasion_type"
        verbose_name = "Occasion Type"
        verbose_name_plural = "Occasion Types"

    def __str__(self):
        return self.label


class OccasionRelation(models.Model):
    """Reference table for occasion relations (e.g., SELF, SPOUSE, CHILD)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "occasion_relation"
        verbose_name = "Occasion Relation"
        verbose_name_plural = "Occasion Relations"

    def __str__(self):
        return self.label


class PaymentContextType(models.Model):
    """Reference table for payment context types (e.g., GLOBAL, PERSONA, PROFILE)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "payment_context_type"
        verbose_name = "Payment Context Type"
        verbose_name_plural = "Payment Context Types"

    def __str__(self):
        return self.label


class VerificationType(models.Model):
    """Reference table for verification types (e.g., INDIVIDUAL_KYC, BUSINESS_KYB)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "verification_type"
        verbose_name = "Verification Type"
        verbose_name_plural = "Verification Types"

    def __str__(self):
        return self.label


class VerificationStatus(models.Model):
    """Reference table for verification statuses (e.g., VERIFIED, REJECTED)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "verification_status"
        verbose_name = "Verification Status"
        verbose_name_plural = "Verification Statuses"

    def __str__(self):
        return self.label


class DocumentType(models.Model):
    """Reference table for document types (e.g., PASSPORT, ID_PROOF_FRONT)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "document_type"
        verbose_name = "Document Type"
        verbose_name_plural = "Document Types"

    def __str__(self):
        return self.label


class DocumentStatus(models.Model):
    """Reference table for document statuses (e.g., UPLOADED, VERIFIED, REJECTED)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "document_status"
        verbose_name = "Document Status"
        verbose_name_plural = "Document Statuses"

    def __str__(self):
        return self.label


class StorageProviderType(models.Model):
    """Reference table for storage provider types (e.g., S3, GCS, AZURE_BLOB)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "storage_provider_type"
        verbose_name = "Storage Provider Type"
        verbose_name_plural = "Storage Provider Types"

    def __str__(self):
        return self.label


class NotificationChannelType(models.Model):
    """Reference table for notification channel types (e.g., EMAIL, SMS, PUSH_NOTIFICATION)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "notification_channel_type"
        verbose_name = "Notification Channel Type"
        verbose_name_plural = "Notification Channel Types"

    def __str__(self):
        return self.label


class NomineeStatus(models.Model):
    """Reference table for nominee statuses (e.g., PENDING, APPROVED, REJECTED)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "nominee_status"
        verbose_name = "Nominee Status"
        verbose_name_plural = "Nominee Statuses"

    def __str__(self):
        return self.label


class GenderType(models.Model):
    """Reference table for gender types (e.g., MALE, FEMALE, OTHER)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "gender_type"
        verbose_name = "Gender Type"
        verbose_name_plural = "Gender Types"

    def __str__(self):
        return self.label


class RelationshipType(models.Model):
    """Reference table for relationship types (e.g., SPOUSE, CHILD, PARENT, FRIEND)."""
    code = models.CharField(max_length=32, primary_key=True)
    label = models.CharField(max_length=64)

    class Meta:
        db_table = "relationship_type"
        verbose_name = "Relationship Type"
        verbose_name_plural = "Relationship Types"

    def __str__(self):
        return self.label


class ProfileStatus(models.Model):
    status = models.CharField(max_length=50, primary_key=True)
    class Meta:
        db_table = "profile_status"
        verbose_name = "Profile Status"
        verbose_name_plural = "Profile Statuses"
    def __str__(self):
        return self.status or ""


class EmailType(models.Model):
    """Reference table for email types (e.g., PRIMARY, RECOVERY, NOTIFICATION)."""
    email_type = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = "email_type"
        verbose_name = "Email Type"
        verbose_name_plural = "Email Types"

    def __str__(self):
        return self.email_type or ""


class AuthType(models.Model):
    """Reference table for authentication types (e.g., PASSWORD, GOOGLE, FACEBOOK)."""
    auth_type = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = "auth_type"
        verbose_name = "Auth Type"
        verbose_name_plural = "Auth Types"

    def __str__(self):
        return self.auth_type or ""


class VerificationMethodType(models.Model):
    """Reference table for verification methods (SMS, WHATSAPP)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "verification_method_type"
        verbose_name = "Verification Method Type"
        verbose_name_plural = "Verification Method Types"

    def __str__(self):
        return self.label


class PINStatus(models.Model):
    """Reference table for PIN statuses (ACTIVE, LOCKED, DISABLED)."""
    code = models.CharField(max_length=16, primary_key=True)
    label = models.CharField(max_length=32)

    class Meta:
        db_table = "pin_status"
        verbose_name = "PIN Status"
        verbose_name_plural = "PIN Statuses"

    def __str__(self):
        return self.label 