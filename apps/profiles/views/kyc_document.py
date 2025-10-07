"""
KYC Document API views for document upload, listing, and status management.
"""

from rest_framework import permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.conf import settings

from apps.common.helpers.response import CustomResponse
from apps.profiles.services.kyc_document_service import KycDocumentService
from apps.profiles.serializers.kyc_document import (
    KycDocumentUploadSerializer,
    KycDocumentListSerializer,
    KycDocumentStatusSerializer,
    KycDocumentUploadResponseSerializer,
    KycDocumentDeleteSerializer,
)
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent


class KycDocumentUploadView(APIView):
    """
    Handle KYC document uploads.
    Supports various document types for identity verification.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Upload KYC document for identity verification",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'document_type': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    enum=[
                        'ID_PROOF_FRONT', 'ID_PROOF_BACK', 'PASSPORT', 
                        'DRIVING_LICENSE', 'SELFIE_WITH_ID', 'ADDRESS_PROOF',
                        'UTILITY_BILL', 'BANK_STATEMENT', 'BUSINESS_REGISTRATION',
                        'TAX_IDENTIFICATION', 'ARTICLES_OF_INCORPORATION',
                        'PROOF_OF_ADDRESS_BUSINESS', 'DIRECTOR_ID'
                    ],
                    description='Type of KYC document to upload'
                ),
                'document_file': openapi.Schema(
                    type=openapi.TYPE_FILE,
                    description='KYC document file (PDF, JPEG, PNG, max 10MB)'
                ),
                'country_context': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    maxLength=2,
                    description='Country code for document context (e.g., US, IN)'
                )
            },
            required=['document_type', 'document_file']
        ),
        responses={
            200: openapi.Response(
                description="KYC document uploaded successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING),
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'document_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'document_type': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_name': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_size': openapi.Schema(type=openapi.TYPE_INTEGER),
                                'upload_timestamp': openapi.Schema(type=openapi.TYPE_STRING),
                                'status': openapi.Schema(type=openapi.TYPE_STRING),
                                'storage_reference': openapi.Schema(type=openapi.TYPE_STRING)
                            }
                        )
                    }
                )
            ),
            400: openapi.Response(description="Invalid file or validation error"),
            500: openapi.Response(description="Upload failed")
        }
    )
    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_UPLOADED,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "document_type": request.data.get('document_type'),
            "file_size": request.FILES.get('document_file').size if request.FILES.get('document_file') else None,
            "country_context": request.data.get('country_context')
        },
    )
    def post(self, request):
        """Upload KYC document."""
        try:
            # Validate request data
            serializer = KycDocumentUploadSerializer(data=request.data)
            if not serializer.is_valid():
                return CustomResponse().error_response(
                    error_message="Validation failed",
                    errors=serializer.errors,
                    status_code=400
                )
            
            # Check if document file is provided
            if 'document_file' not in request.FILES:
                return CustomResponse().error_response(
                    error_message="No document file provided",
                    status_code=400
                )
            
            document_file = request.FILES['document_file']
            validated_data = serializer.validated_data
            
            # Initialize service and upload document
            kyc_service = KycDocumentService()
            
            result = kyc_service.upload_kyc_document(
                user_id=str(request.user.user_id),
                document_type=validated_data['document_type'],
                file=document_file,
                country_context=validated_data.get('country_context')
            )
            
            if result['success']:
                return CustomResponse().success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                return CustomResponse().error_response(
                    error_message=result['message'],
                    status_code=400
                )
                
        except Exception as e:
            return CustomResponse().error_response(
                error_message=f"KYC document upload failed: {str(e)}",
                status_code=500
            )


class KycDocumentListView(APIView):
    """
    List all KYC documents for the authenticated user.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get all KYC documents for the authenticated user",
        responses={
            200: openapi.Response(
                description="KYC documents retrieved successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING),
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'documents': openapi.Schema(
                                    type=openapi.TYPE_ARRAY,
                                    items=openapi.Schema(
                                        type=openapi.TYPE_OBJECT,
                                        properties={
                                            'document_id': openapi.Schema(type=openapi.TYPE_STRING),
                                            'document_type': openapi.Schema(type=openapi.TYPE_STRING),
                                            'document_type_label': openapi.Schema(type=openapi.TYPE_STRING),
                                            'file_name': openapi.Schema(type=openapi.TYPE_STRING),
                                            'file_size': openapi.Schema(type=openapi.TYPE_INTEGER),
                                            'mime_type': openapi.Schema(type=openapi.TYPE_STRING),
                                            'status': openapi.Schema(type=openapi.TYPE_STRING),
                                            'status_label': openapi.Schema(type=openapi.TYPE_STRING),
                                            'upload_timestamp': openapi.Schema(type=openapi.TYPE_STRING),
                                            'verification_timestamp': openapi.Schema(type=openapi.TYPE_STRING),
                                            'expiry_date': openapi.Schema(type=openapi.TYPE_STRING),
                                            'country_context': openapi.Schema(type=openapi.TYPE_STRING),
                                            'document_url': openapi.Schema(type=openapi.TYPE_STRING, description='Secure URL to view/download the document')
                                        }
                                    )
                                ),
                                'verification_status': openapi.Schema(type=openapi.TYPE_OBJECT),
                                'total_documents': openapi.Schema(type=openapi.TYPE_INTEGER)
                            }
                        )
                    }
                )
            ),
            500: openapi.Response(description="Retrieval failed")
        }
    )
    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "total_documents": response.data.get('data', {}).get('total_documents', 0) if hasattr(response, 'data') else 0
        },
    )
    def get(self, request):
        """Get all KYC documents for the user."""
        try:
            kyc_service = KycDocumentService()
            
            result = kyc_service.get_user_kyc_documents(
                user_id=str(request.user.user_id)
            )
            
            if result['success']:
                return CustomResponse().success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                return CustomResponse().error_response(
                    error_message=result['message'],
                    status_code=500
                )
                
        except Exception as e:
            return CustomResponse().error_response(
                error_message=f"KYC documents retrieval failed: {str(e)}",
                status_code=500
            )


