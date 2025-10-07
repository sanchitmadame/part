import datetime

from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.booking_engine.models import PropertyModel, BookingMaster,GuestInfo
from apps.landlord.serializers import PropertyGetSerializer, UserPropertyDetailsSerializer, PropertyBookingsSerializer
from apps.master import util
from apps.users.models import UserAuth
from apps.landlord.models import MapRentalProperty, LandlordProperty
from apps.landlord.services.other_services import OthersServices
from apps.landlord.utils.hostify_utils import HostifyUtils, AsyncHostifyUtils


# Get all hostify property of user
class UserAssignedPropertiesAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    # # hostfully
    # def get(self, request, user_id):
    #     try:
    #         email = UserAuth.objects.get(pk=user_id).email
    #         data = OthersServices.get_user_properties(email=email)
    #         return Response(util.success(self, data))
    #     except Exception as e:
    #         return Response(util.error(self, 'Something went wrong!', str(e)))

    # local database
    def get(self, request, user_id):
        try:
            user = UserAuth.objects.get(pk=user_id)

            # Get all property UIDs for this landlord
            property_ids = (
                LandlordProperty.objects
                .filter(user=user)
                .values_list('property__property_uid', flat=True)  # get property_uid directly
            )

            # Get properties using property_uid
            properties = PropertyModel.objects.filter(property_uid__in=property_ids)

            serializer = PropertyGetSerializer(properties, many=True)
            data = {
                'new_listings_count': properties.count(),
                'new_listings': serializer.data
            }

            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)))


# get All user Property Booking
class PropertyBookingsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    # # hostfully
    # def get(self, request, listing_id):
    #     try:
    #         data = OthersServices.get_bookings(property_id=listing_id)
    #         response_data = {'reservations': data, 'total': len(data)}
    #         return Response(util.success(self, response_data))
    #     except Exception as e:
    #         return Response(util.error(self, 'Something went wrong!', str(e)))

    # local database
    def get(self, request, listing_id):
        try:
            status_param = request.GET.get('status')
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            now = datetime.datetime.now().date()

            bookings = BookingMaster.objects.none()  # default empty queryset

            if status_param is not None:
                try:
                    status = int(status_param)
                except ValueError:
                    return Response(util.error(self, msg="Invalid status value", errmsg="Status must be an integer"))

                if status == 1:  # Upcoming bookings
                    bookings = BookingMaster.objects.filter(
                        pms_property_uid=listing_id,
                        pms_booking_status="BOOKED",
                        checkout_date__date__gt=now
                    )
                elif status == 2:  # Past bookings
                    bookings = BookingMaster.objects.filter(
                        pms_property_uid=listing_id,
                        pms_booking_status="BOOKED",
                        checkout_date__date__lte=now
                    )
                elif status == 3:  # Closed/Cancelled/Declined
                    bookings = BookingMaster.objects.filter(
                        pms_property_uid=listing_id,
                        pms_booking_status__in=["CLOSED", "CANCELLED", "DECLINED"]
                    )
            else:
                # All except NEW and PENDING
                bookings = BookingMaster.objects.filter(
                    pms_property_uid=listing_id
                ).exclude(
                    pms_booking_status__in=["NEW", "PENDING"]
                )

            paginated_queryset = paginator.paginate_queryset(bookings, request)
            serializer = PropertyBookingsSerializer(paginated_queryset, many=True)

            response_data = {
                'reservations': serializer.data,
                'total': bookings.count()
            }
            return Response(util.success(self, response_data))

        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)))


# get All user Property transaction
class PropertyTransactionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, listing_id):
        try:
            data, error_msg = OthersServices.get_property_transactions(property_id=listing_id)
            if error_msg:
                return Response(util.error(self,  error_msg, error_msg))

            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self,  'Something went wrong!', str(e)))


