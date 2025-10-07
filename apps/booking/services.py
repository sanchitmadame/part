from datetime import datetime

from apps.booking.serializers import SeasonSerializers
from apps.accounts.models import User
from apps.properties.models import Property, UserQuota
from apps.booking.models import Booking


class BookingEligibleService:

    @staticmethod
    def pending_previous_booking_quota_deduction(user_id, property_id):
        obj_user = User.objects.get(user_id=user_id)
        obj_property = Property.objects.get(id=property_id)

        today = datetime.now().date()

        today.strftime("%d-%m-%Y")

        obj_booking = Booking.objects.filter(
            user=obj_user, property_id=obj_property, start_date__date__gte=today, booking_status=1
        )

        for item in obj_booking:

            start_season = item.start_season
            end_season = item.end_season
            end_year_start_season = item.end_year_start_season
            end_year_end_season = item.end_year_end_season
            booking_details = item.booking_details
            start_date_year = item.start_date.year
            end_date_year = item.end_date.year

            if start_date_year == end_date_year:
                obj_user_quota = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=start_date_year
                )

                if start_season.id == end_season.id:
                    total_day_count = booking_details.get("total_day_count")
                    userquota_start_season = obj_user_quota.get(season_id=start_season.id)
                else:
                    start_season_days_count = booking_details.get("start_season_days_count")
                    end_season_days_count = booking_details.get("end_season_days_count")

                    userquota_season_start = obj_user_quota.get(season_id=start_season.id)
                    userquota_season_end = obj_user_quota.get(season_id=end_season.id)

                if start_season.id == end_season.id:
                    userquota_start_season.available_nights = userquota_start_season.available_nights - total_day_count
                    userquota_start_season.available_stays = userquota_start_season.available_stays - 1
                    userquota_start_season.save()

                elif start_season.id != end_season.id:
                    if end_season_days_count > 0:
                        userquota_season_end.available_nights = userquota_season_end.available_nights - end_season_days_count

                    userquota_season_start.available_nights = userquota_season_start.available_nights - start_season_days_count

                    if start_season_days_count > end_season_days_count:
                        userquota_season_start.available_stays = userquota_season_start.available_stays - 1

                    elif start_season_days_count < end_season_days_count:
                        userquota_season_end.available_stays = userquota_season_end.available_stays - 1

                    elif start_season_days_count == end_season_days_count:
                        if start_season.position < end_season.position:
                            userquota_season_start.available_stays = userquota_season_start.available_stays - 1
                        else:
                            userquota_season_end.available_stays = userquota_season_end.available_stays - 1

                    userquota_season_start.save()
                    userquota_season_end.save()

            else:
                obj_user_quota_start_year = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=start_date_year
                )
                obj_user_quota_end_year = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=end_date_year
                )

                if start_season.id != end_season.id:
                    start_season_days_count_start_year = booking_details.get("start_season_days_count_start_year")
                    end_season_days_count_start_year = booking_details.get("end_season_days_count_start_year")

                    userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)
                    userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season.id)
                else:
                    total_day_count_start_year = booking_details.get("total_day_count_start_year")
                    userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)

                if end_year_start_season.id != end_year_end_season.id:
                    start_season_days_count_end_year = booking_details.get("start_season_days_count_end_year")
                    end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                    userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)
                    userquota_end_season_end_year = obj_user_quota_end_year.get(season_id=end_year_end_season.id)
                else:
                    total_day_count_end_year = booking_details.get("total_day_count_end_year")
                    userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)

                if start_season.id != end_season.id and end_year_start_season.id != end_year_end_season.id:

                    if end_season_days_count_end_year > 0:
                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year
                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - start_season_days_count_start_year
                    userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights - end_season_days_count_start_year

                    if start_season_days_count_start_year > end_season_days_count_start_year:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                    elif start_season_days_count_start_year < end_season_days_count_start_year:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                    elif start_season_days_count_start_year == end_season_days_count_start_year:
                        if start_season.position < end_season.position:
                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1
                        else:
                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                    if start_season_days_count_end_year > end_season_days_count_end_year:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                    elif start_season_days_count_end_year == end_season_days_count_end_year:
                        if end_year_start_season.position < end_year_end_season.position:
                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1
                        else:
                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                    userquota_start_season_start_year.save()
                    userquota_end_season_start_year.save()
                    userquota_start_season_end_year.save()
                    userquota_end_season_end_year.save()

                elif start_season.id != end_season.id and end_year_start_season.id == end_year_end_season.id:

                    if total_day_count_end_year == 0:
                        pass
                    elif total_day_count_end_year > 0:
                        userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - total_day_count_end_year
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - start_season_days_count_start_year
                    userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights - end_season_days_count_start_year

                    if start_season_days_count_start_year > end_season_days_count_start_year:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                    elif start_season_days_count_start_year < end_season_days_count_start_year:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                    elif start_season_days_count_start_year == end_season_days_count_start_year:
                        if start_season.position < end_season.position:
                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1
                        else:
                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                    userquota_start_season_start_year.save()
                    userquota_end_season_start_year.save()
                    userquota_start_season_end_year.save()

                elif start_season.id == end_season.id and end_year_start_season.id == end_year_end_season.id:

                    if total_day_count_end_year == 0:
                        pass
                    elif total_day_count_end_year > 0:
                        userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - total_day_count_end_year
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                    userquota_start_season_start_year.save()
                    userquota_start_season_end_year.save()

                elif start_season.id == end_season.id and end_year_start_season.id != end_year_end_season.id:

                    if end_season_days_count_end_year > 0:
                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year
                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                    if start_season_days_count_end_year > end_season_days_count_end_year:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                    elif start_season_days_count_end_year == end_season_days_count_end_year:
                        if end_year_start_season.position < end_year_end_season.position:
                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1
                        else:
                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                    userquota_start_season_start_year.save()
                    userquota_start_season_end_year.save()
                    userquota_end_season_end_year.save()

    @staticmethod
    def pending_previous_booking_quota_add(user_id, property_id):
        obj_user = User.objects.get(user_id=user_id)
        obj_property = Property.objects.get(id=property_id)

        today = datetime.now().date()
        today.strftime("%d-%m-%Y")

        obj_booking = Booking.objects.filter(
            user=obj_user, property_id=obj_property, start_date__date__gte=today, booking_status=1
        )

        for item in obj_booking:

            start_season = item.start_season
            end_season = item.end_season
            end_year_start_season = item.end_year_start_season
            end_year_end_season = item.end_year_end_season
            booking_details = item.booking_details
            start_date_year = item.start_date.year
            end_date_year = item.end_date.year

            if start_date_year == end_date_year:
                obj_user_quota = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=start_date_year
                )

                if start_season.id == end_season.id:
                    total_day_count = booking_details.get("total_day_count")
                    userquota_start_season = obj_user_quota.get(season_id=start_season.id)
                else:
                    start_season_days_count = booking_details.get("start_season_days_count")
                    end_season_days_count = booking_details.get("end_season_days_count")

                    userquota_season_start = obj_user_quota.get(season_id=start_season.id)
                    userquota_season_end = obj_user_quota.get(season_id=end_season.id)

                if start_season.id == end_season.id:
                    userquota_start_season.available_nights = userquota_start_season.available_nights + total_day_count
                    userquota_start_season.available_stays = userquota_start_season.available_stays + 1
                    userquota_start_season.save()

                elif start_season.id != end_season.id:

                    if end_season_days_count > 0:
                        userquota_season_end.available_nights = userquota_season_end.available_nights + end_season_days_count

                    userquota_season_start.available_nights = userquota_season_start.available_nights + start_season_days_count

                    if start_season_days_count > end_season_days_count:
                        userquota_season_start.available_stays = userquota_season_start.available_stays + 1

                    elif start_season_days_count < end_season_days_count:
                        userquota_season_end.available_stays = userquota_season_end.available_stays + 1

                    elif start_season_days_count == end_season_days_count:
                        if start_season.position < end_season.position:
                            userquota_season_start.available_stays = userquota_season_start.available_stays + 1
                        else:
                            userquota_season_end.available_stays = userquota_season_end.available_stays + 1

                    userquota_season_start.save()
                    userquota_season_end.save()

            else:
                obj_user_quota_start_year = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=start_date_year
                )
                obj_user_quota_end_year = UserQuota.objects.filter(
                    user=obj_user, property_id=obj_property, year=end_date_year
                )

                if start_season.id != end_season.id:
                    start_season_days_count_start_year = booking_details.get("start_season_days_count_start_year")
                    end_season_days_count_start_year = booking_details.get("end_season_days_count_start_year")

                    userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)
                    userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season.id)
                else:
                    total_day_count_start_year = booking_details.get("total_day_count_start_year")
                    userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)

                if end_year_start_season.id != end_year_end_season.id:
                    start_season_days_count_end_year = booking_details.get("start_season_days_count_end_year")
                    end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                    userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)
                    userquota_end_season_end_year = obj_user_quota_end_year.get(season_id=end_year_end_season.id)
                else:
                    total_day_count_end_year = booking_details.get("total_day_count_end_year")
                    userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)

                if start_season.id != end_season.id and end_year_start_season.id != end_year_end_season.id:

                    if end_season_days_count_end_year == 0:
                        pass
                    elif end_season_days_count_end_year > 0:
                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                    userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year
                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year

                    if start_season_days_count_start_year > end_season_days_count_start_year:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                    elif start_season_days_count_start_year < end_season_days_count_start_year:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                    elif start_season_days_count_start_year == end_season_days_count_start_year:
                        if start_season.position < end_season.position:
                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                        else:
                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                    if start_season_days_count_end_year > end_season_days_count_end_year:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                    elif start_season_days_count_end_year == end_season_days_count_end_year:
                        if end_year_start_season.position < end_year_end_season.position:
                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                        else:
                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                    userquota_start_season_start_year.save()
                    userquota_end_season_start_year.save()
                    userquota_start_season_end_year.save()
                    userquota_end_season_end_year.save()

                elif start_season.id != end_season.id and end_year_start_season.id == end_year_end_season.id:

                    if total_day_count_end_year == 0:
                        pass
                    elif total_day_count_end_year > 0:

                        userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                    userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year

                    if start_season_days_count_start_year > end_season_days_count_start_year:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                    elif start_season_days_count_start_year < end_season_days_count_start_year:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                    elif start_season_days_count_start_year == end_season_days_count_start_year:
                        if start_season.position < end_season.position:
                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                        else:
                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                    userquota_start_season_start_year.save()
                    userquota_end_season_start_year.save()
                    userquota_start_season_end_year.save()

                elif start_season.id == end_season.id and end_year_start_season.id == end_year_end_season.id:

                    if total_day_count_end_year == 0:
                        pass
                    elif total_day_count_end_year > 0:
                        userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                    userquota_start_season_start_year.save()
                    userquota_start_season_end_year.save()

                elif start_season.id == end_season.id and end_year_start_season.id != end_year_end_season.id:

                    if end_season_days_count_end_year == 0:
                        pass
                    elif end_season_days_count_end_year > 0:
                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year

                    if start_season_days_count_end_year > end_season_days_count_end_year:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                    elif start_season_days_count_end_year == end_season_days_count_end_year:
                        if end_year_start_season.position < end_year_end_season.position:
                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                        else:
                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                    userquota_start_season_start_year.save()
                    userquota_start_season_end_year.save()
                    userquota_end_season_end_year.save()

    @staticmethod
    def calculate_star_night_count(overlapping_holiday_plans, start_date_obj, end_date_obj):
        star_night_count = 0
        for holiday_plan in overlapping_holiday_plans:
            # Count of star night between start and end dates
            if holiday_plan.is_start_night:
                # star night between start_date and end_date
                if start_date_obj.date() >= holiday_plan.holiday_start_date and end_date_obj.date() <= holiday_plan.holiday_end_date:

                    star_night_count += (end_date_obj.date() - start_date_obj.date()).days

                    # star night between end_date  only
                elif start_date_obj.date() < holiday_plan.holiday_start_date <= end_date_obj.date() <= holiday_plan.holiday_end_date:

                    star_night_count += (end_date_obj.date() - holiday_plan.holiday_start_date).days

                    # star night between start_date only
                elif holiday_plan.holiday_start_date <= start_date_obj.date() <= holiday_plan.holiday_end_date < end_date_obj.date():

                    star_night_count += (holiday_plan.holiday_end_date - start_date_obj.date()).days + 1

                elif holiday_plan.holiday_start_date > start_date_obj.date() and end_date_obj.date() > holiday_plan.holiday_end_date:
                    star_night_count += (holiday_plan.holiday_end_date - holiday_plan.holiday_start_date).days + 1

        return star_night_count

    @staticmethod
    def calculate_star_night_count_cross_year(overlapping_holiday_plans, start_date_obj, end_date_obj, star_night_count_start_year):

        for holiday_plan in overlapping_holiday_plans:
            if holiday_plan.is_start_night:
                # star night between start_date and end_date
                if start_date_obj.date() >= holiday_plan.holiday_start_date and end_date_obj.date() <= holiday_plan.holiday_end_date:

                    star_night_count_start_year += 1

                    # star night between start_date only
                elif start_date_obj.date() < holiday_plan.holiday_start_date <= end_date_obj.date() <= holiday_plan.holiday_end_date:

                    star_night_count_start_year += 1

        return star_night_count_start_year

    @staticmethod
    def get_season_info(overlapping_holiday_plans, start_date_obj, end_date_obj):
        start_season_id = None
        start_season_position = None
        end_season_id = None
        end_season_position = None

        for holiday_plan in overlapping_holiday_plans:
            if holiday_plan.is_start_night == False and holiday_plan.is_holiday == False:
                # For start season
                if holiday_plan.holiday_start_date <= start_date_obj.date() <= holiday_plan.holiday_end_date:
                    start_season_id = holiday_plan.property_season_id.id
                    start_season_position = holiday_plan.property_season_id.position

                # For end season
                if holiday_plan.holiday_start_date <= end_date_obj.date() <= holiday_plan.holiday_end_date:
                    end_season_id = holiday_plan.property_season_id.id
                    end_season_position = holiday_plan.property_season_id.position

        return start_season_id, start_season_position, end_season_id, end_season_position

    @staticmethod
    def calculate_season_days(overlapping_holiday_plans, start_season, end_season, start_date_obj, end_date_obj):
        start_season_days_count = 0
        end_season_days_count = 0
        total_day_count = 0

        if start_season == end_season:
            total_day_count = (end_date_obj.date() - start_date_obj.date()).days
        else:
            for holiday_plan in overlapping_holiday_plans:
                if not holiday_plan.is_start_night and not holiday_plan.is_holiday:
                    if holiday_plan.holiday_start_date <= start_date_obj.date() <= holiday_plan.holiday_end_date:
                        start_season_days_count += (holiday_plan.holiday_end_date - start_date_obj.date()).days + 1
                    if holiday_plan.holiday_start_date <= end_date_obj.date() <= holiday_plan.holiday_end_date:
                        end_season_days_count += (end_date_obj.date() - holiday_plan.holiday_start_date).days

        return start_season_days_count, end_season_days_count, total_day_count

    @staticmethod
    def get_user_quota(obj_user, obj_property, year, start_season_id, end_season_id):
        user_quota = UserQuota.objects.filter(user=obj_user, property_id=obj_property, year=year)
        user_quota_start_season = user_quota.filter(season_id=start_season_id).first()
        user_quota_end_season = user_quota.filter(season_id=end_season_id).first()
        return user_quota_start_season, user_quota_end_season

    @staticmethod
    def check_booking_rules(booking_rule, start_date_obj, user_auth_id,
                            property_id, obj_purchase_request):

        today = datetime.now().date()
        difference_day = (start_date_obj.date() - today).days

        booking_star_night_count = 0
        booking_normal_night_count = 0

        obj_booking = Booking.objects.filter(
            user=user_auth_id, property_id=property_id, start_date__date__gte=today).exclude(
            booking_status__in=[0, 4])

        for item in obj_booking:
            if item.star_nights > 0:
                booking_star_night_count += 1
            elif not item.is_short_booking:
                booking_normal_night_count += 1

        number_of_star_night_booking = booking_rule.number_of_star_night_booking * obj_purchase_request.number_of_shares_approved
        number_of_normal_booking = booking_rule.number_of_normal_booking * obj_purchase_request.number_of_shares_approved

        return difference_day, booking_star_night_count, booking_normal_night_count, number_of_star_night_booking, number_of_normal_booking

    @staticmethod
    def check_normal_booking_rules(booking_rule, difference_day, context, booking_star_night_count,
                                   number_of_star_night_booking, star_night_count,
                                   booking_normal_night_count, number_of_normal_booking):

        if booking_rule.till_days < difference_day:
            if booking_star_night_count < number_of_star_night_booking and star_night_count > 0:
                return True, context
            elif booking_normal_night_count < number_of_normal_booking and star_night_count == 0:
                return True, context
            elif booking_normal_night_count < number_of_normal_booking and booking_star_night_count >= number_of_star_night_booking and star_night_count > 0:
                return False, "Sorry! You currently have a star week booking. You can only make normal bookings at this time."
            elif booking_normal_night_count >= number_of_normal_booking and star_night_count == 0 and booking_star_night_count < number_of_star_night_booking:
                return False, f"Sorry! You currently have a normal booking. You can only book {number_of_normal_booking} normal booking at a time. You can only make star bookings at this time."
            else:
                return False, f"Sorry! You currently have {number_of_normal_booking + number_of_star_night_booking} active bookings. To make a new booking, please either use one of your existing bookings or cancel one of them."
        else:
            if booking_star_night_count < number_of_star_night_booking and star_night_count > 0:
                return True, context
            elif booking_star_night_count >= number_of_star_night_booking and star_night_count > 0:
                return False, "Sorry! You currently have a star week booking. You can only make normal bookings at this time."
            else:
                return True, context


    @staticmethod
    def check_user_quota_deduction(start_season_days_count, end_season_days_count, start_season_position,
                                   end_season_position, user_quota_start_season, user_quota_end_season):

        if (
                (start_season_days_count > end_season_days_count and user_quota_start_season.available_stays > 0) or
                (start_season_days_count < end_season_days_count and user_quota_end_season.available_stays > 0) or
                (start_season_days_count == end_season_days_count and (
                        (start_season_position < end_season_position and user_quota_start_season.available_stays > 0) or
                        (start_season_position > end_season_position and user_quota_end_season.available_stays > 0)
                ))):
            return True
        else:
            return False

    @staticmethod
    def check_user_quota_deduction_same_year_condition_1(
            start_season_days_count, end_season_days_count, start_season_position, end_season_position,
            user_quota_start_season, user_quota_end_season
    ):
        if (
                (0 < end_season_days_count <= user_quota_end_season.available_nights and start_season_days_count <= user_quota_start_season.available_nights)
                or
                (end_season_days_count == 0 and user_quota_start_season.available_nights >= start_season_days_count and user_quota_start_season.available_stays > 0)
        ):
            return BookingEligibleService.check_user_quota_deduction(
                start_season_days_count, end_season_days_count, start_season_position, end_season_position,
                user_quota_start_season, user_quota_end_season
            )
        else:
            return False


    @staticmethod
    def check_user_quota_deduction_cross_year_condition_1(start_season_days_count_start_year,
        end_season_days_count_start_year, start_season_days_count_end_year, end_season_days_count_end_year,
        start_season_position, end_season_position, end_year_start_season_position, end_year_end_season_position,
        user_quota_start_season_start_year, user_quota_end_season_start_year, user_quota_start_season_end_year,
        user_quota_end_season_end_year
    ):

        if (
                end_season_days_count_end_year > 0 and start_season_days_count_start_year <= user_quota_start_season_start_year.available_nights and
                end_season_days_count_start_year <= user_quota_end_season_start_year.available_nights and
                start_season_days_count_end_year <= user_quota_start_season_end_year.available_nights and
                end_season_days_count_end_year <= user_quota_end_season_end_year.available_nights
        ) or (
                end_season_days_count_end_year == 0 and start_season_days_count_start_year <= user_quota_start_season_start_year.available_nights and
                end_season_days_count_start_year <= user_quota_end_season_start_year.available_nights and
                start_season_days_count_end_year <= user_quota_start_season_end_year.available_nights
        ):
            is_success_1 = BookingEligibleService.check_user_quota_deduction(
                start_season_days_count_start_year, end_season_days_count_start_year, start_season_position,
                end_season_position, user_quota_start_season_start_year, user_quota_end_season_start_year
            )

            is_success_2 = BookingEligibleService.check_user_quota_deduction(
                start_season_days_count_end_year, end_season_days_count_end_year, end_year_start_season_position,
                end_year_end_season_position, user_quota_start_season_end_year, user_quota_end_season_end_year
            )

            return is_success_1 and is_success_2

        else:
            return False


    @staticmethod
    def check_user_quota_deduction_cross_year_condition_2(
                            start_season_days_count_start_year, end_season_days_count_start_year, total_day_count_end_year,
                            start_season_position, end_season_position, user_quota_start_season_start_year,
                            user_quota_end_season_start_year, user_quota_start_season_end_year
    ):

        if (
                total_day_count_end_year > 0 and start_season_days_count_start_year <= user_quota_start_season_start_year.available_nights and
                end_season_days_count_start_year <= user_quota_end_season_start_year.available_nights and
                total_day_count_end_year <= user_quota_start_season_end_year.available_nights and
                user_quota_start_season_end_year.available_stays > 0
        ) or (
                total_day_count_end_year == 0 and start_season_days_count_start_year <= user_quota_start_season_start_year.available_nights and
                end_season_days_count_start_year <= user_quota_end_season_start_year.available_nights
        ):

            return BookingEligibleService.check_user_quota_deduction(start_season_days_count_start_year,
                end_season_days_count_start_year, start_season_position, end_season_position,
                user_quota_start_season_start_year, user_quota_end_season_start_year)

        else:
            return False

    @staticmethod
    def check_user_quota_deduction_cross_year_condition_3(
        total_day_count_start_year, total_day_count_end_year, user_quota_start_season_start_year,
        user_quota_start_season_end_year):

        if (
            total_day_count_end_year > 0 and total_day_count_start_year <= user_quota_start_season_start_year.available_nights and
            user_quota_start_season_start_year.available_stays > 0 and total_day_count_end_year <= user_quota_start_season_end_year.available_nights and
            user_quota_start_season_end_year.available_stays > 0
        ) or (
                total_day_count_end_year == 0 and total_day_count_start_year <= user_quota_start_season_start_year.available_nights and
                user_quota_start_season_start_year.available_stays > 0
        ):
            return True
        else:
            return False

    @staticmethod
    def check_user_quota_deduction_cross_year_condition_4(
            total_day_count_start_year, start_season_days_count_end_year, end_season_days_count_end_year,
            end_year_start_season_position, end_year_end_season_position, user_quota_start_season_start_year,
            user_quota_start_season_end_year, user_quota_end_season_end_year
    ):

        if (
                end_season_days_count_end_year > 0 and total_day_count_start_year <= user_quota_start_season_start_year.available_nights and
                user_quota_start_season_start_year.available_stays > 0 and start_season_days_count_end_year <= user_quota_start_season_end_year.available_nights and
                end_season_days_count_end_year <= user_quota_end_season_end_year.available_nights
        ) or (
                end_season_days_count_end_year == 0 and total_day_count_start_year <= user_quota_start_season_start_year.available_nights and
                user_quota_start_season_start_year.available_stays > 0 and start_season_days_count_end_year <= user_quota_start_season_end_year.available_nights
        ):
                return BookingEligibleService.check_user_quota_deduction(
                    start_season_days_count_end_year, end_season_days_count_end_year, end_year_start_season_position,
                    end_year_end_season_position, user_quota_start_season_end_year, user_quota_end_season_end_year
                )

        else:
            return False


