from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_dashboard.services import Offers
from apps.master import util


class AllOffersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Offers.get_all_offers()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class CoOwnersOffersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Offers.get_co_owners_offers()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class InvestorOffersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Offers.get_investor_offers()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class LandlordOffersAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Offers.get_landlord_offers()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class CouponOffersDetailsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Offers.get_offers_coupon_details()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

