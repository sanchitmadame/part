import json

from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.booking_model import Booking
from apps.marketplace.serializers import BookingHistorySerializer
from apps.master import util
from apps.properties.models import Property
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.users.models import AccountType


class BookingHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            user_id = data.get("user_id")
            property_id = data.get("property_id")
            family_member_id = data.get("family_member_id", None)

            try:
                obj_user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            try:
                obj_property = Property.objects.get(id=property_id)
            except User.DoesNotExist:
                return Response(util.error(self, "Property does not exist"))

            try:
                obj_accounttype = AccountType.objects.get(user_type=3)
            except AccountType.DoesNotExist:
                return Response(util.error(self, "Account Type does not exist"))

            items_per_page = 4
            mypagination = PageNumberPagination()
            mypagination.page_size = items_per_page

            obj_booking = []
            if family_member_id != None:
                try:
                    obj_userauth = User.objects.get(id=family_member_id)
                except User.DoesNotExist:
                    return Response(util.error(self, "User does not exist"))

                # MIGRATED: Family member logic simplified - will be handled by relationships module
                # TODO for now, just show all bookings for the user
                obj_allbooking = Booking.objects.filter(user_auth_id=obj_user, property_id=obj_property)
                for item in obj_allbooking:
                    obj_booking.append(item)
            else:

                obj_booking = Booking.objects.filter(user_auth_id=obj_user, property_id=obj_property)

            booking_count = len(obj_booking)
            paginated_queryset = mypagination.paginate_queryset(obj_booking, request)
            booking_serializer = BookingHistorySerializer(paginated_queryset, many=True).data
            all_data = {
                "booking": booking_serializer,
                "booking_count": booking_count,
            }
            return Response(util.success(self, all_data))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