class KycDocumentStatusView(APIView):
    """
    Get status of a specific KYC document.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get status of a specific KYC document",
        manual_parameters=[
            openapi.Parameter(
                'document_id',
                openapi.IN_PATH,
                description="UUID of the document",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="Document status retrieved successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING),
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'document_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'document_type': openapi.Schema(type=openapi.TYPE_STRING),
                                'document_type_label': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_name': openapi.Schema(type=openapi.TYPE_STRING),
                                'status': openapi.Schema(type=openapi.TYPE_STRING),
                                'status_label': openapi.Schema(type=openapi.TYPE_STRING),
                                'upload_timestamp': openapi.Schema(type=openapi.TYPE_STRING),
                                'verification_timestamp': openapi.Schema(type=openapi.TYPE_STRING),
                                'expiry_date': openapi.Schema(type=openapi.TYPE_STRING),
                                'country_context': openapi.Schema(type=openapi.TYPE_STRING)
                            }
                        )
                    }
                )
            ),
            404: openapi.Response(description="Document not found"),
            500: openapi.Response(description="Retrieval failed")
        }
    )
    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_METADATA_READ,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "document_id": kwargs.get('document_id')
        },
    )
    def get(self, request, document_id):
        """Get status of a specific KYC document."""
        try:
            kyc_service = KycDocumentService()
            
            result = kyc_service.get_document_status(
                user_id=str(request.user.user_id),
                document_id=document_id
            )
            
            if result['success']:
                return CustomResponse().success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                status_code = result.get('status_code', 500)
                return CustomResponse().error_response(
                    error_message=result['message'],
                    status_code=status_code
                )
                
        except Exception as e:
            return CustomResponse().error_response(
                error_message=f"Document status retrieval failed: {str(e)}",
                status_code=500
            )


class KycDocumentDeleteView(APIView):
    """
    Delete a KYC document.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Delete a KYC document",
        manual_parameters=[
            openapi.Parameter(
                'document_id',
                openapi.IN_PATH,
                description="UUID of the document to delete",
                type=openapi.TYPE_STRING,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="Document deleted successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING),
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(type=openapi.TYPE_OBJECT)
                    }
                )
            ),
            404: openapi.Response(description="Document not found"),
            500: openapi.Response(description="Deletion failed")
        }
    )
    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_DELETED,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "document_id": kwargs.get('document_id')
        },
    )
    def delete(self, request, document_id):
        """Delete a KYC document."""
        try:
            kyc_service = KycDocumentService()
            
            result = kyc_service.delete_kyc_document(
                user_id=str(request.user.user_id),
                document_id=document_id
            )
            
            if result['success']:
                return CustomResponse().success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                status_code = result.get('status_code', 500)
                return CustomResponse().error_response(
                    error_message=result['message'],
                    status_code=status_code
                )
                
        except Exception as e:
            return CustomResponse().error_response(
                error_message=f"Document deletion failed: {str(e)}",
                status_code=500
            )


