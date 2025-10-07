from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_dashboard.services import MyRewards
from apps.master import util

class TotalRewardsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = MyRewards.get_total_rewards(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class PendingRewardsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = MyRewards.get_pending_rewards(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class AvailableWithdrawalAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = MyRewards.get_available_withdrawal(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class RewardsHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = MyRewards.get_rewards_history(user_id=user_id)
            return Response(util.success(self, msg=data))

            # rewards =  Rewards.objects.filter(user_id= user_id)
            # serializer = RewardsSerializer(rewards)
            # return Response(util.success(self, msg=serializer.data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))