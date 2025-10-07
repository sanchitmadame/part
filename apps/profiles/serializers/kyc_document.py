"""
KYC Document serializers for upload validation and response formatting.
"""

from rest_framework import serializers
from django.core.files.uploadedfile import InMemoryUploadedFile
from typing import Dict, Any

from apps.profiles.models.user_document import UserDocument
from apps.profiles.models.user_verification import UserVerification
from apps.reference.models import DocumentType, DocumentStatus, VerificationType, VerificationStatus


class KycDocumentUploadSerializer(serializers.Serializer):
    """
    Serializer for KYC document upload validation.
    Handles file upload validation and document type validation.
    """
    
    document_type = serializers.ChoiceField(
        choices=[
            ('ID_PROOF_FRONT', 'ID Proof Front'),
            ('ID_PROOF_BACK', 'ID Proof Back'),
            ('PASSPORT', 'Passport'),
            ('DRIVING_LICENSE', 'Driving License'),
            ('SELFIE_WITH_ID', 'Selfie with ID'),
            ('ADDRESS_PROOF', 'Address Proof'),
            ('UTILITY_BILL', 'Utility Bill'),
            ('BANK_STATEMENT', 'Bank Statement'),
            ('BUSINESS_REGISTRATION', 'Business Registration'),
            ('TAX_IDENTIFICATION', 'Tax Identification'),
            ('ARTICLES_OF_INCORPORATION', 'Articles of Incorporation'),
            ('PROOF_OF_ADDRESS_BUSINESS', 'Proof of Address Business'),
            ('DIRECTOR_ID', 'Director ID'),
        ],
        help_text="Type of KYC document to upload"
    )
    
    document_file = serializers.FileField(
        help_text="KYC document file (PDF, JPEG, PNG, max 10MB)"
    )
    
    country_context = serializers.CharField(
        max_length=2,
        required=False,
        allow_blank=True,
        help_text="Country code for document context (e.g., 'US', 'IN')"
    )
    
    def validate_document_file(self, value: InMemoryUploadedFile) -> InMemoryUploadedFile:
        """
        Validate uploaded document file.
        
        Args:
            value: Uploaded file
            
        Returns:
            Validated file
            
        Raises:
            ValidationError: If file validation fails
        """
        # Check file size (10MB max)
        max_size = 10 * 1024 * 1024  # 10MB
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File too large. Maximum size allowed: {max_size // (1024*1024)}MB"
            )
        
        # Check file type
        allowed_types = [
            'application/pdf',
            'image/jpeg',
            'image/jpg',
            'image/png'
        ]
        
        if value.content_type not in allowed_types:
            raise serializers.ValidationError(
                f"Invalid file type. Allowed types: {', '.join(allowed_types)}"
            )
        
        # Check file name
        if not value.name or len(value.name.strip()) == 0:
            raise serializers.ValidationError("File name cannot be empty")
        
        # Check for suspicious file extensions
        suspicious_extensions = ['.exe', '.bat', '.cmd', '.scr', '.pif', '.vbs', '.js']
        file_extension = value.name.lower().split('.')[-1] if '.' in value.name else ''
        
        if f'.{file_extension}' in suspicious_extensions:
            raise serializers.ValidationError("File type not allowed for security reasons")
        
        return value
    
    def validate_document_type(self, value: str) -> str:
        """
        Validate document type.
        
        Args:
            value: Document type code
            
        Returns:
            Validated document type
            
        Raises:
            ValidationError: If document type validation fails
        """
        # Check if document type exists in reference data
        if not DocumentType.objects.filter(code=value).exists():
            raise serializers.ValidationError(f"Invalid document type: {value}")
        
        # Exclude profile pictures (they have their own endpoint)
        if value == 'PROFILE_PIC':
            raise serializers.ValidationError(
                "Profile pictures should be uploaded via the profile picture endpoint"
            )
        
        return value
    
    def validate_country_context(self, value: str) -> str:
        """
        Validate country context.
        
        Args:
            value: Country code
            
        Returns:
            Validated country code
            
        Raises:
            ValidationError: If country code validation fails
        """
        if value and len(value) != 2:
            raise serializers.ValidationError("Country code must be exactly 2 characters")
        
        if value:
            value = value.upper()
        
        return value