# get user properties details
class UserPropertyDetailsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    # # hostfully
    # def get(self, request, user_id):
    #     try:
    #         email = UserAuth.objects.get(pk=user_id).email
    #         data = OthersServices.get_properties_with_avg_reviews(email=email)
    #         return Response(util.success(self, data))
    #     except Exception as e:
    #         return Response(util.error(self, 'Something went wrong!', str(e)))


    # local database
    def get(self, request, user_id):
        try:
            status_param = request.GET.get('status')
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page

            user  = UserAuth.objects.get(pk=user_id)
            property_ids = (
                LandlordProperty.objects
                .filter(user=user)
                .values_list('property__property_uid', flat=True)  # get property_uid directly
            )

            today = datetime.datetime.now().date()

            properties = PropertyModel.objects.filter(property_uid__in=property_ids)

            if status_param is not None:
                try:
                    status = int(status_param)
                except ValueError:
                    return Response(util.error(self, msg="Invalid status value", errmsg="Status must be an integer"))

                if status == 1: # Occupied: properties with active BOOKING today
                    occupied_property_ids = BookingMaster.objects.filter(
                        pms_property_uid__in=property_ids,
                        checkin_date__lte=today,
                        checkout_date__gt=today,
                        pms_booking_type__iexact='BOOKING'
                    ).values_list('pms_property_uid', flat=True).distinct()

                    properties = PropertyModel.objects.filter(property_uid__in=occupied_property_ids)

                elif status == 2: # Vacant: exclude properties with active BOOKING today

                    today_bookings = BookingMaster.objects.filter(
                        pms_property_uid__in=property_ids,
                        checkin_date__lte=today,
                        checkout_date__gt=today
                    )

                    occupied_ids = today_bookings.filter(
                        pms_booking_type__iexact='BOOKING'
                    ).values_list('pms_property_uid', flat=True)

                    vacant_property_ids = PropertyModel.objects.filter(
                        property_uid__in=property_ids
                    ).exclude(property_uid__in=occupied_ids).values_list('property_uid', flat=True)

                    properties = PropertyModel.objects.filter(property_uid__in=vacant_property_ids)

            paginated_queryset = paginator.paginate_queryset(properties, request)
            serializer = UserPropertyDetailsSerializer(paginated_queryset, many=True)
            data = {
                'new_listings_count': properties.count(),
                'new_listings': serializer.data
            }

            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)))


class BookingOnHoldCheck(APIView):
    def get(self, request, listing_id):
        try:
            start_date = request.GET.get('checkin_date')
            end_date = request.GET.get('checkout_date')

            # Fixed extra closing parenthesis
            data = OthersServices.get_hold_bookings(
                property_id=listing_id,
                start_date=start_date,
                end_date=end_date
            )

            response_data = {
                'booking_eligible_status': data,
            }
            return Response(util.success(self, response_data))

        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)))


from phonenumbers import parse, NumberParseException
class UpdatePropertyBookingStatus(APIView):
    def get(self,request):
        response_payload = {'status_code': 400, 'data': None, 'error': None}
        # all_leads,msg = HostfullyUtils.get_all_booking_leads()
        try:
            prop_data = PropertyModel.objects.filter(is_active=True)
            for obj in prop_data:
                data = OthersServices.get_bookings(property_id=obj.property_uid)
                for lead_obj in data:
                    if not BookingMaster.objects.filter(pms_lead_uid=lead_obj['leadUid']).exists():
                        cell_number = lead_obj['lead_guestInformation'].get('cellPhoneNumber')

                        phone_code = None  # Default

                        if cell_number:
                            try:
                                # Attempt to parse the number
                                parsed_number = parse(str(cell_number), None)
                                phone_code = f"+{parsed_number.country_code}"
                            except NumberParseException:
                                phone_code = None  # or log/handle the error if needed
                        print(lead_obj['leadUid'])
                        guest_info = GuestInfo.objects.create(first_name=lead_obj['lead_guestInformation']['firstName'],last_name=lead_obj['lead_guestInformation']['lastName'],email=lead_obj['lead_guestInformation']['email'],phone_code=phone_code,phone_number=cell_number,country=lead_obj['lead_guestInformation']['countryCode'])
                        BookingMaster.objects.create(
                            booking_date=lead_obj['creationUtcDateTime'],
                            checkin_date=lead_obj['lead_checkInLocalDateTime'],
                            checkout_date=lead_obj['lead_checkOutLocalDateTime'],
                            length_of_stay=(lead_obj['lead_checkOutLocalDateTime'] - lead_obj['lead_checkInLocalDateTime']).days,
                            number_of_guests=lead_obj['lead_guestInformation']['adultCount'],
                            pms_source=lead_obj['lead_source'],
                            pms_lead_uid=lead_obj['leadUid'],
                            pms_property_uid=lead_obj['lead_propertyUid'],
                            pms_booking_status=lead_obj['lead_status'],
                            pms_booking_type=lead_obj['lead_type'],
                            guest_info=guest_info,
                            tax_fee=lead_obj['rent']['taxAmount'],
                            cleaning_fee=lead_obj['fees']['cleaningFee']['grossPrice'],
                            sub_total=lead_obj['rent']['netPrice'],
                            gross_total=lead_obj['totalAmount'],
                            currency=lead_obj['currency']
                        )
            response_payload['status_code'] = 200
        except Exception as e:
            response_payload['status_code'] = 400
            response_payload['error'] = str(e)
            
        # if msg == "success":
        #     for lead in all_leads:
        #         if BookingMaster.objects.filter(pms_lead_uid=lead['uid']).exists():
        #             booking_obj = BookingMaster.objects.get(pms_lead_uid=lead['uid'])
        #             booking_obj.pms_booking_status = lead['status']
        #             booking_obj.pms_booking_type = lead['type']
        #             booking_obj.save()
        #             lead_id.append(lead['uid'])
        #         else:
        #             print(lead)
        #     response_payload['data'] = lead_id
        #     response_payload['status_code'] = 200
        # else:
        #     response_payload['error'] = msg
        return Response(response_payload)