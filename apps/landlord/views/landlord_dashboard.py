import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.landlord.services.landlord_dashboard import LandlordDashboard
from apps.users.models import UserAuth
from apps.booking_engine.models import BookingMaster
from apps.landlord.utils.hostfully_utils import HostfullyUtils
from apps.booking_engine.models import BookingMaster


# Landlord-Dashboard: 1
class LandlordPropertyPerformanceAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            month = int(request.query_params.get('month', 0))
            year = int(request.query_params.get('year', 0))
            email = UserAuth.objects.get(pk=user_id).email
            if not (month and year):
                raise Exception('month, year query-params required.')

            response_payload = LandlordDashboard.get_property_performance(email=email, month=month, year=year)

        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Landlord-Dashboard: 2
class UpcomingMonthlyPayoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            email = UserAuth.objects.get(pk=user_id).email
            cur_date = datetime.datetime.now()
            month = request.query_params.get('month', cur_date.month)
            year = request.query_params.get('year', cur_date.year)
            response_payload = LandlordDashboard.get_upcoming_monthly_payout(email=email, month=month, year=year)
        except Exception as e:
            response_payload['error'] = str(e)
        return Response(response_payload)


# Landlord-Dashboard: 3
class MonthlyPayoutsByYearAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            year = int(request.query_params.get('year'))

            if not year:
                raise Exception('required query-params: year')

            email = UserAuth.objects.get(pk=user_id).email

            response_payload = LandlordDashboard.get_monthly_payout_by_year(email=email, year=year)
        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Landlord-Dashboard: 4
class MonthlyRevenueByYearAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            year = request.query_params.get('year')

            if not year:
                raise Exception('required query-params: year')

            email = UserAuth.objects.get(pk=user_id).email
            response_payload = LandlordDashboard.get_monthly_revenue_by_year(email=email, year=year)

        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Landlord-Dashboard: 5
class TopRatedPropertiesAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            month = int(request.query_params.get('month'))
            year = int(request.query_params.get('year'))

            if not (month and year):
                raise Exception('required query-params: month, year')

            response_payload = LandlordDashboard.get_top_rated_properties(month=month, year=year)

        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)

