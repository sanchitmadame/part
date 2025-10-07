import json
from datetime import date

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.booking_model import Booking
from apps.common_api.serializers import PropertyPurchaseLeadApprovedSerializer, BookingGetSerializer
from apps.master import util
from apps.accounts.services.permission_service import PermissionService
from apps.properties.models import PropertyPurchaseLead
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.users.models import AccountType


class GetAllUserApprovedPropertyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_auth_id = request.data.get("user_id")
            user = User.objects.get(id=user_auth_id)
            account_type = AccountType.objects.get(user_type=3)

            # MIGRATED: Family member logic will be handled by relationships module
            # For now, only show user's own properties
            property_purchase_leads = PropertyPurchaseLead.objects.filter(user=user, purchase_status=2)

            property_purchase_leads_data = PropertyPurchaseLeadApprovedSerializer(property_purchase_leads, many=True, context={'user_id': user.id}).data
            return Response(util.success(self, property_purchase_leads_data))
        except User.DoesNotExist:
            return Response(util.error(self, "User does not exist"), status=404)
        except AccountType.DoesNotExist:
            return Response(util.error(self, "Account Type does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class UserBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            user = User.objects.get(id=user_id)
            account_type = AccountType.objects.get(user_type=3)

            obj_booking, obj_allbooking = [], []

            # MIGRATED: Family member logic will be handled by relationships module
            # For now, only show user's own bookings
            obj_booking = Booking.objects.filter(user=user).order_by("-start_date")

            serializers_booking = BookingGetSerializer(obj_booking, many=True).data
            return Response(util.success(self, serializers_booking))
        except User.DoesNotExist:
            return Response(util.error(self, 'User does not exits.'), status=404)
        except AccountType.DoesNotExist:
            return Response(util.error(self, "Account Type does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class UserBookingYearStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            year = request.query_params.get("year", None)
            booking_status = request.query_params.get("booking_status", None)

            user = User.objects.get(id=user_id)
            account_type = AccountType.objects.get(user_type=3)

            obj_booking, obj_bookingfilter = [], []

            # MIGRATED: Family member logic will be handled by relationships module
            # For now, only show user's own bookings
            if year is not None and booking_status is not None:
                if booking_status == 6:
                    obj_booking = Booking.objects.filter(user=user_id, start_date__year=year)
                else:
                    obj_booking = Booking.objects.filter(user=user_id, booking_status=booking_status, start_date__year=year)
            elif booking_status is not None:
                obj_booking = Booking.objects.filter(user=user_id, booking_status=booking_status)
            elif year is not None:
                obj_booking = Booking.objects.filter(user=user_id, start_date__year=year)
            else:
                obj_booking = Booking.objects.filter(user=user_id)

            bookings_data = BookingGetSerializer(obj_booking, many=True).data
            return Response(util.success(self, bookings_data))
        except User.DoesNotExist:
            return Response(util.error(self, 'User does not exits.'), status=404)
        except AccountType.DoesNotExist:
            return Response(util.error(self, "Account Type does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class UpcomingUserBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            today = date.today()
            user = User.objects.get(id=user_id)
            account_type = AccountType.objects.get(user_type=3)

            obj_booking, obj_allbooking = [], []

            # MIGRATED: Family member logic will be handled by relationships module
            # For now, only show user's own bookings
            obj_booking = Booking.objects.filter(user=user_id, start_date__gte=today).order_by("start_date")

            serializers_booking = BookingGetSerializer(obj_booking, many=True).data
            return Response(util.success(self, serializers_booking))
        except User.DoesNotExist:
            return Response(util.error(self, 'User does not exits.'), status=404)
        except AccountType.DoesNotExist:
            return Response(util.error(self, "Account Type does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
