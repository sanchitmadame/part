from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_dashboard.services import ReferAndEarn
from apps.master import util

class ReferralCodeAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_referral_code(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TotalCashAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_total_cash_earn(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class PendingCashAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_pending_cash(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class SignUpAndCustomerAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_customer(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class ReferralHistoryAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_referral_history(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TermsAndConditionsAPIView(APIView):

    def get(self, request, user_id):
        try:
            data = ReferAndEarn.get_terms_and_condition(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

