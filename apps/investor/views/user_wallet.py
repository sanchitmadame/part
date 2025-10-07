from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investor.services.portfolio import UserWalletDashboardOverview
from apps.master import util


class UserWalletDashboardAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        try:
            data = UserWalletDashboardOverview.get_wallet_dashboard_data(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))
