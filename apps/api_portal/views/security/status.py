from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.services.security.status_service import SecurityStatusAggregator


class SecurityStatusView(APIView):
    """
    Get unified security status for the authenticated user (password, authenticator app, PIN, SMS).
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Security"], operation_summary="Get unified security status"
    )
    def get(self, request, *args, **kwargs):
        aggregator = SecurityStatusAggregator(request=request, user=request.user)
        data = aggregator.get_status(request.user)
        return Response(data, status=status.HTTP_200_OK)