class KycDocumentViewView(APIView):
    """
    Get a secure URL to view/download a KYC document.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_description="Get secure URL to view/download a KYC document",
        manual_parameters=[
            openapi.Parameter(
                'document_id',
                openapi.IN_PATH,
                description="UUID of the document",
                type=openapi.TYPE_STRING,
                required=True
            ),
            openapi.Parameter(
                'expires_in',
                openapi.IN_QUERY,
                description="URL expiration time in seconds (default: 3600)",
                type=openapi.TYPE_INTEGER,
                required=False
            )
        ],
        responses={
            200: openapi.Response(
                description="Document URL generated successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'status': openapi.Schema(type=openapi.TYPE_STRING),
                        'code': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'message': openapi.Schema(type=openapi.TYPE_STRING),
                        'data': openapi.Schema(
                            type=openapi.TYPE_OBJECT,
                            properties={
                                'document_id': openapi.Schema(type=openapi.TYPE_STRING),
                                'document_type': openapi.Schema(type=openapi.TYPE_STRING),
                                'document_type_label': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_name': openapi.Schema(type=openapi.TYPE_STRING),
                                'mime_type': openapi.Schema(type=openapi.TYPE_STRING),
                                'file_size': openapi.Schema(type=openapi.TYPE_INTEGER),
                                'document_url': openapi.Schema(type=openapi.TYPE_STRING),
                                'expires_in': openapi.Schema(type=openapi.TYPE_INTEGER),
                                'expires_at': openapi.Schema(type=openapi.TYPE_STRING)
                            }
                        )
                    }
                )
            ),
            404: openapi.Response(description="Document not found"),
            500: openapi.Response(description="URL generation failed")
        }
    )
    @audit_log_event(
        event_type=AuditEvent.KYC_DOCUMENT_DOWNLOAD_REQUESTED,
        log_type="PII",
        get_details=lambda request, response, *args, **kwargs: {
            "document_id": kwargs.get('document_id'),
            "expires_in": request.query_params.get('expires_in', 3600)
        },
    )
    def get(self, request, document_id):
        """Get secure URL to view/download a KYC document."""
        try:
            # Get expiration time from query params (default: from settings)
            default_expires_in = getattr(settings, 'KYC_DOCUMENT_URL_EXPIRES_IN', 3600)
            max_expires_in = getattr(settings, 'KYC_DOCUMENT_URL_MAX_EXPIRES_IN', 86400)
            
            expires_in = int(request.query_params.get('expires_in', default_expires_in))
            
            # Validate expiration time (max from settings)
            if expires_in > max_expires_in:
                expires_in = max_expires_in
            
            kyc_service = KycDocumentService()
            
            result = kyc_service.get_document_url(
                user_id=str(request.user.user_id),
                document_id=document_id,
                expires_in=expires_in
            )
            
            if result['success']:
                return CustomResponse().success_response(
                    data=result['data'],
                    message=result['message']
                )
            else:
                status_code = result.get('status_code', 500)
                return CustomResponse().error_response(
                    error_message=result['message'],
                    status_code=status_code
                )
                
        except ValueError:
            return CustomResponse().error_response(
                error_message="Invalid expires_in parameter. Must be a number.",
                status_code=400
            )
        except Exception as e:
            return CustomResponse().error_response(
                error_message=f"Document URL generation failed: {str(e)}",
                status_code=500
            )
