# Standard library imports
import importlib
import importlib.util
import os
import random
from datetime import datetime

# Django imports
from django.conf import settings
from django.db.models import Q

# Django REST Framework imports
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# Local app imports
from apps.booking.models import Booking, HolidayPlan
from apps.booking.serializers import BookingSerializer, BookingCSVSerializer, BookingCreateSerializer
from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.notifications.compat import EmailNotificationCompat as EmailNotification
from apps.profiles.models import UserProfileDetail

# Import services directly from the services.py file (not the services directory)
services_module = importlib.import_module('apps.booking.services')
if hasattr(services_module, 'BookingEligibleService') and services_module.BookingEligibleService is not None:
    BookingEligibleService = services_module.BookingEligibleService
    BookingCreateService = services_module.BookingCreateService
else:
    # Fallback: load services.py file directly if directory import fails
    services_file_path = os.path.join(os.path.dirname(__file__), '..', 'services.py')
    spec = importlib.util.spec_from_file_location("booking_services_file", services_file_path)
    services_file_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(services_file_module)
    BookingEligibleService = services_file_module.BookingEligibleService
    BookingCreateService = services_file_module.BookingCreateService


# create a new booking and create edit bookings
class BookingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            booking_id = request.GET.get("booking_id", None)
            search = request.GET.get("search", None)
            if booking_id:
                obj_all_bookings = Booking.objects.get(id=booking_id)
                booking_serializer = BookingSerializer(obj_all_bookings).data
                return Response(util.success(self, booking_serializer))

            elif search:
                q_object = Q(user__primary_email__icontains=search)
                # obj_all_bookings = Booking.objects.filter(q_object).order_by('-id').exclude(booking_status = 3).exclude(booking_status = 4).exclude(booking_status = 5)
                obj_all_bookings = Booking.objects.filter(q_object).order_by('-id').exclude(
                    booking_status__in=[3, 4, 5]).exclude(familymemberbooking_status__in=[0, 1])

                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(obj_all_bookings, request)
                booking_serializer = BookingSerializer(paginated_queryset, many=True).data

                booking_count = obj_all_bookings.count()

                all_data = {
                    "booking_data": booking_serializer,
                    "booking_count": booking_count
                }

                return Response(util.success(self, all_data))
            else:

                obj_all_bookings = Booking.objects.all().order_by('-id').exclude(booking_status__in=[3, 4, 5]).exclude(
                    familymemberbooking_status__in=[0, 1])
                items_per_page = 10
                paginator = PageNumberPagination()
                paginator.page_size = items_per_page
                paginated_queryset = paginator.paginate_queryset(obj_all_bookings, request)
                booking_serializer = BookingSerializer(paginated_queryset, many=True).data

                booking_count = obj_all_bookings.count()

                all_data = {
                    "booking_data": booking_serializer,
                    "booking_count": booking_count
                }

                return Response(util.success(self, all_data))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def post(self, request):

        try:
            data = request.data.copy()
            data['property_id'] = request.query_params['property_id']
            data['user_id'] = request.query_params['user_id']
            serializer = BookingCreateSerializer(data=data)
            if serializer.is_valid():
                validated_data = serializer.validated_data
                data = serializer.data

            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

        # IF values in request-payload are valid then....
        if validated_data:

            purchase_request = PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id').filter(
                property_id=validated_data['property_id'], user_id=validated_data['user_id'],
                purchase_status=2,
                is_booking_allow=True
            ).first()

            if not purchase_request:
                return Response(util.error(self, 'No approved property purchase lead found for this user and property'), status=400)

            obj_property = purchase_request.property_id
            obj_user = purchase_request.user
            booking_rule = purchase_request.booking_rules
            property_holiday = purchase_request.property_id.propertyholidayrule

            # Find HolidayPlans for the given date range
            overlapping_holiday_plans = HolidayPlan.objects.filter(
                Q(city_id=property_holiday.city_id, holiday_start_date__lte=validated_data['end_date'],
                  holiday_end_date__gte=validated_data['start_date']) |
                Q(city_id=property_holiday.city_id, is_start_night=True,
                  holiday_start_date__lte=validated_data['end_date'],
                  holiday_end_date__gte=validated_data['start_date'])
            ).distinct()
            booking_details = None
            if data['is_same_year']:

                star_night_count = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, validated_data['start_date'], validated_data['end_date']
                )

                start_season_id, start_season_obj, serializers_start_season, end_season_id, end_season_obj, serializers_end_season = (
                    BookingCreateService.get_season_info(
                        overlapping_holiday_plans, validated_data['start_date'], validated_data['end_date']
                    ))

                if not start_season_id or not end_season_id:
                    raise Exception('Season not define for given dates.')

                # start season and end season day count
                start_season_days_count, end_season_days_count, total_day_count = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, start_season_id, end_season_id, validated_data['start_date'],
                    validated_data['end_date']
                )

                if start_season_id == end_season_id:
                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "total_day_count": total_day_count,
                        "star_night_count": star_night_count,
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']
                    }

                else:

                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "start_season_days_count": start_season_days_count,
                        "end_season_days_count": end_season_days_count,
                        "star_night_count": star_night_count,
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']
                    }

                lock_expires_at, is_short_booking = BookingCreateService.get_validate_data(validated_data.get('lock_code'),
                        validated_data['start_date'], validated_data['end_date'], booking_rule)

                if validated_data.get('booking_id'):

                    if data['booking_obj'].booking_status == 1:
                        booking = Booking.objects.get(id=validated_data.get('booking_id'))

                        booking.start_date = validated_data['start_date']
                        booking.end_date = validated_data['end_date']
                        if start_season_obj:
                            booking.start_season = start_season_obj
                        if end_season_obj:
                            booking.end_season = end_season_obj
                        booking.end_year_start_season = None
                        booking.end_year_end_season = None
                        booking.star_nights = star_night_count

                        if booking_details:
                            booking.booking_details = booking_details

                        if validated_data.get('lock_code'):
                            booking.lock_code = validated_data.get('lock_code')
                            booking.lock_expires_at = validated_data['end_date']

                        booking.save()

                    elif data['booking_obj'].booking_status == 2 or data['booking_obj'].booking_status == 5:

                        create_obj = Booking.objects.create(
                            booking_id=data['booking_obj'],
                            property_id=obj_property,
                            user=obj_user,
                            end_season=end_season_obj,
                            start_season=start_season_obj,
                            end_year_start_season=None,
                            end_year_end_season=None,
                            start_date=validated_data['start_date'],
                            end_date=validated_data['end_date'],
                            star_nights=star_night_count,
                            lock_code=validated_data.get('lock_code'),
                            lock_expires_at=lock_expires_at,
                            booking_details=booking_details,
                            booking_status=1,
                            is_short_booking=is_short_booking,
                        )
                        create_obj.booking_number = self.generate_booking_number()
                        create_obj.save()

                else:
                    create_obj = Booking.objects.create(

                        property_id=obj_property,
                        user=obj_user,
                        end_season=end_season_obj,
                        start_season=start_season_obj,
                        end_year_start_season=None,
                        end_year_end_season=None,
                        start_date=validated_data['start_date'],
                        end_date=validated_data['end_date'],
                        star_nights=star_night_count,
                        lock_code=validated_data.get('lock_code'),
                        lock_expires_at=lock_expires_at,
                        booking_details=booking_details,
                        booking_status=1,
                        is_short_booking=is_short_booking,
                        familymemberbooking_status=1 if data['with_admin_permission'] else None,
                        family_member=data['family_member_user'],
                    )

                    create_obj.booking_number = self.generate_booking_number()
                    create_obj.save()

            else:

                # Calculate the last date of the last month for start_date_year
                last_date_of_start_year = "31-12-" + str(validated_data['start_date'].year)
                last_date_start_year = datetime.strptime(last_date_of_start_year, '%d-%m-%Y').replace(hour=15, minute=0,
                                                                                                      second=0)

                # Calculate the first date of the first month for end_date_year
                first_date_of_end_year = "01-01-" + str(validated_data['end_date'].year)
                first_date_end_year = datetime.strptime(first_date_of_end_year, '%d-%m-%Y').replace(hour=11, minute=0,
                                                                                                    second=0)

                # star night of start year
                star_night_count_start_year = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, validated_data['start_date'], last_date_start_year
                )

                star_night_count_start_year = BookingEligibleService.calculate_star_night_count_cross_year(
                    overlapping_holiday_plans, validated_data['start_date'], last_date_start_year,
                    star_night_count_start_year)

                # star night of end year
                star_night_count_end_year = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, first_date_end_year, validated_data['end_date'])

                # season of start year
                start_season_id, start_season_obj, serializers_start_season, end_season_id, end_season_obj, serializers_end_season = BookingCreateService.get_season_info(
                    overlapping_holiday_plans, validated_data['start_date'], last_date_start_year
                )

                # season of end year
                end_year_start_season_id, end_year_start_season_obj, serializers_end_year_start_season, end_year_end_season_id, \
                    end_year_end_season_obj, serializers_end_year_end_season = BookingCreateService.get_season_info(
                    overlapping_holiday_plans, first_date_end_year, validated_data['end_date']
                )

                if not start_season_id or not end_season_id or not end_year_start_season_id or not end_year_end_season_id:
                    raise Exception('Season not define for given dates.')

                # season_days_count of start year
                start_season_days_count_start_year, end_season_days_count_start_year, \
                    total_day_count_start_year = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, start_season_id, end_season_id, validated_data['start_date'],
                    last_date_start_year
                )

                if start_season_id == end_season_id:
                    total_day_count_start_year = +1
                else:
                    end_season_days_count_start_year = +1

                # season_days_count of end year
                start_season_days_count_end_year, end_season_days_count_end_year, \
                    total_day_count_end_year = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, end_year_start_season_id, end_year_end_season_id, first_date_end_year,
                    validated_data['end_date']
                )

                if start_season_id != end_season_id and end_year_start_season_id != end_year_end_season_id:
                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "end_year_start_season": serializers_end_year_start_season,
                        "end_year_end_season": serializers_end_year_end_season,
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']

                    }

                elif start_season_id != end_season_id and end_year_start_season_id == end_year_end_season_id:
                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "end_year_start_season": serializers_end_year_start_season,
                        "end_year_end_season": serializers_end_year_end_season,
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']

                    }

                elif start_season_id == end_season_id and end_year_start_season_id == end_year_end_season_id:
                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "end_year_start_season": serializers_end_year_start_season,
                        "end_year_end_season": serializers_end_year_end_season,
                        "total_day_count_start_year": total_day_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']
                    }

                elif start_season_id == end_season_id and end_year_start_season_id != end_year_end_season_id:
                    booking_details = {
                        "start_season": serializers_start_season,
                        "end_season": serializers_end_season,
                        "end_year_start_season": serializers_end_year_start_season,
                        "end_year_end_season": serializers_end_year_end_season,
                        "total_day_count_start_year": total_day_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": data['serializers_booking'],
                        "family_member": data['family_member']
                    }

                lock_expires_at, is_short_booking = BookingCreateService.get_validate_data(validated_data.get('lock_code'),
                        validated_data['start_date'],validated_data['end_date'],booking_rule)

                if validated_data.get('booking_id'):

                    if data['booking_obj'].booking_status == 1:
                        booking = Booking.objects.get(id=validated_data.get('booking_id'))

                        booking.start_date = validated_data['start_date']
                        booking.end_date = validated_data['end_date']
                        if start_season_obj:
                            booking.start_season = start_season_obj
                        if end_season_obj:
                            booking.end_season = end_season_obj
                        booking.end_year_start_season = end_year_start_season_obj
                        booking.end_year_end_season = end_year_end_season_obj
                        booking.star_nights = (star_night_count_start_year + star_night_count_end_year)

                        if booking_details:
                            booking.booking_details = booking_details

                        if validated_data.get('lock_code'):
                            booking.lock_code = validated_data.get('lock_code')
                            booking.lock_expires_at = validated_data['end_date']

                        booking.save()

                    elif data['booking_obj'].booking_status == 2 or data['booking_obj'].booking_status == 5:

                        create_obj = Booking.objects.create(
                            booking_id=data['booking_obj'],
                            property_id=obj_property,
                            user=obj_user,
                            end_season=end_season_obj,
                            start_season=start_season_obj,
                            end_year_start_season=end_year_start_season_obj,
                            end_year_end_season=end_year_end_season_obj,
                            start_date=validated_data['start_date'],
                            end_date=validated_data['end_date'],
                            star_nights=(star_night_count_start_year + star_night_count_end_year),
                            lock_code=validated_data.get('lock_code'),
                            lock_expires_at=lock_expires_at,
                            booking_details=booking_details,
                            booking_status=1,
                            is_short_booking=is_short_booking,

                        )
                        create_obj.booking_number = self.generate_booking_number()
                        create_obj.save()

                else:
                    create_obj = Booking.objects.create(

                        property_id=obj_property,
                        user=obj_user,
                        start_season=start_season_obj,
                        end_season=end_season_obj,
                        end_year_start_season=end_year_start_season_obj,
                        end_year_end_season=end_year_end_season_obj,
                        start_date=validated_data['start_date'],
                        end_date=validated_data['end_date'],
                        star_nights=(star_night_count_start_year + star_night_count_end_year),
                        lock_code=validated_data.get('lock_code'),
                        lock_expires_at=lock_expires_at,
                        booking_details=booking_details,
                        booking_status=1,
                        is_short_booking=is_short_booking,
                        familymemberbooking_status=1 if data['with_admin_permission'] else None,
                        family_member=data['family_member_user'],
                    )
                    create_obj.booking_number = self.generate_booking_number()
                    create_obj.save()

            email_start_date = validated_data['start_date'].date()
            email_end_date = validated_data['end_date'].date()
            # Format the date as "Dec 24th, 2024"
            formatted_start_date = email_start_date.strftime("%b %d, %Y")
            formatted_end_date = email_end_date.strftime("%b %d, %Y")
            # Add "th", "st", "nd", "rd" suffix to the day
            formatted_start_date = formatted_start_date.replace(
                str(email_start_date.day),
                f"{email_start_date.day}{'th' if 11 <= email_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_start_date.day % 10, 'th')}"
            )
            formatted_end_date = formatted_end_date.replace(
                str(email_end_date.day),
                f"{email_end_date.day}{'th' if 11 <= email_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_end_date.day % 10, 'th')}"
            )

            en = EmailNotification()
            family_member_name = data['profile_obj'].first_name if data['with_admin_permission'] else None

            # Get user profile for first name
            try:
                user_profile = UserProfileDetail.objects.get(user=obj_user)
                username = user_profile.first_name or 'Unknown'
            except UserProfileDetail.DoesNotExist:
                username = 'Unknown'

            data1 = {
                'email': obj_user.primary_email,
                'property_address': obj_property.address_line_1,
                'dates': f"{formatted_start_date} to {formatted_end_date}",
                'username': username,
                'family_member_name': family_member_name,
                'property': obj_property.title,
                'admin_name': "Partment Admin",
            }

            if data['with_admin_permission']:
                en.send_templated_email(obj_user.primary_email, 'family member booking request', context=data1)
            else:
                en.send_templated_email(obj_user.primary_email, 'Holiday Booking request', context=data)
                en.send_templated_email(settings.ADMIN_EMAIL, 'Holiday Booking request admin', context=data)
            return Response(util.success(self, booking_details))

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"

    def put(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                obj_booking.start_date = request.POST.get('start_date', obj_booking.start_date)
                obj_booking.end_date = request.POST.get('end_date', obj_booking.start_date)
                obj_booking.code = request.POST.get('code', obj_booking.start_date)
                obj_booking.booking_status = request.POST.get('booking_status', obj_booking.booking_status)
                obj_booking.save()
                return Response(util.success(self, 'Booking updated.'))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def delete(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                obj_booking.delete()
                return Response(util.success(self, 'Booking deleted.'))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


class BookingViewCSV(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            obj_booking = Booking.objects.all().exclude(booking_status__in=[3, 4, 5]).exclude(
                    familymemberbooking_status__in=[0, 1])
            serializers_booking = BookingCSVSerializer(obj_booking, many=True).data
            return Response(util.success(self, serializers_booking))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class BookingNumberUpdateView(APIView):
    def get(self, request, format=None):
        try:
            # obj_booking = Booking.objects.all()
            bookings = Booking.objects.all()
            for booking in bookings:
                booking.booking_number = self.generate_booking_number()
                booking.save()
            return Response(util.success(self, "All bookings updated successfully"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"
