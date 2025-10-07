import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.landlord.services.unit_performance import UnitPerformance
from apps.users.models import UserAuth


# Unit/Property Performance: 1
class PropertyPerformanceAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id):

        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            month = int(request.query_params.get('month', 0))
            year = int(request.query_params.get('year', 0))

            if not (month and year):
                raise Exception('month, year query-params required.')

            email = request.user.email
            response_payload = UnitPerformance.get_property_performance(property_id=listing_id, month=month, year=year, email=email)

        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Unit/Property Performance: 2
class NetRevenueAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            response_payload = UnitPerformance.get_net_revenue(property_id=listing_id)
        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Unit/Property Performance: 3
class PropertyNightsReservedAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            year = int(request.query_params.get('year', 0))

            if not year:
                raise Exception('year query-params required.')

            response_payload = UnitPerformance.get_property_nights_reserved(property_id=listing_id, year=year)

        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Unit/Property Performance: 4
class BookingsAvailabilityAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id, user_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            month = int(request.query_params.get('month', 0))
            year = int(request.query_params.get('year', 0))

            if not (month and year):
                raise Exception('month, year query-params required.')
            email = UserAuth.objects.get(pk=user_id).email
            response_payload = UnitPerformance.get_bookings_availability(email=email, property_id=listing_id, month=month, year=year)
        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Unit/Property Performance: 5
class PropertyReviewsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            response_payload = UnitPerformance.get_property_reviews(property_id=listing_id)
        except Exception as e:
            response_payload['error'] = str(e)

        return Response(response_payload)


# Unit/Property Performance: 6
class LandlordBookingAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        response_payload = {'status_code': 400, 'data': None, 'error': None}

        try:
            user_id = request.query_params.get('user_id', None)
            detailed_resp = request.query_params.get('detailed_resp') == 'true'

            if not user_id:
                raise Exception('required query-param: user_id')

            response_payload = UnitPerformance.get_landlord_bookings(user_id=user_id, detailed_resp=detailed_resp)
        except Exception as e:
            response_payload['error'] = str(e)
        return Response(response_payload)

    def post(self, request):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            data = request.data
            data['start_date'] = datetime.datetime.strptime(data['start_date'], '%d-%m-%Y').strftime('%Y-%m-%d')
            data['end_date'] = datetime.datetime.strptime(data['end_date'], '%d-%m-%Y').strftime('%Y-%m-%d')

            data.update({
                'email': UserAuth.objects.get(pk=request.data['user_id']).email,
                'status': 'BOOKED',
                'lead_type': 'BOOKING',
                'check_in_local_date': data['start_date'],
                'check_out_local_date': data['end_date'],
            })
            response_payload = UnitPerformance.create_landlord_booking(data=request.data)
            return Response(response_payload)
        except Exception as e:
            response_payload['error'] = str(e)
        return Response(response_payload)


class UpcomingMonthlyPayoutByPropertyAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id, listing_id):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        try:
            email = UserAuth.objects.get(pk=user_id).email
            cur_date = datetime.datetime.now()
            month = request.query_params.get('month', cur_date.month)
            year = request.query_params.get('year', cur_date.year)
            response_payload = UnitPerformance.get_upcoming_monthly_payout(email=email, month=month, year=year, property_id=listing_id)
        except Exception as e:
            response_payload['error'] = str(e)
        return Response(response_payload)