class BookingCreateService:
    @staticmethod
    def get_season_info(overlapping_holiday_plans, start_date_obj, end_date_obj):
        start_season_id = None
        end_season_id = None
        start_season = None
        serializers_start_season = None
        end_season = None
        serializers_end_season = None

        for holiday_plan in overlapping_holiday_plans:
            if holiday_plan.is_start_night == False and holiday_plan.is_holiday == False:
                # For start season
                if holiday_plan.holiday_start_date <= start_date_obj.date() <= holiday_plan.holiday_end_date:
                    start_season_id = holiday_plan.property_season_id.id
                    start_season = holiday_plan.property_season_id
                    serializers_start_season = SeasonSerializers(start_season).data

                # For end season
                if holiday_plan.holiday_start_date <= end_date_obj.date() <= holiday_plan.holiday_end_date:
                    end_season_id = holiday_plan.property_season_id.id
                    end_season = holiday_plan.property_season_id
                    serializers_end_season = SeasonSerializers(end_season).data

        return start_season_id, start_season, serializers_start_season, end_season_id, end_season, serializers_end_season


    @staticmethod
    def get_validate_data(lock_code, start_date, end_date, booking_rule):
        if lock_code:
            lock_expires_at = end_date
        else:
            lock_expires_at = None

        today = datetime.now().date()
        today.strftime("%d-%m-%Y")
        difference_day = (start_date.date() - today).days

        if booking_rule.till_days < difference_day:
            is_short_booking = False
        else:
            is_short_booking = True

        return lock_expires_at, is_short_booking


