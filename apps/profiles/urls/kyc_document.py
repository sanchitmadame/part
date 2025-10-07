"""
URL configuration for KYC document upload endpoints.
"""

from django.urls import path
from apps.profiles.views.kyc_document import (
    KycDocumentUploadView,
    KycDocumentListView,
    KycDocumentStatusView,
    KycDocumentDeleteView,
    KycDocumentViewView,
)

urlpatterns = [
    # KYC Document Upload
    path(
        "me/kyc/documents/upload/",
        KycDocumentUploadView.as_view(),
        name="kyc-document-upload"
    ),
    
    # List all KYC documents
    path(
        "me/kyc/documents/",
        KycDocumentListView.as_view(),
        name="kyc-document-list"
    ),
    
    # Get specific document status
    path(
        "me/kyc/documents/<uuid:document_id>/status/",
        KycDocumentStatusView.as_view(),
        name="kyc-document-status"
    ),
    
    # Get document view URL
    path(
        "me/kyc/documents/<uuid:document_id>/view/",
        KycDocumentViewView.as_view(),
        name="kyc-document-view"
    ),
    
    # Delete specific document
    path(
        "me/kyc/documents/<uuid:document_id>/delete/",
        KycDocumentDeleteView.as_view(),
        name="kyc-document-delete"
    ),
]
