import random

from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_api.serializers import PropertyPurchaseLeadApprovedSerializer
from apps.master import util
from apps.properties.models import PropertyPurchaseLead, Property
from apps.properties.serializers import PropertyPurchaseLeadSerializer
from apps.swap_booking.models import SwapBooking
from apps.swap_booking.serializer import SwapBookingSerializers, SwapBookingWriteSerializer


# Swap booking request
class SwapBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"

    def get(self, request):
        try:
            page = request.query_params.get('page', None)
            search = request.query_params.get('search', None)
            swapbooking_id = request.query_params.get('swappingbooking_id', None)

            if swapbooking_id is not None:
                swapbookingobj = SwapBooking.objects.get(id=swapbooking_id)
                serializer = SwapBookingSerializers(swapbookingobj).data
                return Response(util.success(self, serializer))

            elif page is not None and search is not None:
                q_object = Q(old_user__email__icontains=search) | Q(new_user__email__icontains=search)
                swapbookingobj = SwapBooking.objects.filter(q_object).order_by('-id')
                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(swapbookingobj, request)
                swapbooking_serializer = SwapBookingSerializers(paginated_queryset, many=True).data
                swapbooking_count = swapbookingobj.count()

                all_data = {
                    "swapbooking_data": swapbooking_serializer,
                    "swapbooking_count": swapbooking_count
                }
                return Response(util.success(self, all_data))

            elif page is not None:
                swapbookingobj = SwapBooking.objects.all().order_by('-id')
                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(swapbookingobj, request)
                swapbooking_serializer = SwapBookingSerializers(paginated_queryset, many=True).data

                swapbooking_count = swapbookingobj.count()

                all_data = {
                    "swapbooking_data": swapbooking_serializer,
                    "swapbooking_count": swapbooking_count
                }
                return Response(util.success(self, all_data))
            else:
                return Response(util.success(self, []))
        except Exception as e:
            return Response(util.error(self, "Something went wrong", str(e)))

    def post(self, request):
        try:
            serializer = SwapBookingWriteSerializer(data=request.data)
            if serializer.is_valid():
                swap_booking = serializer.save()
                swap_booking.booking_number = self.generate_booking_number()
                swap_booking.save()
                return Response(util.success(self, "Swap booking Request successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

class SwapBookingViewCSV(APIView):
    # permission_classes = [IsAuthenticated]

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"

    def get(self, request):
        try:
            swapbookingobj = SwapBooking.objects.all().order_by('-id')
            swapbooking_serializer = SwapBookingSerializers(swapbookingobj, many=True).data
            all_data = {
                "swapbooking_data": swapbooking_serializer,
            }
            return Response(util.success(self, all_data))
            
        except Exception as e:
            return Response(util.error(self, "Something went wrong", str(e)))
class GetSwapCoowner(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            i_property_id = request.query_params.get('property_id')
            i_swapbooking_id = request.query_params.get('swappingbooking_id', None)

            if i_swapbooking_id:
                swapbookingobj = SwapBooking.objects.get(id=i_swapbooking_id)
                propertyobj = Property.objects.get(id=i_property_id)
                propertypurchaselead = PropertyPurchaseLead.objects.filter(
                    property_id=propertyobj, purchase_status=2, is_active_co_owner=True
                ).exclude(user_auth_id=swapbookingobj.old_user)
                serializer = PropertyPurchaseLeadSerializer(propertypurchaselead, many=True).data
                return Response(util.success(self, serializer))
            else:
                return Response(util.error(self, "swapping booking id is Required"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong", str(e)))


class GetUserApprovedPropertyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_id = request.query_params.get("user_id")
            property_id = request.query_params.get("property_id")
            swapbooking_id = request.query_params.get("swapbooking_id")
            if not(user_id and property_id and swapbooking_id):
                raise Exception('Required query-params: user_id, property_id, swapbooking_id')

            swap_booking = SwapBooking.objects.get(id=swapbooking_id)

            property_purchase_leads = PropertyPurchaseLead.objects.filter(
                user_auth_id=user_id, property_id=property_id, purchase_status=2
            )
            purchase_lead_serializer = PropertyPurchaseLeadApprovedSerializer(
                property_purchase_leads, many=True, context={'swapbooking_id': swap_booking.id}
            ).data
            return Response(util.success(self, purchase_lead_serializer))

        except SwapBooking.DoesNotExist as e:
            return Response(util.error(self, "Swapping does not exits.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class SwapBookingNumberUpdateView(APIView):
    def get(self, request):
        try:
            swap_bookings = SwapBooking.objects.all()
            for booking in swap_bookings:
                booking.booking_number = self.generate_booking_number()
                booking.save()
            return Response(util.success(self, "All swap bookings updated successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"
