"""
Storage service for handling file uploads.

Behavior:
- When settings.USE_S3 is True: use AWS S3 via boto3 (django-storages compatible).
- When settings.USE_S3 is False: use Django's default_storage (local filesystem).
"""

import boto3
import uuid
import hashlib
from datetime import datetime
from typing import Dict, BinaryIO
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from botocore.exceptions import ClientError, NoCredentialsError

from apps.common.services.base_service import DomainService
from apps.common.helpers.custom_exception import CustomAPIException


class StorageService(DomainService):
    """
    Unified storage service supporting Local filesystem (dev) and AWS S3 (production).
    """
    
    def __init__(self):
        super().__init__()
        self.use_s3 = getattr(settings, 'USE_S3', False)
        self.s3_client = self._get_s3_client() if self.use_s3 else None
        self.bucket_name = getattr(settings, 'AWS_STORAGE_BUCKET_NAME', None)
        
    def _get_s3_client(self):
        """Initialize S3 client when S3 is enabled."""
        try:
            return boto3.client(
                's3',
                endpoint_url=getattr(settings, 'AWS_S3_ENDPOINT_URL', None),
                aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', None),
                aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', None),
                region_name=getattr(settings, 'AWS_S3_REGION_NAME', None)
            )
        except NoCredentialsError:
            self.log_error("AWS credentials not configured")
            raise CustomAPIException("Storage service unavailable")
    
    def upload_file(self, file: BinaryIO, file_path: str, content_type: str = None) -> Dict:
        """
        Upload file to S3 or local and return metadata.
        """
        try:
            # Generate unique file path if not provided
            if not file_path:
                file_path = self._generate_file_path(getattr(file, 'name', 'upload.bin'))

            if self.use_s3 and self.s3_client and self.bucket_name:
                # Upload to S3
                extra_args = {}
                if content_type:
                    extra_args['ContentType'] = content_type

                self.s3_client.upload_fileobj(
                    file,
                    self.bucket_name,
                    file_path,
                    ExtraArgs=extra_args
                )

                storage_reference = f"s3://{self.bucket_name}/{file_path}"
                url = self._get_file_url(file_path)
            else:
                # Local filesystem using default_storage
                saved_path = default_storage.save(file_path, file)
                storage_reference = f"file://{saved_path}"
                url = self._get_file_url(saved_path)

            self.log_info(
                "File uploaded successfully",
                extra={
                    "file_path": file_path,
                    "bucket": self.bucket_name if self.use_s3 else None,
                    "content_type": content_type,
                    "use_s3": self.use_s3,
                }
            )

            return {
                "success": True,
                "message": "File uploaded successfully",
                "data": {
                    "storage_reference": storage_reference,
                    "file_path": file_path,
                    "bucket": self.bucket_name if self.use_s3 else None,
                    "url": url,
                }
            }

        except ClientError as e:
            self.log_error(f"S3 upload failed: {e}")
            return {"success": False, "message": "File upload failed", "errors": str(e)}
        except Exception as e:
            return {"success": False, "message": "File upload failed", "errors": str(e)}
    
    def get_presigned_upload_url(self, file_path: str, content_type: str, expires_in: int = 3600) -> Dict:
        """
        Generate presigned URL for direct client upload.
        """
        if not (self.use_s3 and self.s3_client and self.bucket_name):
            return {"success": False, "message": "Presigned upload URLs are only available when S3 is enabled"}
        try:
            conditions = [
                {"Content-Type": content_type},
                ["content-length-range", 1, settings.MAX_FILE_SIZE]
            ]

            presigned_post = self.s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=file_path,
                Fields={"Content-Type": content_type},
                Conditions=conditions,
                ExpiresIn=expires_in
            )

            return {
                "success": True,
                "message": "Presigned upload URL generated",
                "data": {
                    "upload_url": presigned_post['url'],
                    "fields": presigned_post['fields'],
                    "file_path": file_path,
                    "expires_in": expires_in
                }
            }

        except ClientError as e:
            self.log_error(f"Presigned URL generation failed: {e}")
            return {"success": False, "message": "Upload URL generation failed", "errors": str(e)}
    
    def get_presigned_download_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Generate presigned URL for file download; returns URL string or MEDIA URL for local.
        """
        if not (self.use_s3 and self.s3_client and self.bucket_name):
            # For local storage, serve via MEDIA_URL
            return self._build_media_url(file_path)
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': file_path},
                ExpiresIn=expires_in
            )
            return url

        except ClientError as e:
            self.log_error(f"Presigned download URL generation failed: {e}")
            raise CustomAPIException("Download URL generation failed")
    
    def delete_file(self, file_path: str) -> Dict:
        """
        Delete file from storage.
        """
        try:
            if self.use_s3 and self.s3_client and self.bucket_name:
                self.s3_client.delete_object(
                    Bucket=self.bucket_name,
                    Key=file_path
                )
            else:
                if default_storage.exists(file_path):
                    default_storage.delete(file_path)

            self.log_info(
                "File deleted successfully",
                extra={"file_path": file_path, "bucket": self.bucket_name if self.use_s3 else None}
            )

            return {"success": True, "message": "File deleted successfully"}

        except ClientError as e:
            self.log_error(f"S3 delete failed: {e}")
            return {"success": False, "message": "File deletion failed", "errors": str(e)}
    
    def _generate_file_path(self, original_filename: str) -> str:
        """Generate unique S3 key for file."""
        timestamp = datetime.now().strftime("%Y/%m/%d")
        unique_id = str(uuid.uuid4())
        
        # Extract file extension
        if '.' in original_filename:
            extension = original_filename.split('.')[-1].lower()
            return f"uploads/{timestamp}/{unique_id}.{extension}"
        else:
            return f"uploads/{timestamp}/{unique_id}"
    
    def _get_file_url(self, file_path: str) -> str:
        """Get URL for file depending on storage backend."""
        if self.use_s3:
            # Generate presigned URL for private buckets (1 day) or rely on public URL if configured
            try:
                return self.get_presigned_download_url(file_path, expires_in=86400)
            except Exception:
                # Fallback to S3 path-like URL if presign fails
                endpoint = getattr(settings, 'AWS_S3_ENDPOINT_URL', '') or f"https://{self.bucket_name}.s3.amazonaws.com"
                return f"{endpoint.rstrip('/')}/{self.bucket_name}/{file_path}"
        return self._build_media_url(file_path)

    def _build_media_url(self, file_path: str) -> str:
        base = getattr(settings, 'MEDIA_URL', '/media/')
        if not base.endswith('/'):
            base += '/'
        
        # For local development, include full domain and port
        if not self.use_s3:
            # Get domain from settings or use default localhost
            domain = getattr(settings, 'MEDIA_DOMAIN', '127.0.0.1')
            
            # Get port from settings or use default
            port = getattr(settings, 'DEV_SERVER_PORT', '8000')
            
            # Build full URL
            return f"http://{domain}:{port}{base}{file_path}"
        
        return f"{base}{file_path}"
    
    def validate_file(self, file: BinaryIO, allowed_types: list = None, max_size: int = None) -> Dict:
        """
        Validate uploaded file.
        
        Args:
            file: File object to validate
            allowed_types: List of allowed MIME types
            max_size: Maximum file size in bytes
            
        Returns:
            Validation result
        """
        try:
            # Check file size
            file.seek(0, 2)  # Seek to end
            file_size = file.tell()
            file.seek(0)  # Reset to beginning
            
            max_size = max_size or settings.MAX_FILE_SIZE
            if file_size > max_size:
                raise ValidationError(f"File too large. Maximum size: {max_size} bytes")
            
            # Check MIME type
            if allowed_types and hasattr(file, 'content_type'):
                if file.content_type not in allowed_types:
                    raise ValidationError(f"Invalid file type. Allowed: {allowed_types}")
            
            # Generate file hash for integrity
            file_hash = hashlib.md5()
            for chunk in iter(lambda: file.read(4096), b""):
                file_hash.update(chunk)
            file.seek(0)  # Reset to beginning
            
            return {
                "success": True,
                "message": "File validation successful",
                "data": {
                    "file_size": file_size,
                    "content_type": getattr(file, 'content_type', 'unknown'),
                    "file_hash": file_hash.hexdigest(),
                    "is_valid": True
                }
            }
            
        except ValidationError as e:
            return {"success": False, "message": str(e)}
        except Exception as e:
            return {"success": False, "message": "File validation failed", "errors": str(e)}
