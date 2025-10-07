"""
KYC Document upload service for identity verification documents.
Handles upload, validation, and processing of KYC documents following project patterns.
"""

from django.db import transaction
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.conf import settings
from typing import Dict, Optional
from PIL import Image
import uuid
from datetime import datetime, timedelta
from django.utils import timezone

from apps.common.services.base_service import DomainService
from apps.common.services.storage_service import StorageService
from apps.accounts.models import User
from apps.profiles.models.user_document import UserDocument
from apps.profiles.models.user_verification import UserVerification
from apps.reference.models import DocumentType, DocumentStatus, StorageProviderType, VerificationType, VerificationStatus


class KycDocumentService(DomainService):
    """
    Service for handling KYC document uploads and verification.
    Follows the project's service layer architecture and patterns.
    """
    
    # Allowed document formats for KYC (from settings)
    ALLOWED_DOCUMENT_TYPES = getattr(settings, 'KYC_ALLOWED_DOCUMENT_TYPES', [
        'application/pdf',
        'image/jpeg',
        'image/jpg', 
        'image/png'
    ])
    
    # Document size constraints (from settings)
    MAX_FILE_SIZE = getattr(settings, 'KYC_MAX_FILE_SIZE', 10 * 1024 * 1024)  # 10MB
    MAX_IMAGE_DIMENSIONS = getattr(settings, 'KYC_MAX_IMAGE_DIMENSIONS', (4096, 4096))
    
    # KYC document types that require both front and back
    TWO_SIDED_DOCUMENTS = [
        'ID_PROOF_FRONT',
        'ID_PROOF_BACK',
        'DRIVING_LICENSE'
    ]
    
    def __init__(self):
        super().__init__(model_class=User)
        self.storage_service = StorageService()
    
    @transaction.atomic
    def upload_kyc_document(self, user_id: str, document_type: str, 
                           file: InMemoryUploadedFile, country_context: str = None) -> Dict:
        """
        Upload and process KYC document.
        
        Args:
            user_id: UUID of the user
            document_type: Document type code (e.g., 'ID_PROOF_FRONT')
            file: Uploaded document file
            country_context: Country code for context
            
        Returns:
            Dictionary with upload result and document metadata
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            # Validate document type
            doc_type_validation = self._validate_document_type(document_type)
            if not doc_type_validation['success']:
                return doc_type_validation
            
            # Validate file
            file_validation = self._validate_document_file(file)
            if not file_validation['success']:
                return file_validation
            
            # Check for duplicate documents
            duplicate_check = self._check_duplicate_document(user, document_type)
            if not duplicate_check['success']:
                return duplicate_check
            
            # Process document (optimize images if needed)
            processed_file = self._process_document(file)
            
            # Generate secure file path
            file_path = f"kyc-documents/{user_id}/{document_type}/{self._generate_filename(file.name, document_type)}"
            
            # Upload to storage
            upload_result = self.storage_service.upload_file(
                file=processed_file,
                file_path=file_path,
                content_type=file.content_type
            )
            
            if not upload_result.get('success'):
                return upload_result
            
            # Create UserDocument record
            document = self._create_document_record(
                user=user,
                document_type=document_type,
                file=file,
                file_name=file.name,
                file_size=file.size,
                storage_reference=upload_result['data']['storage_reference'],
                file_path=file_path,
                country_context=country_context
            )
            
            # Update or create UserVerification record
            self._update_verification_status(user, document_type)
            
            # Audit log
            self.audit_log(
                event_type="KYC_DOCUMENT_UPLOADED",
                details={
                    "user_id": str(user_id),
                    "document_id": str(document.document_id),
                    "document_type": document_type,
                    "file_size": file.size,
                    "country_context": country_context
                }
            )
            
            return {
                "success": True,
                "message": "KYC document uploaded successfully",
                "data": {
                    "document_id": str(document.document_id),
                    "document_type": document_type,
                    "file_name": file.name,
                    "file_size": file.size,
                    "upload_timestamp": document.upload_timestamp.isoformat(),
                    "status": "UPLOADED",
                    "storage_reference": upload_result['data']['storage_reference']
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in KYC document upload: {}".format(str(e)), e)
            return {"success": False, "message": "KYC document upload failed", "errors": str(e)}
    
    def get_user_kyc_documents(self, user_id: str) -> Dict:
        """
        Get all KYC documents for a user.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            Dictionary with list of documents and their statuses
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            # Get all KYC documents (excluding soft deleted)
            documents = UserDocument.objects.filter(
                user=user,
                deleted_at__isnull=True
            ).exclude(
                document_type__code='PROFILE_PIC'  # Exclude profile pictures
            ).select_related(
                'document_type', 'status', 'storage_provider'
            ).order_by('-upload_timestamp')
            
            documents_data = []
            for doc in documents:
                # Generate document URL for each document
                try:
                    # Extract file path from storage reference
                    if doc.storage_reference.startswith('s3://'):
                        # S3 storage reference format: s3://bucket/path
                        file_path = doc.storage_reference.replace(f"s3://{self.storage_service.bucket_name}/", "")
                    else:
                        # Local storage reference format: file://path
                        file_path = doc.storage_reference.replace("file://", "")
                    
                    # Generate document URL (with default 1 hour expiration)
                    document_url = self.storage_service.get_presigned_download_url(file_path, 3600)
                except Exception as e:
                    self.log_error(f"Failed to generate document URL for {doc.document_id}: {str(e)}", e)
                    document_url = None
                
                documents_data.append({
                    "document_id": str(doc.document_id),
                    "document_type": doc.document_type.code,
                    "document_type_label": doc.document_type.label,
                    "file_name": doc.file_name,
                    "file_size": doc.file_size_bytes,
                    "mime_type": doc.mime_type,
                    "status": doc.status.code,
                    "status_label": doc.status.label,
                    "upload_timestamp": doc.upload_timestamp.isoformat(),
                    "verification_timestamp": doc.verification_timestamp.isoformat() if doc.verification_timestamp else None,
                    "expiry_date": doc.expiry_date.isoformat() if doc.expiry_date else None,
                    "country_context": doc.country_context,
                    "document_url": document_url,  # Add document URL to metadata
                    "metadata": doc.metadata
                })
            
            # Get verification status
            verification = self._get_user_verification(user)
            
            return {
                "success": True,
                "message": "KYC documents retrieved successfully",
                "data": {
                    "documents": documents_data,
                    "verification_status": verification,
                    "total_documents": len(documents_data)
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in KYC documents retrieval: {}".format(str(e)), e)
            return {"success": False, "message": "KYC documents retrieval failed", "errors": str(e)}
    
    def get_document_status(self, user_id: str, document_id: str) -> Dict:
        """
        Get status of a specific KYC document.
        
        Args:
            user_id: UUID of the user
            document_id: UUID of the document
            
        Returns:
            Dictionary with document status details
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            document = UserDocument.objects.filter(
                user=user,
                document_id=document_id,
                deleted_at__isnull=True
            ).select_related('document_type', 'status', 'storage_provider').first()
            
            if not document:
                return {"success": False, "message": "Document not found", "status_code": 404}
            
            return {
                "success": True,
                "message": "Document status retrieved successfully",
                "data": {
                    "document_id": str(document.document_id),
                    "document_type": document.document_type.code,
                    "document_type_label": document.document_type.label,
                    "file_name": document.file_name,
                    "status": document.status.code,
                    "status_label": document.status.label,
                    "upload_timestamp": document.upload_timestamp.isoformat(),
                    "verification_timestamp": document.verification_timestamp.isoformat() if document.verification_timestamp else None,
                    "expiry_date": document.expiry_date.isoformat() if document.expiry_date else None,
                    "country_context": document.country_context,
                    "metadata": document.metadata
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in document status retrieval: {}".format(str(e)), e)
            return {"success": False, "message": "Document status retrieval failed", "errors": str(e)}
    
    @transaction.atomic
    def delete_kyc_document(self, user_id: str, document_id: str) -> Dict:
        """
        Soft delete a KYC document.
        
        Args:
            user_id: UUID of the user
            document_id: UUID of the document
            
        Returns:
            Dictionary with deletion result
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            document = UserDocument.objects.filter(
                user=user,
                document_id=document_id,
                deleted_at__isnull=True
            ).first()
            
            if not document:
                return {"success": False, "message": "Document not found", "status_code": 404}
            
            # Soft delete document
            document.deleted_at = timezone.now()
            document.save(update_fields=["deleted_at"])
            
            # Update verification status if needed
            self._update_verification_status_after_deletion(user, document.document_type.code)
            
            # Audit log
            self.audit_log(
                event_type="KYC_DOCUMENT_DELETED",
                details={
                    "user_id": str(user_id),
                    "document_id": str(document_id),
                    "document_type": document.document_type.code
                }
            )
            
            return {"success": True, "message": "KYC document deleted successfully", "data": {}}
            
        except Exception as e:
            self.log_error("Unexpected exception in KYC document deletion: {}".format(str(e)), e)
            return {"success": False, "message": "KYC document deletion failed", "errors": str(e)}
    
    def _validate_document_type(self, document_type: str) -> Dict:
        """Validate document type against allowed KYC document types."""
        try:
            # Check if document type exists in reference data
            doc_type = DocumentType.objects.filter(code=document_type).first()
            if not doc_type:
                return {"success": False, "message": f"Invalid document type: {document_type}"}
            
            # Check if it's a KYC-related document type (exclude profile pics)
            if document_type == 'PROFILE_PIC':
                return {"success": False, "message": "Profile pictures should be uploaded via profile picture endpoint"}
            
            return {"success": True, "message": "Document type validation successful"}
            
        except Exception as e:
            self.log_error("Unexpected exception in document type validation: {}".format(str(e)), e)
            return {"success": False, "message": "Document type validation failed", "errors": str(e)}
    
    def _validate_document_file(self, file: InMemoryUploadedFile) -> Dict:
        """Validate uploaded document file."""
        try:
            # Check file size
            if file.size > self.MAX_FILE_SIZE:
                return {"success": False, "message": f"File too large. Maximum size: {self.MAX_FILE_SIZE // (1024*1024)}MB"}
            
            # Check MIME type
            if file.content_type not in self.ALLOWED_DOCUMENT_TYPES:
                return {"success": False, "message": f"Invalid file type. Allowed: {', '.join(self.ALLOWED_DOCUMENT_TYPES)}"}
            
            # Validate image files with PIL
            if file.content_type.startswith('image/'):
                try:
                    image = Image.open(file)
                    image.verify()  # Verify it's a valid image
                    file.seek(0)  # Reset file pointer
                    
                    # Check image dimensions
                    if image.size[0] > self.MAX_IMAGE_DIMENSIONS[0] or image.size[1] > self.MAX_IMAGE_DIMENSIONS[1]:
                        return {"success": False, "message": f"Image too large. Maximum dimensions: {self.MAX_IMAGE_DIMENSIONS[0]}x{self.MAX_IMAGE_DIMENSIONS[1]}"}
                        
                except Exception:
                    return {"success": False, "message": "Invalid or corrupted image file"}
            
            return {"success": True, "message": "Document file validation successful"}
            
        except Exception as e:
            self.log_error("Unexpected exception in document file validation: {}".format(str(e)), e)
            return {"success": False, "message": "Document file validation failed", "errors": str(e)}
    
    def _check_duplicate_document(self, user: User, document_type: str) -> Dict:
        """Check for existing documents of the same type."""
        try:
            existing_doc = UserDocument.objects.filter(
                user=user,
                document_type__code=document_type,
                deleted_at__isnull=True
            ).first()
            
            if existing_doc:
                return {"success": False, "message": f"Document of type {document_type} already exists. Please delete the existing document first."}
            
            return {"success": True, "message": "No duplicate document found"}
            
        except Exception as e:
            self.log_error("Unexpected exception in duplicate check: {}".format(str(e)), e)
            return {"success": False, "message": "Duplicate check failed", "errors": str(e)}
    
    def _process_document(self, file: InMemoryUploadedFile) -> InMemoryUploadedFile:
        """Process document file (optimize images if needed)."""
        # For now, return the file as-is
        # Future enhancement: Add image optimization, PDF processing, etc.
        return file
    
    def _create_document_record(self, user: User, document_type: str, file: InMemoryUploadedFile,
                              file_name: str, file_size: int, storage_reference: str, file_path: str,
                              country_context: str = None) -> UserDocument:
        """Create UserDocument record for KYC document."""
        
        # Get document type
        doc_type = DocumentType.objects.get(code=document_type)
        
        # Get storage provider type
        storage_provider, _ = StorageProviderType.objects.get_or_create(
            code='S3', defaults={'label': 'Amazon S3'}
        )
        
        # Get document status (initially uploaded)
        status, _ = DocumentStatus.objects.get_or_create(
            code='UPLOADED', defaults={'label': 'Uploaded'}
        )
        
        return UserDocument.objects.create(
            user=user,
            document_type=doc_type,
            file_name=file_name,
            mime_type=file.content_type,  # Use actual file content type
            file_size_bytes=file_size,
            storage_provider=storage_provider,
            storage_reference=storage_reference,
            status=status,
            country_context=country_context,
            metadata={
                'file_path': file_path,
                'upload_source': 'kyc_api',
                'processed': False
            }
        )
    
    def _update_verification_status(self, user: User, document_type: str):
        """Update or create UserVerification record."""
        try:
            # Get or create verification record
            verification, created = UserVerification.objects.get_or_create(
                user=user,
                defaults={
                    'verification_type': VerificationType.objects.get(code='INDIVIDUAL_KYC'),
                    'status': VerificationStatus.objects.get(code='PENDING'),
                    'country_context': user.country_code if hasattr(user, 'country_code') else None
                }
            )
            
            # Update last checked timestamp
            verification.last_checked_at = timezone.now()
            verification.save(update_fields=['last_checked_at'])
            
        except Exception as e:
            self.log_error("Unexpected exception in verification status update: {}".format(str(e)), e)
    
    def _update_verification_status_after_deletion(self, user: User, document_type: str):
        """Update verification status after document deletion."""
        try:
            verification = UserVerification.objects.filter(user=user).first()
            if verification:
                # Check if any documents remain
                remaining_docs = UserDocument.objects.filter(
                    user=user,
                    deleted_at__isnull=True
                ).exclude(document_type__code='PROFILE_PIC').count()
                
                if remaining_docs == 0:
                    # No documents left, reset verification status
                    verification.status = VerificationStatus.objects.get(code='PENDING')
                    verification.rejected_reason = None
                    verification.save(update_fields=['status', 'rejected_reason'])
                
        except Exception as e:
            self.log_error("Unexpected exception in verification status update after deletion: {}".format(str(e)), e)
    
    def _get_user_verification(self, user: User) -> Optional[Dict]:
        """Get user verification status."""
        try:
            verification = UserVerification.objects.filter(user=user).first()
            if not verification:
                return None
            
            return {
                "verification_id": str(verification.verification_id),
                "verification_type": verification.verification_type.code,
                "status": verification.status.code,
                "status_label": verification.status.label,
                "country_context": verification.country_context,
                "verified_at": verification.verified_at.isoformat() if verification.verified_at else None,
                "last_checked_at": verification.last_checked_at.isoformat() if verification.last_checked_at else None,
                "rejected_reason": verification.rejected_reason
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in verification retrieval: {}".format(str(e)), e)
            return None
    
    def _generate_filename(self, original_name: str, document_type: str) -> str:
        """Generate unique filename for KYC document."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        
        # Get file extension
        if '.' in original_name:
            extension = original_name.split('.')[-1]
        else:
            extension = 'pdf'  # Default extension
        
        return f"{document_type.lower()}_{timestamp}_{unique_id}.{extension}"

    def get_document_url(self, user_id: str, document_id: str, expires_in: int = None) -> Dict:
        """
        Get a secure URL to view/download a KYC document.
        
        Args:
            user_id: UUID of the user
            document_id: UUID of the document
            expires_in: URL expiration time in seconds (default: from settings)
            
        Returns:
            Dictionary with document URL and metadata
        """
        try:
            # Use default expiration from settings if not provided
            if expires_in is None:
                expires_in = getattr(settings, 'KYC_DOCUMENT_URL_EXPIRES_IN', 3600)
            
            # Validate expiration time (max from settings)
            max_expires_in = getattr(settings, 'KYC_DOCUMENT_URL_MAX_EXPIRES_IN', 86400)
            if expires_in > max_expires_in:
                expires_in = max_expires_in
            
            user = self.get_object_or_404(user_id=user_id)
            
            document = UserDocument.objects.filter(
                user=user,
                document_id=document_id,
                deleted_at__isnull=True
            ).first()
            
            if not document:
                return {"success": False, "message": "Document not found", "status_code": 404}
            
            # Extract file path from storage reference
            if document.storage_reference.startswith('s3://'):
                # S3 storage reference format: s3://bucket/path
                file_path = document.storage_reference.replace(f"s3://{self.storage_service.bucket_name}/", "")
            else:
                # Local storage reference format: file://path
                file_path = document.storage_reference.replace("file://", "")
            
            # Generate presigned URL or local media URL
            try:
                document_url = self.storage_service.get_presigned_download_url(file_path, expires_in)
            except Exception as e:
                self.log_error(f"Failed to generate document URL: {str(e)}", e)
                return {"success": False, "message": "Failed to generate document URL", "errors": str(e)}
            
            # Audit log
            self.audit_log(
                event_type="KYC_DOCUMENT_DOWNLOAD_REQUESTED",
                details={
                    "user_id": str(user_id),
                    "document_id": str(document_id),
                    "document_type": document.document_type.code,
                    "expires_in": expires_in
                }
            )
            
            return {
                "success": True,
                "message": "Document URL generated successfully",
                "data": {
                    "document_id": str(document.document_id),
                    "document_type": document.document_type.code,
                    "document_type_label": document.document_type.label,
                    "file_name": document.file_name,
                    "mime_type": document.mime_type,
                    "file_size": document.file_size_bytes,
                    "document_url": document_url,
                    "expires_in": expires_in,
                    "expires_at": (timezone.now() + timedelta(seconds=expires_in)).isoformat()
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in document URL generation: {}".format(str(e)), e)
            return {"success": False, "message": "Document URL generation failed", "errors": str(e)}
