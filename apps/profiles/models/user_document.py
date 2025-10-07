import uuid
from django.db import models
from apps.common.models.common import TimestampedModel
from apps.accounts.models import User
from apps.profiles.models.user_verification import UserVerification
from apps.reference.models import DocumentType, DocumentStatus, StorageProviderType


class UserDocument(TimestampedModel):
    """
    Stores metadata about documents uploaded by users (e.g., ID proofs, contracts).
    Actual files are stored in secure object storage; this model holds metadata and references only.
    Uses DocumentType, DocumentStatus, and StorageProviderType as ForeignKeys.
    """

    document_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="documents")
    document_type = models.ForeignKey(DocumentType, to_field='code', db_column='document_type', on_delete=models.PROTECT)
    file_name = models.CharField(max_length=255, null=True, blank=True)
    mime_type = models.CharField(max_length=100, null=True, blank=True)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    storage_provider = models.ForeignKey(StorageProviderType, to_field='code', db_column='storage_provider', on_delete=models.PROTECT)
    storage_reference = models.TextField(unique=True)
    status = models.ForeignKey(DocumentStatus, to_field='code', db_column='status', on_delete=models.PROTECT)
    country_context = models.CharField(max_length=2, null=True, blank=True)
    upload_timestamp = models.DateTimeField(auto_now_add=True)
    verification_timestamp = models.DateTimeField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    metadata = models.JSONField(null=True, blank=True)
    related_verification = models.ForeignKey(
        UserVerification,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="documents",
    )
    e_signature_provider_id = models.CharField(max_length=255, null=True, blank=True)
    deleted_at = models.DateTimeField(
        null=True, blank=True, help_text="Soft delete timestamp."
    )

    class Meta:
        db_table = "user_documents"
        verbose_name = "User Document"
        verbose_name_plural = "User Documents"
        indexes = [
            models.Index(fields=["user"], name="idx_user_documents_user"),
            models.Index(
                fields=["document_type", "status"],
                name="idx_user_documents_type_status",
            ),
            models.Index(
                fields=["related_verification"],
                name="idx_udoc_verif_id",
            ),
        ]
