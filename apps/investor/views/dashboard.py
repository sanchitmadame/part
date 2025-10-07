from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investor.models import ProfileStatus, KnowledgeMaster
from apps.investor.serializers.masters import (
    ProfileStatusReadSerializer, KnowledgeMasterSerializer
)
from apps.investor.services.dashboard import Dashboard
from apps.master import util


class OnboardingStatusAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            queryset = ProfileStatus.objects.filter(user_id=user_id)
            serializer = ProfileStatusReadSerializer(queryset, many=True)
            data = serializer.data
            if not data:
                data = ProfileStatusReadSerializer.custom_empty_response_data(user_id=user_id)

            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TotalInvestmentsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            data = Dashboard.get_total_investment(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class PortfolioAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            data = Dashboard.get_portfolio_data(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class KnowledgeAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            queryset = KnowledgeMaster.objects.filter(is_active=True)
            serializer = KnowledgeMasterSerializer(queryset, many=True)
            return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TransactionHistoryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            data = Dashboard.get_transaction_history(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))
