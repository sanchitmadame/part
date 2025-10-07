
from datetime import datetime

from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import HolidayPlan
from apps.booking.services import BookingEligibleService, BookingEditService
from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.swap_booking.models import SwapBooking
from apps.swap_booking.serializer import BookingEligibleSwapSerializer


# User A eligible for booking in swap
class BookingEligibleSwapView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data.copy()
            serializer = BookingEligibleSwapSerializer(data=data)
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
            swap_booking = SwapBooking.objects.select_related('booking').get(id=validated_data['swap_booking_id'])

            obj_booking_swap = swap_booking.booking
            is_short_booking = obj_booking_swap.is_short_booking
            star_nights = obj_booking_swap.star_nights
            user_auth_id = obj_booking_swap.user_auth_id.id
            property_id = obj_booking_swap.property_id.id
            booking_id = obj_booking_swap.id

            purchase_request = (PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id', 'user_auth_id')
                .get(property_id=swap_booking.booking.property_id,
                     user_auth_id=swap_booking.booking.user_auth_id,
                     purchase_status=2, is_booking_allow=True, is_active_co_owner=True))

            obj_property = purchase_request.property_id
            obj_user = purchase_request.user_auth_id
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

            context = {
                "start_date": validated_data['start_date'].date(),
                "end_date": validated_data['end_date'].date(),
                "booking_id": booking_id,
                "swap_booking_id": swap_booking.id
            }

            if data['is_same_year']:
                star_night_count = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, validated_data['start_date'], validated_data['end_date']
                )
                #  start date season and end date season
                start_season_id, start_season_position, end_season_id, end_season_position = BookingEligibleService.get_season_info(
                    overlapping_holiday_plans, validated_data['start_date'], validated_data['end_date']
                )

                if not start_season_id or not end_season_id:
                    raise Exception('Season not define for given dates.')

                # start season and end season day count
                start_season_days_count, end_season_days_count, total_day_count = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, start_season_id, end_season_id, validated_data['start_date'],
                    validated_data['end_date']
                )

                BookingEligibleService.pending_previous_booking_quota_deduction(user_auth_id, property_id)
                if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                    BookingEditService.previous_booking_quota_add(booking_id)

                # user quota of start season and end season
                user_quota_start_season, user_quota_end_season = BookingEligibleService.get_user_quota(
                    obj_user, obj_property, validated_data['start_date'].year, start_season_id, end_season_id
                )

                if not (user_quota_start_season or user_quota_end_season):
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)
                    raise Exception("User quota start season and user quota end season is not define.")

                if start_season_id != end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_same_year_condition_1(
                            start_season_days_count, end_season_days_count, start_season_position,
                            end_season_position, user_quota_start_season, user_quota_end_season)

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))

                else:
                    try:
                        if total_day_count <= user_quota_start_season.available_nights and user_quota_start_season.available_stays > 0:
                            pass
                        else:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking"))
                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))

                if booking_rule.is_short_booking_available:
                    difference_day, booking_star_night_count, booking_normal_night_count, number_of_star_night_booking, \
                    number_of_normal_booking = BookingEligibleService.check_booking_rules(
                        booking_rule, validated_data['start_date'], user_auth_id,
                        property_id,  purchase_request
                    )

                    if obj_booking_swap.booking_status in {1, 2, 3, 5} and is_short_booking is False:
                        booking_normal_night_count = booking_normal_night_count - 1

                    if obj_booking_swap.booking_status in {1, 2, 3, 5} and star_nights > 0:
                        booking_star_night_count = booking_star_night_count - 1

                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)

                    is_success, message = BookingEligibleService.check_normal_booking_rules(
                        booking_rule, difference_day, context, booking_star_night_count, number_of_star_night_booking,
                        star_night_count, booking_normal_night_count, number_of_normal_booking
                    )

                    if is_success:
                        return Response(util.success(self, context))
                    else:
                        return Response(util.error(self, message))

                else:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)
                    return Response(util.error(self, "Short booking is not allowed"))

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
                start_season_id, start_season_position, end_season_id, end_season_position = BookingEligibleService.get_season_info(
                    overlapping_holiday_plans, validated_data['start_date'], last_date_start_year
                )

                # season of end year
                end_year_start_season_id, end_year_start_season_position, end_year_end_season_id, \
                    end_year_end_season_position = BookingEligibleService.get_season_info(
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

                BookingEligibleService.pending_previous_booking_quota_deduction(user_auth_id, property_id)
                if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                    BookingEditService.previous_booking_quota_add(booking_id)

                # user quota start year
                user_quota_start_season_start_year, user_quota_end_season_start_year = BookingEligibleService.get_user_quota(
                    obj_user,obj_property, validated_data['start_date'].year, start_season_id, end_season_id
                )

                # user quota end year
                user_quota_start_season_end_year, user_quota_end_season_end_year = BookingEligibleService.get_user_quota(
                    obj_user, obj_property, validated_data['end_date'].year, end_year_start_season_id,
                    end_year_end_season_id
                )

                if user_quota_start_season_start_year is None or user_quota_end_season_start_year is None or user_quota_start_season_end_year is None or user_quota_end_season_end_year is None:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)
                    raise Exception("User quota start season and user quota end season is not define.")


                if start_season_id != end_season_id and end_year_start_season_id != end_year_end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_cross_year_condition_1(
                            start_season_days_count_start_year,
                            end_season_days_count_start_year, start_season_days_count_end_year,
                            end_season_days_count_end_year,
                            start_season_position, end_season_position, end_year_start_season_position,
                            end_year_end_season_position,
                            user_quota_start_season_start_year, user_quota_end_season_start_year,
                            user_quota_start_season_end_year,
                            user_quota_end_season_end_year)

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))

                elif start_season_id != end_season_id and end_year_start_season_id == end_year_end_season_id:
                    try:

                        is_success = BookingEligibleService.check_user_quota_deduction_cross_year_condition_2(
                            start_season_days_count_start_year, end_season_days_count_start_year,
                            total_day_count_end_year, start_season_position, end_season_position,
                            user_quota_start_season_start_year, user_quota_end_season_start_year,
                            user_quota_start_season_end_year
                        )

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))

                elif start_season_id == end_season_id and end_year_start_season_id == end_year_end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_cross_year_condition_3(
                            total_day_count_start_year, total_day_count_end_year, user_quota_start_season_start_year,
                            user_quota_start_season_end_year)

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))

                elif start_season_id == end_season_id and end_year_start_season_id != end_year_end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_cross_year_condition_4(
                            total_day_count_start_year, start_season_days_count_end_year,
                            end_season_days_count_end_year,
                            end_year_start_season_position, end_year_end_season_position,
                            user_quota_start_season_start_year,
                            user_quota_start_season_end_year, user_quota_end_season_end_year
                        )

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                                BookingEditService.previous_booking_quota_deduction(booking_id)
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                            BookingEditService.previous_booking_quota_deduction(booking_id)
                        return Response(util.error(self, "Something went wrong!", str(e)))


                if booking_rule.is_short_booking_available:
                    difference_day, booking_star_night_count, booking_normal_night_count, number_of_star_night_booking, \
                    number_of_normal_booking = BookingEligibleService.check_booking_rules(
                        booking_rule, validated_data['start_date'], user_auth_id,
                        property_id,  purchase_request
                    )

                    if obj_booking_swap.booking_status in {1, 2, 3, 5} and is_short_booking is False:
                        booking_normal_night_count = booking_normal_night_count - 1

                    if obj_booking_swap.booking_status in {1, 2, 3, 5} and star_nights > 0:
                        booking_star_night_count = booking_star_night_count - 1

                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)

                    is_success, message = BookingEligibleService.check_normal_booking_rules(
                        booking_rule, difference_day, context, booking_star_night_count, number_of_star_night_booking,
                        (star_night_count_start_year + star_night_count_end_year), booking_normal_night_count, number_of_normal_booking
                    )

                    if is_success:
                        return Response(util.success(self, context))
                    else:
                        return Response(util.error(self, message))

                else:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    if obj_booking_swap.booking_status in {1, 2, 3, 5}:
                        BookingEditService.previous_booking_quota_deduction(booking_id)
                    return Response(util.error(self, "Short booking is not allowed"))

