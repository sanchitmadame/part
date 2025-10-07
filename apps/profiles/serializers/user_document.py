from rest_framework import serializers

from ..models.user_document import UserDocument
from apps.reference.models import DocumentType, DocumentStatus, StorageProviderType


class UserDocumentSerializer(serializers.ModelSerializer):
    """
    Serializer for UserDocument. Uses DocumentType, DocumentStatus, and StorageProviderType as SlugRelatedFields (code).
    """

    document_type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=DocumentType.objects.all(),
        help_text="Type of document (e.g., PASSPORT, ID_PROOF_FRONT, etc.)",
    )
    status = serializers.SlugRelatedField(
        slug_field="code",
        queryset=DocumentStatus.objects.all(),
        help_text="Status of document (e.g., UPLOADED, VERIFIED, etc.)",
    )
    storage_provider = serializers.SlugRelatedField(
        slug_field="code",
        queryset=StorageProviderType.objects.all(),
        help_text="Storage provider (e.g., S3, GCS, etc.)",
    )

    class Meta:
        model = UserDocument
        fields = [
            "document_id",
            "user",
            "document_type",
            "file_name",
            "mime_type",
            "file_size_bytes",
            "storage_provider",
            "storage_reference",
            "status",
            "country_context",
            "upload_timestamp",
            "verification_timestamp",
            "expiry_date",
            "metadata",
            "related_verification",
            "e_signature_provider_id",
            "deleted_at",
        ]
        read_only_fields = ["document_id", "user", "deleted_at"]
