import random
from datetime import datetime, time

from django.db.models import Q
from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.booking_model import Booking
from apps.booking.models import BookingRule, HolidayPlan, Season
from apps.booking.serializers import BookingGetSerializer, SeasonSerializers
from apps.master import util
from apps.properties.models import Property, PropertyPurchaseLead, PropertyHolidayRule
from apps.swap_booking.models import SwapBooking
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.notification import EmailNotification


class CreateSwapBookingView(APIView):
    def post(self, request):
        try:
            user_id = request.GET.get('user_id')  # user id A
            property_id = request.GET.get('property_id')
            start_date = request.data.get('start_date')  # user A
            end_date = request.data.get('end_date')  # user A
            swapbooking_id = request.data.get('swapbooking_id')

            start_date_obj = datetime.strptime(start_date, '%d-%m-%Y')
            end_date_obj = datetime.strptime(end_date, '%d-%m-%Y')

            start_date_obj = datetime.combine(start_date_obj, time(15, 0, 0))
            end_date_obj = datetime.combine(end_date_obj, time(11, 0, 0))

            if start_date_obj is None or end_date_obj is None:
                return Response(util.error(self, "start_date and end_date are required"))

            if start_date_obj.date() != end_date_obj.date():
                pass
            else:
                return Response(util.error(self, "Not accepted same start date and end date"))

            try:
                obj_user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User not found."))

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found."))

            try:
                obj_swapbooking = SwapBooking.objects.get(id=swapbooking_id)
            except SwapBooking.DoesNotExist:
                return Response(util.error(self, "Swap booking not found."))

            try:
                profileobj = UserProfileDetail.objects.get(user=obj_user)
            except UserProfileDetail.DoesNotExist:
                return Response(util.error(self, "Profile not found."))

            swap_booking_obj = obj_swapbooking.booking
            swap_new_user_obj = obj_swapbooking.new_user
            swap_start_date = obj_swapbooking.start_date
            swap_end_date = obj_swapbooking.end_date
            swap_old_user_obj = obj_swapbooking.old_user

            try:
                obj_user_swap = User.objects.get(user_id=swap_new_user_obj.user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User not found."))

            try:
                obj_profile_swap_user = UserProfileDetail.objects.get(user=obj_user_swap)
            except UserProfileDetail.DoesNotExist:
                return Response(util.error(self, "Profile not found."))

            swap_start_date_obj = datetime.combine(swap_start_date, time(15, 0, 0))
            swap_end_date_obj = datetime.combine(swap_end_date, time(11, 0, 0))

            try:
                booking_obj = Booking.objects.get(id=swap_booking_obj.id)
                serializers_booking = BookingGetSerializer(booking_obj).data
            except Booking.DoesNotExist:
                return Response(util.error(self, "Booking not found."))

            try:
                obj_purchase_request_user_A = PropertyPurchaseLead.objects.get(
                    property_id=obj_property, user=obj_user, purchase_status=2, is_active_co_owner=True
                )
            except PropertyPurchaseLead.DoesNotExist:
                return Response(util.error(self, "Purchaselead not found."))

            try:
                obj_purchase_request_user_B = PropertyPurchaseLead.objects.get(
                    property_id=obj_property, user=obj_user_swap, purchase_status=2, is_active_co_owner=True
                )
            except PropertyPurchaseLead.DoesNotExist:
                return Response(util.error(self, "Purchaselead not found."))

            try:
                bookingrule_id_user_A = obj_purchase_request_user_A.booking_rules.id
                obj_bookingrule_user_A = BookingRule.objects.get(id=bookingrule_id_user_A)
            except BookingRule.DoesNotExist:
                return Response(util.error(self, "BookingRule not found."))

            try:
                bookingrule_id_user_B = obj_purchase_request_user_B.booking_rules.id
                obj_bookingrule_user_B = BookingRule.objects.get(id=bookingrule_id_user_B)
            except BookingRule.DoesNotExist:
                return Response(util.error(self, "BookingRule not found."))

            try:
                obj_propertyholiday = PropertyHolidayRule.objects.get(property_id=obj_property)
            except PropertyHolidayRule.DoesNotExist:
                return Response(util.error(self, "Property Holiday Rule Not found"))

            # Booking already exists or not for given date - pending , approved, cancel request reject , cancel request
            overlapping_bookings = Booking.objects.filter(
                Q(property_id=obj_property, start_date__lte=end_date_obj, end_date__gte=start_date_obj) |
                Q(property_id=obj_property, start_date__gte=start_date_obj, end_date__lte=end_date_obj) |
                Q(property_id=obj_property, start_date__lte=start_date_obj, end_date__gte=end_date_obj)
            ).exclude(
                booking_status__in=[0, 4]
            )

            # Booking already exists or not for given date - pending , approved, cancel request reject, Cancel Request
            # exclude bookings status - Rejected, Approved Cancel Request
            overlapping_bookings_other_user = Booking.objects.filter(
                Q(property_id=obj_property) & (
                        Q(start_date__lte=swap_end_date_obj, end_date__gte=swap_start_date_obj) |
                        Q(start_date__gte=swap_start_date_obj, end_date__lte=swap_end_date_obj) |
                        Q(start_date__lte=swap_start_date_obj, end_date__gte=swap_end_date_obj)
                )
            ).exclude(user=obj_user_swap).exclude(booking_status__in=[0, 4])

            is_swap_booking = False
            if not overlapping_bookings.exists() and swap_booking_obj.user == obj_user and swap_booking_obj.user != obj_user_swap:
                pass  # normal booking
            elif overlapping_bookings.exists():
                return Response(util.error(self, "Overlapping booking"))

            if overlapping_bookings_other_user.exists() and swap_booking_obj.user == obj_user and swap_booking_obj.user != obj_user_swap:
                is_swap_booking = True  # swap booking
            elif not overlapping_bookings_other_user.exists():
                return Response(util.error(self, "Not Overlapping booking for swap booking"))

            # Find HolidayPlans for the given date range
            overlapping_holiday_plans = HolidayPlan.objects.filter(
                Q(city_id=obj_propertyholiday.city_id, holiday_start_date__lte=end_date_obj,
                  holiday_end_date__gte=start_date_obj) |
                Q(city_id=obj_propertyholiday.city_id, is_start_night=True,
                  holiday_start_date__lte=end_date_obj, holiday_end_date__gte=start_date_obj)
            ).distinct()

            overlapping_holiday_plans_swap = HolidayPlan.objects.filter(
                Q(city_id=obj_propertyholiday.city_id, holiday_start_date__lte=swap_end_date_obj,
                  holiday_end_date__gte=swap_start_date_obj) |
                Q(city_id=obj_propertyholiday.city_id, is_start_night=True,
                  holiday_start_date__lte=swap_end_date_obj, holiday_end_date__gte=swap_start_date_obj)
            ).distinct()

            start_date_year = start_date_obj.year
            end_date_year = end_date_obj.year
            start_date_year_swap = swap_start_date_obj.year
            end_date_year_swap = swap_end_date_obj.year

            if start_date_year == end_date_year:

                # Count of star night beetween start and end dates 
                star_night_count = self.calculate_star_night_count(
                    overlapping_holiday_plans, start_date_obj, end_date_obj
                )
                #  start date season and end date season 
                start_season_info = self.get_season_info(start_date_obj, overlapping_holiday_plans)
                end_season_info = self.get_season_info(end_date_obj, overlapping_holiday_plans)

                if start_season_info['season_id'] != end_season_info['season_id']:
                    start_season_days_count, end_season_days_count = self.calculate_season_days_count(
                        start_date_obj, end_date_obj, overlapping_holiday_plans
                    )
                    booking_details = {
                        "start_season": start_season_info['serializers_season'],
                        "end_season": end_season_info['serializers_season'],
                        "start_season_days_count": start_season_days_count,
                        "end_season_days_count": end_season_days_count,
                        "star_night_count": star_night_count,
                        "booking_id": serializers_booking,
                    }
                else:
                    total_day_count = (end_date_obj.date() - start_date_obj.date()).days
                    booking_details = {
                        "start_season": start_season_info['serializers_season'],
                        "end_season": end_season_info['serializers_season'],
                        "total_day_count": total_day_count,
                        "star_night_count": star_night_count,
                        "booking_id": serializers_booking,
                    }

                today = datetime.now().date()
                today.strftime("%d-%m-%Y")
                differnce_day = (start_date_obj.date() - today).days

                if obj_bookingrule_user_A.till_days < differnce_day:
                    is_short_booking = False
                else:
                    is_short_booking = True

                # Normal Booking 
                create_obj = Booking.objects.create(
                    booking_id=booking_obj,
                    property_id=obj_property,
                    user=obj_user,
                    start_season=start_season_info['season_obj'],
                    end_season=end_season_info['season_obj'],
                    end_year_start_season=None,
                    end_year_end_season=None,
                    start_date=start_date_obj,
                    end_date=end_date_obj,
                    star_nights=star_night_count,
                    lock_code=None,
                    lock_expires_at=None,
                    booking_details=booking_details,
                    booking_status=1,
                    is_short_booking=is_short_booking,
                    is_swap_booking=is_swap_booking

                )
            else:

                # Calculate the last date of the last month for start_date_year
                last_date_of_start_year = "31-12-" + str(start_date_year)
                last_date_of_last_month_start_date_year = datetime.strptime(last_date_of_start_year, '%d-%m-%Y').replace(hour=15, minute=0, second=0)
                # Calculate the first date of the first month for end_date_year
                first_date_of_end_year = "01-01-" + str(end_date_year)
                first_date_of_first_month_end_date_year = datetime.strptime(first_date_of_end_year, '%d-%m-%Y').replace(hour=11, minute=0, second=0)

                # star night of start year
                star_night_count_start_year = self.calculate_star_night_count(
                    overlapping_holiday_plans, start_date_obj, last_date_of_last_month_start_date_year
                )
                # star night of end year
                star_night_count_end_year = self.calculate_star_night_count(
                    overlapping_holiday_plans, first_date_of_first_month_end_date_year, end_date_obj
                )

                # season of start year and end year 
                start_season_start_year_info = self.get_season_info(start_date_obj, overlapping_holiday_plans)
                end_season_start_year_info = self.get_season_info(
                    last_date_of_last_month_start_date_year, overlapping_holiday_plans
                )
                start_season_end_year_info = self.get_season_info(
                    first_date_of_first_month_end_date_year, overlapping_holiday_plans
                )
                end_season_end_year_info = self.get_season_info(end_date_obj, overlapping_holiday_plans)

                # season_days_count of start year
                if start_season_start_year_info['season_id'] != end_season_start_year_info['season_id']:
                    start_season_days_count_start_year, end_season_days_count_start_year = self.calculate_season_days_count(
                        start_date_obj, last_date_of_last_month_start_date_year, overlapping_holiday_plans
                    )
                    end_season_days_count_start_year += 1
                else:
                    total_day_count_start_year = ((last_date_of_last_month_start_date_year.date() - start_date_obj.date()).days) + 1

                    # season_days_count of end year
                if start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    start_season_days_count_end_year, end_season_days_count_end_year = self.calculate_season_days_count(
                        first_date_of_first_month_end_date_year, end_date_obj, overlapping_holiday_plans)
                else:
                    total_day_count_end_year = ((end_date_obj.date() - first_date_of_first_month_end_date_year.date()).days)

                if start_season_start_year_info['season_id'] != end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] != end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] == end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] == end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] == end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "total_day_count_start_year": total_day_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] == end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "total_day_count_start_year": total_day_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }

                today = datetime.now().date()
                today.strftime("%d-%m-%Y")
                differnce_day = (start_date_obj.date() - today).days

                if obj_bookingrule_user_A.till_days < differnce_day:
                    is_short_booking = False
                else:
                    is_short_booking = True

                # Normal Booking 
                create_obj = Booking.objects.create(
                    booking_id=booking_obj,
                    property_id=obj_property,
                    user=obj_user,
                    start_season=start_season_start_year_info['season_obj'],
                    end_season=end_season_start_year_info['season_obj'],
                    end_year_start_season=start_season_end_year_info['season_obj'],
                    end_year_end_season=end_season_end_year_info['season_obj'],
                    start_date=start_date_obj,
                    end_date=end_date_obj,
                    star_nights=(star_night_count_start_year + star_night_count_end_year),
                    lock_code=None,
                    lock_expires_at=None,
                    booking_details=booking_details,
                    booking_status=1,
                    is_short_booking=is_short_booking,
                    is_swap_booking=is_swap_booking
                )

            create_obj.booking_number = self.generate_booking_number()
            create_obj.save()

            if start_date_year_swap == end_date_year_swap:

                # Count of star night beetween start and end dates 
                star_night_count = self.calculate_star_night_count(
                    overlapping_holiday_plans_swap, swap_start_date_obj, swap_end_date_obj
                )
                #  start date season and end date season 
                start_season_info = self.get_season_info(swap_start_date_obj, overlapping_holiday_plans_swap)
                end_season_info = self.get_season_info(swap_end_date_obj, overlapping_holiday_plans_swap)

                if start_season_info['season_id'] != end_season_info['season_id']:
                    start_season_days_count, end_season_days_count = self.calculate_season_days_count(
                        swap_start_date_obj, swap_end_date_obj, overlapping_holiday_plans_swap
                    )
                    booking_details = {
                        "start_season": start_season_info['serializers_season'],
                        "end_season": end_season_info['serializers_season'],
                        "start_season_days_count": start_season_days_count,
                        "end_season_days_count": end_season_days_count,
                        "star_night_count": star_night_count,
                        "booking_id": serializers_booking,
                    }
                else:
                    total_day_count = (swap_end_date_obj.date() - swap_start_date_obj.date()).days
                    booking_details = {
                        "start_season": start_season_info['serializers_season'],
                        "end_season": end_season_info['serializers_season'],
                        "total_day_count": total_day_count,
                        "star_night_count": star_night_count,
                        "booking_id": serializers_booking,
                    }

                today = datetime.now().date()
                today.strftime("%d-%m-%Y")
                differnce_day = (swap_start_date_obj.date() - today).days

                if obj_bookingrule_user_B.till_days < differnce_day:
                    is_short_booking = False
                else:
                    is_short_booking = True

                # swap Booking
                swap_booking_create_obj = Booking.objects.create(
                    booking_id=booking_obj,
                    property_id=obj_property,
                    user=obj_user_swap,
                    start_season=start_season_info['season_obj'],
                    end_season=end_season_info['season_obj'],
                    end_year_start_season=None,
                    end_year_end_season=None,
                    start_date=swap_start_date_obj,
                    end_date=swap_end_date_obj,
                    star_nights=star_night_count,
                    lock_code=None,
                    lock_expires_at=None,
                    booking_details=booking_details,
                    booking_status=1,
                    is_short_booking=is_short_booking,
                    is_swap_booking=is_swap_booking
                )

            else:

                # Calculate the last date of the last month for start_date_year
                last_date_of_start_year = "31-12-" + str(start_date_year_swap)
                last_date_of_last_month_start_date_year = datetime.strptime(last_date_of_start_year, '%d-%m-%Y').replace(hour=15, minute=0, second=0)
                # Calculate the first date of the first month for end_date_year
                first_date_of_end_year = "01-01-" + str(end_date_year_swap)
                first_date_of_first_month_end_date_year = datetime.strptime(first_date_of_end_year, '%d-%m-%Y').replace(hour=11, minute=0, second=0)

                # star night of start year
                star_night_count_start_year = self.calculate_star_night_count(
                    overlapping_holiday_plans_swap, swap_start_date_obj, last_date_of_last_month_start_date_year
                )
                # star night of end year
                star_night_count_end_year = self.calculate_star_night_count(
                    overlapping_holiday_plans_swap, first_date_of_first_month_end_date_year, swap_end_date_obj
                )

                # season of start year and end year 
                start_season_start_year_info = self.get_season_info(swap_start_date_obj, overlapping_holiday_plans_swap)
                end_season_start_year_info = self.get_season_info(
                    last_date_of_last_month_start_date_year, overlapping_holiday_plans_swap
                )
                start_season_end_year_info = self.get_season_info(
                    first_date_of_first_month_end_date_year, overlapping_holiday_plans_swap
                )
                end_season_end_year_info = self.get_season_info(swap_end_date_obj, overlapping_holiday_plans_swap)

                # season_days_count of start year
                if start_season_start_year_info['season_id'] != end_season_start_year_info['season_id']:
                    start_season_days_count_start_year, end_season_days_count_start_year = self.calculate_season_days_count(
                        swap_start_date_obj, last_date_of_last_month_start_date_year, overlapping_holiday_plans_swap
                    )
                    end_season_days_count_start_year += 1
                else:
                    total_day_count_start_year = ((last_date_of_last_month_start_date_year.date() - swap_start_date_obj.date()).days) + 1

                    # season_days_count of end year
                if start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    start_season_days_count_end_year, end_season_days_count_end_year = self.calculate_season_days_count(
                        first_date_of_first_month_end_date_year, end_date_obj, overlapping_holiday_plans_swap)
                else:
                    total_day_count_end_year = (
                        (swap_end_date_obj.date() - first_date_of_first_month_end_date_year.date()).days)

                if start_season_start_year_info['season_id'] != end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] != end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] == end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "start_season_days_count_start_year": start_season_days_count_start_year,
                        "end_season_days_count_start_year": end_season_days_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] == end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] == end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "total_day_count_start_year": total_day_count_start_year,
                        "total_day_count_end_year": total_day_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }
                elif start_season_start_year_info['season_id'] == end_season_start_year_info['season_id'] and start_season_end_year_info['season_id'] != end_season_end_year_info['season_id']:
                    booking_details = {
                        "start_season": start_season_start_year_info['serializers_season'],
                        "end_season": end_season_start_year_info['serializers_season'],
                        "end_year_start_season": start_season_end_year_info['serializers_season'],
                        "end_year_end_season": end_season_end_year_info['serializers_season'],
                        "total_day_count_start_year": total_day_count_start_year,
                        "start_season_days_count_end_year": start_season_days_count_end_year,
                        "end_season_days_count_end_year": end_season_days_count_end_year,
                        "star_night_count": (star_night_count_start_year + star_night_count_end_year),
                        "booking_id": serializers_booking

                    }

                today = datetime.now().date()
                today.strftime("%d-%m-%Y")
                differnce_day = (swap_start_date_obj.date() - today).days

                if obj_bookingrule_user_B.till_days < differnce_day:
                    is_short_booking = False
                else:
                    is_short_booking = True

                # swap Booking
                swap_booking_create_obj = Booking.objects.create(
                    booking_id=booking_obj,
                    property_id=obj_property,
                    user=obj_user_swap,
                    start_season=start_season_start_year_info['season_obj'],
                    end_season=end_season_start_year_info['season_obj'],
                    end_year_start_season=start_season_end_year_info['season_obj'],
                    end_year_end_season=end_season_end_year_info['season_obj'],
                    start_date=swap_start_date_obj,
                    end_date=swap_end_date_obj,
                    star_nights=(star_night_count_start_year + star_night_count_end_year),
                    lock_code=None,
                    lock_expires_at=None,
                    booking_details=booking_details,
                    booking_status=1,
                    is_short_booking=is_short_booking,
                    is_swap_booking=is_swap_booking
                )

            swap_booking_create_obj.booking_number = self.generate_booking_number()
            swap_booking_create_obj.save()

            obj_swapbooking.is_swap_request_approved = 2
            obj_swapbooking.save()

            email_start_date = start_date_obj.date()
            email_end_date = end_date_obj.date()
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
            data = {
                'email': obj_user.primary_email,
                'property_address': obj_property.address_line_1,
                'dates': f"{formatted_start_date} to {formatted_end_date}",
                'username': profileobj.first_name,
                'property': obj_property.title,
                'admin_name': "Partment Admin",
            }

            en.send_email(obj_user.primary_email, 'Holiday Booking Request', '', 'Holiday Booking request', data)
            en.send_email(settings.ADMIN_EMAIL, 'Holiday Booking Request', '', 'Holiday Booking request admin', data)

            email_start_date = swap_start_date_obj.date()
            email_end_date = swap_end_date_obj.date()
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
            data = {
                'email': obj_user_swap.primary_email,
                'property_address': obj_property.address_line_1,
                'dates': f"{formatted_start_date} to {formatted_end_date}",
                'username': obj_profile_swap_user.first_name,
                'property': obj_property.title,
                'admin_name': "Partment Admin",
            }

            en.send_email(obj_user_swap.primary_email, 'Holiday Booking Request', '', 'Swap request', data)
            en.send_email(settings.ADMIN_EMAIL, 'Holiday Booking Request', '', 'Swap request admin', data)
            return Response(util.success(self, booking_details))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def calculate_star_night_count(self, overlapping_holiday_plans, start_date_obj, end_date_obj):

        for holiday_plan in overlapping_holiday_plans:
            star_night_count = 0
            # Count of star night beetween start and end dates  
            if holiday_plan.is_start_night == True:
                # star night between start_date and end_date
                if start_date_obj.date() >= holiday_plan.holiday_start_date and end_date_obj.date() <= holiday_plan.holiday_end_date:
                    star_night_count += (end_date_obj.date() - start_date_obj.date()).days

                    # star night between start_date only
                elif start_date_obj.date() < holiday_plan.holiday_start_date <= end_date_obj.date() and end_date_obj.date() <= holiday_plan.holiday_end_date:
                    star_night_count += (end_date_obj.date() - holiday_plan.holiday_start_date).days

                    # star night between end_date only
                elif holiday_plan.holiday_start_date <= start_date_obj.date() and start_date_obj.date() <= holiday_plan.holiday_end_date < end_date_obj.date():
                    star_night_count += (holiday_plan.holiday_end_date - start_date_obj.date()).days + 1

                elif holiday_plan.holiday_start_date > start_date_obj.date() and end_date_obj.date() > holiday_plan.holiday_end_date:
                    star_night_count += (holiday_plan.holiday_end_date - holiday_plan.holiday_start_date).days + 1

            return star_night_count

    def get_season_info(self, date_obj, holiday_plans):
        for holiday_plan in holiday_plans:
            if not holiday_plan.is_start_night and not holiday_plan.is_holiday:
                if holiday_plan.holiday_start_date <= date_obj.date() <= holiday_plan.holiday_end_date:
                    season_obj = Season.objects.get(id=holiday_plan.property_season_id.id)
                    serializers_season = SeasonSerializers(season_obj).data
                    return {
                        'season': holiday_plan.property_season_id.season_name,
                        'season_id': holiday_plan.property_season_id.id,
                        'season_obj': season_obj,
                        'serializers_season': serializers_season
                    }
        return None

    def calculate_season_days_count(self, start_date_obj, end_date_obj, holiday_plans):
        start_season_days_count = 0
        end_season_days_count = 0
        for holiday_plan in holiday_plans:
            if holiday_plan.is_start_night is False and holiday_plan.is_holiday is False:
                if start_date_obj.date() >= holiday_plan.holiday_start_date and start_date_obj.date() <= holiday_plan.holiday_end_date:
                    start_season_days_count += ((holiday_plan.holiday_end_date - start_date_obj.date()).days) + 1
                if end_date_obj.date() >= holiday_plan.holiday_start_date and end_date_obj.date() <= holiday_plan.holiday_end_date:
                    end_season_days_count += (end_date_obj.date() - holiday_plan.holiday_start_date).days

        return start_season_days_count, end_season_days_count

    def get(self, request):
        try:
            swapbooking_id = request.query_params.get('swapbooking_id')
            try:
                obj_swapbooking = SwapBooking.objects.get(id=swapbooking_id)
            except SwapBooking.DoesNotExist:
                return Response(util.error(self, "Swap booking not found."))
            obj_swapbooking.is_swap_request_approved = 0
            obj_swapbooking.save()
            return Response(util.success(self, "Swap Request Reject Succcessfully."))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"
