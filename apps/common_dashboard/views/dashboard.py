from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_dashboard.services import Dashboard
from apps.master import util
from apps.users.models import ProfileTable


class WelComeUserNameAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            profile = ProfileTable.objects.get(user_auth=user_id)

            data = {
                "name": profile.first_name if profile.first_name else "-"
            }
            return Response(util.success(self, msg=data))
        except ProfileTable.DoesNotExist:
            return Response(util.error(self, 'Profile not found', 'No matching profile for given user_id'))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class ProfileCompletePercentageAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = Dashboard.get_profile_complete_status(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class PersonalDetailsAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def put(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = Dashboard.get_profile_complete_status(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))

    #
    # def put(self, request, user_id):
    #     try:
    #         pass
    #         # {
    #         #     "profile_picture": "binary_file",
    #         #     "recovery_mail": "mayuri@yopmail.com" ,
    #         #     "recovery_phone_number_code": "+91",
    #         #     "recovery_phone_number": "7686954321",
    #         #     "date_of_birth": "06-10-1999",
    #         #     "home_add_line1": "Ward no 2",
    #         #     "home_add_line2": "new Nagpur",
    #         #     "country":3,
    #         #     "state":2,
    #         #     "city":1,
    #         #     "zipcode":123456,
    #         #     "billing_add_line1": "Ward no 2",
    #         #     "billing_add_line2": "new Nagpur",
    #         #     "country_id": 3,
    #         #     "state_id": 2,
    #         #     "city_id": 1,
    #         #     "billing_zipcode": 123456,
    #         #     "profile_status" : True
    #         # }
    #
    #         # {
    #         #     "pin" : 123456,
    #         #     "confirm_pin": 123456
    #         # }
    #
    #         # {
    #         #     "message": "PIN Set Successfully.",
    #         #     "status": "success",
    #         #     "code": 200
    #         # }
    #         # {"language":[{
    #         #     "id":1,
    #         #     "language_name":"American English",
    #         #     "logo_language":"binary_file",
    #         # },
    #         # {
    #         #     "id": 2,
    #         #     "language_name": "English",
    #         #     "logo_language": "binary_file",
    #         # },
    #         # {
    #         #     "id": 3,
    #         #     "language_name": "Hindi",
    #         #     "logo_language": "binary_file",
    #         # }
    #         # ]}
    #
    #         # data={
    #         #     "currency":[
    #         #         {
    #         #             "id": 2,
    #         #             "currency": "EUR",
    #         #             "currency_symbol": "€",
    #         #         },
    #         #         {
    #         #             "id": 1,
    #         #             "currency": "EGP",
    #         #             "currency_symbol": "ج.م",
    #         #         },
    #         #         {
    #         #             "id": 34,
    #         #             "currency": "USD",
    #         #             "currency_symbol": "$",
    #         #         },
    #         #         {
    #         #             "id": 32,
    #         #             "currency": "INR",
    #         #             "currency_symbol": "₹",
    #         #         }
    #         #     ]
    #         # }
    #
    #         # {
    #         #     "user_id": 1,
    #         #     "language": 1,
    #         #     "currency": 2,
    #         #     "timezone":3
    #         # }
    #
    #         # Notification
    #         # data = {
    #         #     "notification":[
    #         #         {
    #         #             "id":1,
    #         #             "logo": "binary_file",
    #         #             "title":"New Co-ownership Opportunity",
    #         #             "description":"A new beachfront property is available for co-ownership in miami",
    #         #         },
    #         #         {
    #         #             "id": 1,
    #         #             "logo": "binary_file",
    #         #             "title": "Investment Distribution",
    #         #             "description":"A new beachfront property is available for co-ownership in miami",
    #         #         },
    #         #         {
    #         #             "id": 1,
    #         #             "logo": "binary_file",
    #         #             "title": "New Booking Request",
    #         #             "description":"A new beachfront property is available for co-ownership in miami",
    #         #         },
    #         #     ]
    #         # }
    #
    #         # data = {
    #         #     "all_notification": 23,
    #         #     "read_notification": 20,
    #         #     "unread_notification":3
    #         # }
    #
    #         # data = {
    #         #     "message": {
    #         #         "offers_co_owners": [
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": "01-05-2025",
    #         #                 "ribbon": None
    #         #             },
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": None,
    #         #                 "ribbon": "Limited period offer"
    #         #             }
    #         #         ],
    #         #         "offers_investor": [
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": "01-05-2025",
    #         #                 "ribbon": None
    #         #             },
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": None,
    #         #                 "ribbon": "Limited period offer"
    #         #             }
    #         #         ],
    #         #         "offers_landlord": [
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": "01-05-2025",
    #         #                 "ribbon": None
    #         #             },
    #         #             {
    #         #                 "logo": "binary_file",
    #         #                 "offer_title": "20% off on Premium Beach Properties.",
    #         #                 "date": None,
    #         #                 "ribbon": "Limited period offer"
    #         #             }
    #         #         ],
    #         #     },
    #         #     "status": "success",
    #         #     "code": 200
    #         # }
    #
    #         # data = {
    #         #     "message":[
    #         #         {
    #         #             "logo": "binary_file",
    #         #             "offer_title": "20% off on Premium Beach Properties.",
    #         #             "date": "01-05-2025",
    #         #             "ribbon": None
    #         #         },
    #         #         {
    #         #             "logo": "binary_file",
    #         #             "offer_title": "20% off on Premium Beach Properties.",
    #         #             "date": None,
    #         #             "ribbon": "Limited period offer"
    #         #         },
    #         #         {
    #         #             "logo": "binary_file",
    #         #             "offer_title": "20% off on Premium Beach Properties.",
    #         #             "date": "01-05-2025",
    #         #             "ribbon": None
    #         #         },
    #         #         {
    #         #             "logo": "binary_file",
    #         #             "offer_title": "20% off on Premium Beach Properties.",
    #         #             "date": None,
    #         #             "ribbon": "Limited period offer"
    #         #         }
    #         #     ],
    #         #     "status": "success",
    #         #     "code": 200
    #         # }
    #
    #         data = {
    #             "message":[
    #                 {
    #                     "user_id": 1,
    #                     "account_type": {
    #                         "id":1,
    #                         "account_type":"Saving"
    #                     },
    #                     "bank_name": "SBI",
    #                     "account_holder_name": "Mayuri Sonwane",
    #                     "routing_number": "123456789",
    #                     "account_number": "1234567879123"
    #                 },
    #                 {
    #                     "user_id": 1,
    #                     "account_type": {
    #                         "id":1,
    #                         "account_type":"Saving"
    #                     },
    #                     "bank_name": "SBI",
    #                     "account_holder_name": "Mayuri Sonwane",
    #                     "routing_number": "123456789",
    #                     "account_number": "1234567879123"
    #                 },
    #                 {
    #                     "user_id": 1,
    #                     "account_type": {
    #                         "id":1,
    #                         "account_type":"Saving"
    #                     },
    #                     "bank_name": "SBI",
    #                     "account_holder_name": "Mayuri Sonwane",
    #                     "routing_number": "123456789",
    #                     "account_number": "1234567879123"
    #                 },
    #             ],
    #             "status": "success",
    #             "code": 200
    #         }
    #
    #         d = {
    #
    #         }
    #         data1 ={}
    #
    #         data2={
    #             "message": "Bank Details Update Successfully.",
    #             "status": "success",
    #             "code": 200
    #         }
    #
    #
    #
    #
    #
    #
    #
    #     except Exception as e:
    #         return Response(util.error(self, 'Something Went Wrong', str(e)))
    #


class LanguageAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Dashboard.get_language()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class CurrencyAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Dashboard.get_currency()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class TimeZoneAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Dashboard.get_timezone()
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class PreferenceAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            return Response(util.success(self, 'preference created successfully.'.title()))

            # serializer = SharePriceMasterWriteSerializer(data=request.data)
            # if serializer.is_valid():
            #     serializer.save()
            #     return Response(util.success(self, 'preference created successfully.'.title()))
            # else:
            #     errors = util.format_serializer_errors(ser_errors=serializer.errors)
            #     if 'non_field_errors' in errors:
            #         errors = errors.replace('non_field_errors:', '').title()
            #         return Response(util.error(self, errors, errors))
            #     raise ValueError(errors)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong.', str(e)))


    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = Dashboard.get_preference(user_id=user_id)
            return Response(util.success(self, msg=data))
            # preference = Preference.objects.get(user=user_id)
            # serializer = PreferenceSerializer(preference)
            # return Response(util.success(self, msg=serializer.data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class NotificationsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = Dashboard.get_notification(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class NotificationCountAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            data = Dashboard.get_notification_count(user_id=user_id)
            return Response(util.success(self, msg=data))
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