class BookingEditService:

    @staticmethod
    def previous_booking_quota_add(booking_id):
        obj_booking = Booking.objects.get(id=booking_id)

        start_season = obj_booking.start_season
        end_season = obj_booking.end_season
        end_year_start_season = obj_booking.end_year_start_season
        end_year_end_season = obj_booking.end_year_end_season
        booking_details = obj_booking.booking_details
        start_date_year = obj_booking.start_date.year
        end_date_year = obj_booking.end_date.year

        if start_date_year == end_date_year:
            obj_user_quota = UserQuota.objects.filter(
                user=obj_booking.user, property_id=obj_booking.property_id, year=start_date_year
            )

            if start_season.id == end_season.id:
                total_day_count = booking_details.get("total_day_count")
                userquota_start_season = obj_user_quota.get(season_id=start_season.id)
            else:
                start_season_days_count = booking_details.get("start_season_days_count")
                end_season_days_count = booking_details.get("end_season_days_count")

                userquota_season_start = obj_user_quota.get(season_id=start_season.id)
                userquota_season_end = obj_user_quota.get(season_id=end_season.id)

            if start_season.id == end_season.id:

                userquota_start_season.available_nights = userquota_start_season.available_nights + total_day_count
                userquota_start_season.available_stays = userquota_start_season.available_stays + 1
                userquota_start_season.save()

            elif start_season.id != end_season.id:

                if end_season_days_count == 0:
                    pass
                elif end_season_days_count > 0:
                    userquota_season_end.available_nights = userquota_season_end.available_nights + end_season_days_count

                userquota_season_start.available_nights = userquota_season_start.available_nights + start_season_days_count

                if start_season_days_count > end_season_days_count:
                    userquota_season_start.available_stays = userquota_season_start.available_stays + 1

                elif start_season_days_count < end_season_days_count:
                    userquota_season_end.available_stays = userquota_season_end.available_stays + 1

                elif start_season_days_count == end_season_days_count:
                    if start_season.position < end_season.position:
                        userquota_season_start.available_stays = userquota_season_start.available_stays + 1
                    else:
                        userquota_season_end.available_stays = userquota_season_end.available_stays + 1

                userquota_season_start.save()
                userquota_season_end.save()

        else:
            obj_user_quota_start_year = UserQuota.objects.filter(
                user=obj_booking.user, property_id=obj_booking.property_id, year=start_date_year
            )
            obj_user_quota_end_year = UserQuota.objects.filter(
                user=obj_booking.user, property_id=obj_booking.property_id, year=end_date_year
            )

            if start_season.id != end_season.id:
                start_season_days_count_start_year = booking_details.get("start_season_days_count_start_year")
                end_season_days_count_start_year = booking_details.get("end_season_days_count_start_year")

                userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)
                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season.id)
            else:
                total_day_count_start_year = booking_details.get("total_day_count_start_year")
                userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)

            if end_year_start_season.id != end_year_end_season.id:
                start_season_days_count_end_year = booking_details.get("start_season_days_count_end_year")
                end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)
                userquota_end_season_end_year = obj_user_quota_end_year.get(season_id=end_year_end_season.id)
            else:
                total_day_count_end_year = booking_details.get("total_day_count_end_year")
                userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)

            if start_season.id != end_season.id and end_year_start_season.id != end_year_end_season.id:

                if end_season_days_count_end_year == 0:
                    pass
                elif end_season_days_count_end_year > 0:
                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year
                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year

                if start_season_days_count_start_year > end_season_days_count_start_year:
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                elif start_season_days_count_start_year < end_season_days_count_start_year:
                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                elif start_season_days_count_start_year == end_season_days_count_start_year:
                    if start_season.position < end_season.position:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                    else:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                if start_season_days_count_end_year > end_season_days_count_end_year:
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                elif start_season_days_count_end_year < end_season_days_count_end_year:
                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                elif start_season_days_count_end_year == end_season_days_count_end_year:
                    if end_year_start_season.position < end_year_end_season.position:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                    else:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                userquota_start_season_start_year.save()
                userquota_end_season_start_year.save()
                userquota_start_season_end_year.save()
                userquota_end_season_end_year.save()

            elif start_season.id != end_season.id and end_year_start_season.id == end_year_end_season.id:

                if total_day_count_end_year == 0:
                    pass
                elif total_day_count_end_year > 0:

                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year

                if start_season_days_count_start_year > end_season_days_count_start_year:
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                elif start_season_days_count_start_year < end_season_days_count_start_year:
                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                elif start_season_days_count_start_year == end_season_days_count_start_year:
                    if start_season.position < end_season.position:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                    else:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                userquota_start_season_start_year.save()
                userquota_end_season_start_year.save()
                userquota_start_season_end_year.save()

            elif start_season.id == end_season.id and end_year_start_season.id == end_year_end_season.id:

                if total_day_count_end_year == 0:
                    pass
                elif total_day_count_end_year > 0:
                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                userquota_start_season_start_year.save()
                userquota_start_season_end_year.save()

            elif start_season.id == end_season.id and end_year_start_season.id != end_year_end_season.id:

                if end_season_days_count_end_year == 0:
                    pass
                elif end_season_days_count_end_year > 0:
                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year
                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                if start_season_days_count_end_year > end_season_days_count_end_year:
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                elif start_season_days_count_end_year < end_season_days_count_end_year:
                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                elif start_season_days_count_end_year == end_season_days_count_end_year:
                    if end_year_start_season.position < end_year_end_season.position:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                    else:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                userquota_start_season_start_year.save()
                userquota_start_season_end_year.save()
                userquota_end_season_end_year.save()

    @staticmethod
    def previous_booking_quota_deduction(booking_id):
        obj_booking = Booking.objects.get(id=booking_id)

        start_season = obj_booking.start_season
        end_season = obj_booking.end_season
        end_year_start_season = obj_booking.end_year_start_season
        end_year_end_season = obj_booking.end_year_end_season
        booking_details = obj_booking.booking_details
        start_date_year = obj_booking.start_date.year
        end_date_year = obj_booking.end_date.year

        if end_date_year == start_date_year:

            obj_user_quota = UserQuota.objects.filter(user_auth_id=obj_booking.user_auth_id,
                                                      property_id=obj_booking.property_id, year=start_date_year)

            if start_season.id == end_season.id:
                total_day_count = booking_details.get("total_day_count")
                userquota_start_season = obj_user_quota.get(season_id=start_season.id)
            else:
                start_season_days_count = booking_details.get("start_season_days_count")
                end_season_days_count = booking_details.get("end_season_days_count")

                userquota_season_start = obj_user_quota.get(season_id=start_season.id)
                userquota_season_end = obj_user_quota.get(season_id=end_season.id)

            if start_season.id == end_season.id:

                userquota_start_season.available_nights = userquota_start_season.available_nights - total_day_count
                userquota_start_season.available_stays = userquota_start_season.available_stays - 1
                userquota_start_season.save()

            elif start_season.id != end_season.id:

                if end_season_days_count == 0:
                    pass
                elif end_season_days_count > 0:
                    userquota_season_end.available_nights = userquota_season_end.available_nights - end_season_days_count

                userquota_season_start.available_nights = userquota_season_start.available_nights - start_season_days_count

                if start_season_days_count > end_season_days_count:
                    userquota_season_start.available_stays = userquota_season_start.available_stays - 1

                elif start_season_days_count < end_season_days_count:
                    userquota_season_end.available_stays = userquota_season_end.available_stays - 1

                elif start_season_days_count == end_season_days_count:
                    if start_season.position < end_season.position:
                        userquota_season_start.available_stays = userquota_season_start.available_stays - 1
                    else:
                        userquota_season_end.available_stays = userquota_season_end.available_stays - 1

                userquota_season_start.save()
                userquota_season_end.save()

        else:
            obj_user_quota_start_year = UserQuota.objects.filter(user_auth_id=obj_booking.user_auth_id,
                                                                 property_id=obj_booking.property_id,
                                                                 year=start_date_year)
            obj_user_quota_end_year = UserQuota.objects.filter(user_auth_id=obj_booking.user_auth_id,
                                                               property_id=obj_booking.property_id, year=end_date_year)

            if start_season.id != end_season.id:
                start_season_days_count_start_year = booking_details.get("start_season_days_count_start_year")
                end_season_days_count_start_year = booking_details.get("end_season_days_count_start_year")

                userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)
                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season.id)
            else:
                total_day_count_start_year = booking_details.get("total_day_count_start_year")
                userquota_start_season_start_year = obj_user_quota_start_year.get(season_id=start_season.id)

            if end_year_start_season.id != end_year_end_season.id:
                start_season_days_count_end_year = booking_details.get("start_season_days_count_end_year")
                end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)
                userquota_end_season_end_year = obj_user_quota_end_year.get(season_id=end_year_end_season.id)
            else:
                total_day_count_end_year = booking_details.get("total_day_count_end_year")
                userquota_start_season_end_year = obj_user_quota_end_year.get(season_id=end_year_start_season.id)

            if start_season.id != end_season.id and end_year_start_season.id != end_year_end_season.id:

                if end_season_days_count_end_year == 0:
                    pass
                elif end_season_days_count_end_year > 0:
                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - start_season_days_count_start_year
                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights - end_season_days_count_start_year

                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year

                if start_season_days_count_start_year > end_season_days_count_start_year:
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                elif start_season_days_count_start_year < end_season_days_count_start_year:
                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                elif start_season_days_count_start_year == end_season_days_count_start_year:
                    if start_season.position < end_season.position:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1
                    else:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                if start_season_days_count_end_year > end_season_days_count_end_year:
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                elif start_season_days_count_end_year < end_season_days_count_end_year:
                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                elif start_season_days_count_end_year == end_season_days_count_end_year:
                    if end_year_start_season.position < end_year_end_season.position:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1
                    else:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                userquota_start_season_start_year.save()
                userquota_end_season_start_year.save()
                userquota_start_season_end_year.save()
                userquota_end_season_end_year.save()

            elif start_season.id != end_season.id and end_year_start_season.id == end_year_end_season.id:

                if total_day_count_end_year == 0:
                    pass
                elif total_day_count_end_year > 0:
                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - total_day_count_end_year
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - start_season_days_count_start_year
                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights - end_season_days_count_start_year

                if start_season_days_count_start_year > end_season_days_count_start_year:
                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                elif start_season_days_count_start_year < end_season_days_count_start_year:
                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                elif start_season_days_count_start_year == end_season_days_count_start_year:
                    if start_season.position < end_season.position:
                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1
                    else:
                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                userquota_start_season_start_year.save()
                userquota_end_season_start_year.save()
                userquota_start_season_end_year.save()

            elif start_season.id == end_season.id and end_year_start_season.id == end_year_end_season.id:
                if total_day_count_end_year == 0:
                    pass
                elif total_day_count_end_year > 0:
                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - total_day_count_end_year
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                userquota_start_season_start_year.save()
                userquota_start_season_end_year.save()

            elif start_season.id == end_season.id and end_year_start_season.id != end_year_end_season.id:

                if end_season_days_count_end_year == 0:
                    pass
                elif end_season_days_count_end_year > 0:
                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1
                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year

                if start_season_days_count_end_year > end_season_days_count_end_year:
                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                elif start_season_days_count_end_year < end_season_days_count_end_year:
                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                elif start_season_days_count_end_year == end_season_days_count_end_year:
                    if end_year_start_season.position < end_year_end_season.position:
                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1
                    else:
                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                userquota_start_season_start_year.save()
                userquota_start_season_end_year.save()
                userquota_end_season_end_year.save()

    @staticmethod
    def booking_switch_condition(old_star_nights, star_night_count):

        if (old_star_nights == 0 and star_night_count == 0) or (old_star_nights != 0 and star_night_count != 0) :
            return True, ""
        elif old_star_nights == 0 and star_night_count != 0:
            return False, "Your booking switch from normal booking to star nights booking."
        elif old_star_nights != 0 and star_night_count == 0:
            return False, " Your booking switch from star nights booking to normal booking."
        else:
            return False, "Select valid date."

