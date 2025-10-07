"""
GDPR-related views for handling data export and account deletion requests.
"""

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.authentication import CustomJWTAuthentication


class DataExportView(generics.GenericAPIView):
    """
    POST /profiles/me/data-export/request/ - Request a full export of the user's data (GDPR)
    
    Initiates an async export process that will compile all user data and make it available for download.
    """
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        # TODO: Implement data export generation logic
        return Response(
            {"detail": "Data export request received. You will be notified when it's ready to download."},
            status=status.HTTP_202_ACCEPTED
        )


class AccountDeletionView(generics.GenericAPIView):
    """
    POST /profiles/me/delete/ - Request account deletion (GDPR)
    
    Initiates the account deletion process, which may include:
    - Immediate soft deletion
    - Scheduling hard deletion after retention period
    - Anonymization of data that must be retained
    """
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        # TODO: Implement account deletion logic
        return Response(
            {"detail": "Account deletion request received. Your account will be processed for deletion."},
            status=status.HTTP_202_ACCEPTED
        ) 