class KycDocumentReadSerializer(serializers.ModelSerializer):
    """
    Serializer for reading KYC document data.
    Provides safe, read-only access to document information.
    """
    
    document_type = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True,
        help_text="Document type code"
    )
    
    document_type_label = serializers.CharField(
        source="document_type.label",
        read_only=True,
        help_text="Human-readable document type label"
    )
    
    status = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True,
        help_text="Document status code"
    )
    
    status_label = serializers.CharField(
        source="status.label",
        read_only=True,
        help_text="Human-readable status label"
    )
    
    storage_provider = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True,
        help_text="Storage provider code"
    )
    
    class Meta:
        model = UserDocument
        fields = [
            "document_id",
            "document_type",
            "document_type_label",
            "file_name",
            "file_size_bytes",
            "mime_type",
            "status",
            "status_label",
            "storage_provider",
            "country_context",
            "upload_timestamp",
            "verification_timestamp",
            "expiry_date",
            "metadata",
        ]
        read_only_fields = fields


class KycDocumentListSerializer(serializers.Serializer):
    """
    Serializer for listing user's KYC documents with verification status.
    """
    
    documents = KycDocumentReadSerializer(many=True, read_only=True)
    verification_status = serializers.DictField(read_only=True)
    total_documents = serializers.IntegerField(read_only=True)
    
    class Meta:
        fields = ["documents", "verification_status", "total_documents"]


class KycDocumentStatusSerializer(serializers.ModelSerializer):
    """
    Serializer for document status information.
    """
    
    document_type = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True
    )
    
    document_type_label = serializers.CharField(
        source="document_type.label",
        read_only=True
    )
    
    status = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True
    )
    
    status_label = serializers.CharField(
        source="status.label",
        read_only=True
    )
    
    class Meta:
        model = UserDocument
        fields = [
            "document_id",
            "document_type",
            "document_type_label",
            "file_name",
            "status",
            "status_label",
            "upload_timestamp",
            "verification_timestamp",
            "expiry_date",
            "country_context",
            "metadata",
        ]
        read_only_fields = fields


class KycVerificationStatusSerializer(serializers.ModelSerializer):
    """
    Serializer for user verification status.
    """
    
    verification_type = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True
    )
    
    status = serializers.SlugRelatedField(
        slug_field="code",
        read_only=True
    )
    
    status_label = serializers.CharField(
        source="status.label",
        read_only=True
    )
    
    class Meta:
        model = UserVerification
        fields = [
            "verification_id",
            "verification_type",
            "status",
            "status_label",
            "country_context",
            "verified_at",
            "last_checked_at",
            "rejected_reason",
        ]
        read_only_fields = fields


class KycDocumentUploadResponseSerializer(serializers.Serializer):
    """
    Serializer for KYC document upload response.
    """
    
    document_id = serializers.UUIDField(read_only=True)
    document_type = serializers.CharField(read_only=True)
    file_name = serializers.CharField(read_only=True)
    file_size = serializers.IntegerField(read_only=True)
    upload_timestamp = serializers.DateTimeField(read_only=True)
    status = serializers.CharField(read_only=True)
    storage_reference = serializers.CharField(read_only=True)
    
    class Meta:
        fields = [
            "document_id",
            "document_type", 
            "file_name",
            "file_size",
            "upload_timestamp",
            "status",
            "storage_reference",
        ]


class KycDocumentDeleteSerializer(serializers.Serializer):
    """
    Serializer for KYC document deletion confirmation.
    """
    
    document_id = serializers.UUIDField(
        help_text="UUID of the document to delete"
    )
    
    def validate_document_id(self, value):
        """
        Validate document ID exists and belongs to user.
        """
        # This validation will be done in the view
        return value
