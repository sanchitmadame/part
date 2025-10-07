"""
Picture upload service extending the UserDocument system for profile pictures.
"""

from django.db import transaction
from django.core.files.uploadedfile import InMemoryUploadedFile
from typing import Dict, Optional
from PIL import Image
import io
from django.utils import timezone

from apps.common.services.base_service import DomainService
from apps.common.services.storage_service import StorageService
from apps.common.helpers.custom_exception import CustomAPIException
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.profiles.models.user_document import UserDocument
from apps.reference.models import DocumentType, DocumentStatus, StorageProviderType


class PictureService(DomainService):
    """
    Service for handling profile picture uploads using the UserDocument system.
    """
    
    # Allowed image formats
    ALLOWED_IMAGE_TYPES = [
        'image/jpeg',
        'image/jpg', 
        'image/png',
        'image/webp'
    ]
    
    # Image size constraints
    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
    MAX_DIMENSIONS = (2048, 2048)
    THUMBNAIL_SIZE = (300, 300)
    
    def __init__(self):
        super().__init__(model_class=User)
        self.storage_service = StorageService()
    
    @transaction.atomic
    def upload_profile_picture(self, user_id: str, image_file: InMemoryUploadedFile) -> Dict:
        """
        Upload and process profile picture.
        
        Args:
            user_id: UUID of the user
            image_file: Uploaded image file
            
        Returns:
            Dictionary with upload result and URLs
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            # Validate image file
            validation_result = self._validate_image(image_file)
            if not validation_result['success']:
                return validation_result
            
            # Process image (resize, optimize)
            processed_image = self._process_image(image_file)
            
            # Generate file path
            file_path = f"profile-pictures/{user_id}/{self._generate_filename(image_file.name)}"
            
            # Upload to S3 or local
            upload_result = self.storage_service.upload_file(
                file=processed_image,
                file_path=file_path,
                content_type='image/jpeg'  # Always convert to JPEG
            )
            
            if not upload_result.get('success'):
                return upload_result
            
            # Create UserDocument record
            document = self._create_document_record(
                user=user,
                file_name=image_file.name,
                file_size=processed_image.getvalue().__len__(),
                storage_reference=upload_result['data']['storage_reference'],
                file_path=file_path
            )
            
            # Update profile picture URL
            self._update_profile_picture_url(user, upload_result['data']['url'])
            
            # Delete old profile picture if exists
            self._cleanup_old_profile_picture(user, document.document_id)
            
            self.audit_log(
                event_type="PROFILE_PICTURE_UPLOADED",
                details={
                    "user_id": str(user_id),
                    "document_id": str(document.document_id),
                    "file_size": processed_image.getvalue().__len__()
                }
            )
            
            return {
                "success": True,
                "message": "Profile picture uploaded successfully",
                "data": {
                    "document_id": str(document.document_id),
                    "profile_picture_url": upload_result['data']['url'],
                    "file_size": processed_image.getvalue().__len__(),
                    "storage_reference": upload_result['data']['storage_reference']
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in Profile picture upload: {}".format(str(e)), e)
            return {"success": False, "message": "Profile picture upload failed", "errors": str(e)}
    
    def get_profile_picture_url(self, user_id: str, expires_in: int = 86400) -> Dict:
        """
        Get current profile picture URL for user.
        
        Args:
            user_id: UUID of the user
            expires_in: URL expiration time in seconds
            
        Returns:
            Dictionary with picture URL
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            # Get current profile picture document
            document = UserDocument.objects.filter(
                user=user,
                document_type__code='PROFILE_PIC',
                status__code='VERIFIED',
                deleted_at__isnull=True
            ).order_by('-created_at').first()
            
            if not document:
                return {
                    "success": True,
                    "message": "No profile picture found",
                    "data": {"profile_picture_url": None}
                }
            
            # Extract file path from storage reference
            file_path = document.storage_reference.replace(f"s3://{self.storage_service.bucket_name}/", "")
            
            # Generate presigned URL or local media URL
            picture_url = self.storage_service.get_presigned_download_url(file_path, expires_in)
            
            return {
                "success": True,
                "message": "Profile picture URL retrieved",
                "data": {
                    "profile_picture_url": picture_url,
                    "document_id": str(document.document_id),
                    "uploaded_at": document.upload_timestamp.isoformat()
                }
            }
            
        except Exception as e:
            self.log_error("Unexpected exception in Profile picture retrieval: {}".format(str(e)), e)
            return {"success": False, "message": "Profile picture retrieval failed", "errors": str(e)}
    
    @transaction.atomic
    def delete_profile_picture(self, user_id: str) -> Dict:
        """
        Delete user's profile picture.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            Dictionary with deletion result
        """
        try:
            user = self.get_object_or_404(user_id=user_id)
            
            # Get current profile picture document
            document = UserDocument.objects.filter(
                user=user,
                document_type__code='PROFILE_PIC',
                deleted_at__isnull=True
            ).order_by('-created_at').first()
            
            if not document:
                return {"success": True, "message": "No profile picture to delete"}
            
            # Soft delete document record
            document.deleted_at = timezone.now()
            document.save(update_fields=["deleted_at"])
            
            # Delete from storage
            file_path = document.storage_reference.replace(f"s3://{self.storage_service.bucket_name}/", "")
            self.storage_service.delete_file(file_path)
            
            # Clear profile picture URL
            self._update_profile_picture_url(user, None)
            
            self.audit_log(
                event_type="PROFILE_PICTURE_DELETED",
                details={
                    "user_id": str(user_id),
                    "document_id": str(document.document_id)
                }
            )
            
            return {"success": True, "message": "Profile picture deleted successfully", "data": {}}
            
        except Exception as e:
            self.log_error("Unexpected exception in Profile picture deletion: {}".format(str(e)), e)
            return {"success": False, "message": "Profile picture deletion failed", "errors": str(e)}
    
    def _validate_image(self, image_file: InMemoryUploadedFile) -> Dict:
        """Validate uploaded image file."""
        try:
            # Check file size
            if image_file.size > self.MAX_FILE_SIZE:
                return {"success": False, "message": f"File too large. Maximum size: {self.MAX_FILE_SIZE // (1024*1024)}MB"}
            
            # Check MIME type
            if image_file.content_type not in self.ALLOWED_IMAGE_TYPES:
                return {"success": False, "message": f"Invalid file type. Allowed: {', '.join(self.ALLOWED_IMAGE_TYPES)}"}
            
            # Validate image with PIL
            try:
                image = Image.open(image_file)
                image.verify()  # Verify it's a valid image
                image_file.seek(0)  # Reset file pointer
            except Exception:
                return {"success": False, "message": "Invalid or corrupted image file"}
            
            return {"success": True, "message": "Image validation successful"}
            
        except Exception as e:
            self.log_error("Unexpected exception in Image validation: {}".format(str(e)), e)
            return {"success": False, "message": "Image validation failed", "errors": str(e)}
    
    def _process_image(self, image_file: InMemoryUploadedFile) -> io.BytesIO:
        """Process and optimize image."""
        # Open image with PIL
        image = Image.open(image_file)
        
        # Convert to RGB if necessary (for JPEG)
        if image.mode in ('RGBA', 'LA', 'P'):
            # Create white background for transparent images
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
            image = background
        elif image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Resize if too large
        if image.size[0] > self.MAX_DIMENSIONS[0] or image.size[1] > self.MAX_DIMENSIONS[1]:
            image.thumbnail(self.MAX_DIMENSIONS, Image.Resampling.LANCZOS)
        
        # Save as optimized JPEG
        output = io.BytesIO()
        image.save(output, format='JPEG', quality=85, optimize=True)
        output.seek(0)
        
        return output
    
    def _create_document_record(self, user: User, file_name: str, file_size: int, 
                              storage_reference: str, file_path: str) -> UserDocument:
        """Create UserDocument record for profile picture."""
        
        # Get or create document type for profile pictures
        doc_type, _ = DocumentType.objects.get_or_create(
            code='PROFILE_PIC',
            defaults={
                'label': 'Profile Picture'
            }
        )
        
        # Get storage provider type
        storage_provider, _ = StorageProviderType.objects.get_or_create(
            code='S3', defaults={'label': 'Amazon S3'}
        )
        
        # Get document status
        status, _ = DocumentStatus.objects.get_or_create(
            code='VERIFIED', defaults={'label': 'Verified'}
        )  # Profile pics are auto-verified
        
        return UserDocument.objects.create(
            user=user,
            document_type=doc_type,
            file_name=file_name,
            mime_type='image/jpeg',
            file_size_bytes=file_size,
            storage_provider=storage_provider,
            storage_reference=storage_reference,
            status=status,
            metadata={
                'file_path': file_path,
                'processed': True,
                'auto_verified': True
            }
        )
    
    def _update_profile_picture_url(self, user: User, picture_url: Optional[str]):
        """Update profile picture URL in UserProfileDetail."""
        profile_detail, _ = UserProfileDetail.objects.get_or_create(user=user)
        profile_detail.profile_picture_url = picture_url
        profile_detail.save(update_fields=['profile_picture_url'])
    
    def _cleanup_old_profile_picture(self, user: User, current_document_id: str):
        """Soft delete old profile pictures."""
        old_documents = UserDocument.objects.filter(
            user=user,
            document_type__code='PROFILE_PIC',
            deleted_at__isnull=True
        ).exclude(document_id=current_document_id)
        
        for doc in old_documents:
            doc.deleted_at = timezone.now()
            doc.save(update_fields=["deleted_at"]) 
    
    def _generate_filename(self, original_name: str) -> str:
        """Generate unique filename for profile picture."""
        import uuid
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        
        return f"profile_pic_{timestamp}_{unique_id}.jpg"
