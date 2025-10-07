import datetime
from datetime import datetime

from django.db.models import Q
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.models import HolidayPlan
from apps.booking.serializers import PropertyPurchaseLeadApprovedGetSerializer, BookingSerializer, \
    BookingEditSerializer
from apps.booking.services import BookingEditService, BookingEligibleService
from apps.master import util
from apps.properties.models import UserQuota, Property, PropertyPurchaseLead
from apps.profiles.models import UserProfileDetail
from apps.notifications.compat import EmailNotificationCompat as EmailNotification
from django.contrib.auth import get_user_model

User = get_user_model()


# new Approve booking and edit approve booking, reject booking , approve cancel booking , reject cancle booking
# eligible for edit a booking      
class UpdateBookingStatusView(APIView):
    permission_classes = [IsAuthenticated]

    # new Approve booking and edit approve booking, reject booking , approve cancel booking , reject cancle booking   
    def put(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            if booking_id:
                booking_reason = request.data.get('booking_reason', None)
                booking_status = request.data.get('booking_status')
                lock_code = request.data.get('lock_code', None)
                lock_expires_at = request.data.get('lock_expires_at', None)

                try:
                    obj_booking = Booking.objects.get(id=booking_id)
                except Booking.DoesNotExist:
                    return Response(util.error(self, "Booking not found."))

                user = obj_booking.user
                property_id = obj_booking.property_id
                start_date_year = obj_booking.start_date.year
                end_date_year = obj_booking.end_date.year
                start_season_id = obj_booking.start_season
                end_season_id = obj_booking.end_season
                end_year_start_season_id = obj_booking.end_year_start_season
                end_year_end_season_id = obj_booking.end_year_end_season
                booking_details = obj_booking.booking_details
                start_date = obj_booking.start_date
                end_date = obj_booking.end_date
                old_booking_id = obj_booking.booking_id
                is_swap_booking = obj_booking.is_swap_booking
                family_member = obj_booking.family_member

                if booking_details is not None:
                    pass
                else:
                    return Response(util.error(self, "Booking details not found."))

                try:
                    profileobj = UserProfileDetail.objects.get(user=user)
                except UserProfileDetail.DoesNotExist:
                    return Response(util.error(self, "Profile not found."))

                email_start_date = start_date.date()
                email_end_date = end_date.date()

                start_date = start_date.strftime("%Y-%m-%d")
                end_date = end_date.strftime("%Y-%m-%d")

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
                    'email': user.primary_email,
                    'property_address': property_id.address_line_1,
                    'dates': f"{formatted_start_date} to {formatted_end_date}",
                    'username': profileobj.first_name,
                    'property': property_id.title,
                    'admin_name': "Partment Admin",
                    'lock_code': lock_code,

                }

                if family_member is not None :
                    data1 = {
                        'email': family_member.primary_email,
                        'property_address': property_id.address_line_1,
                        'dates': f"{formatted_start_date} to {formatted_end_date}",
                        'username': profileobj.first_name,
                        'property': property_id.title,
                        'admin_name': "Partment Admin",
                        'lock_code': lock_code,

                    }
                
                if int(booking_status) == 2:

                    if old_booking_id != None:
                        try:
                            obj_old_booking = Booking.objects.get(id=old_booking_id.id)
                        except Booking.DoesNotExist:
                            return Response(util.error(self, "Booking not found."))

                        old_user_auth_id = obj_old_booking.user_auth_id
                        old_property_id = obj_old_booking.property_id
                        old_start_date_year = obj_old_booking.start_date.year
                        old_end_date_year = obj_old_booking.end_date.year
                        old_start_season_id = obj_old_booking.start_season
                        old_end_season_id = obj_old_booking.end_season
                        old_end_year_start_season_id = obj_old_booking.end_year_start_season
                        old_end_year_end_season_id = obj_old_booking.end_year_end_season
                        old_booking_details = obj_old_booking.booking_details

                        if old_booking_details is not None:
                            pass
                        else:
                            return Response(util.error(self, "Previous Booking details not found."))

                        if obj_old_booking.booking_status == 2 or obj_old_booking.booking_status == 5 or obj_old_booking.booking_status == 3:

                            if old_start_date_year == old_end_date_year:
                                obj_old_user_quota = UserQuota.objects.filter(user_auth_id=old_user_auth_id,
                                                                              property_id=old_property_id,
                                                                              year=old_start_date_year)

                                if old_start_season_id != old_end_season_id:
                                    try:
                                        old_userquota_start_season = obj_old_user_quota.get(
                                            season_id=old_start_season_id)
                                        old_userquota_end_season = obj_old_user_quota.get(season_id=old_end_season_id)

                                        start_season_days_count = old_booking_details.get("start_season_days_count")
                                        end_season_days_count = old_booking_details.get("end_season_days_count")

                                        if end_season_days_count == 0:
                                            pass
                                        elif end_season_days_count > 0:
                                            old_userquota_end_season.available_nights = old_userquota_end_season.available_nights + end_season_days_count

                                        old_userquota_start_season.available_nights = old_userquota_start_season.available_nights + start_season_days_count

                                        if start_season_days_count > end_season_days_count:
                                            old_userquota_start_season.available_stays = old_userquota_start_season.available_stays + 1

                                        elif start_season_days_count < end_season_days_count:
                                            old_userquota_end_season.available_stays = old_userquota_end_season.available_stays + 1

                                        elif start_season_days_count == end_season_days_count:

                                            if old_start_season_id.position < old_end_season_id.position:
                                                old_userquota_start_season.available_stays = old_userquota_start_season.available_stays + 1
                                            else:
                                                old_userquota_end_season.available_stays = old_userquota_end_season.available_stays + 1

                                        obj_old_booking.booking_status = 0
                                        old_userquota_start_season.save()
                                        old_userquota_end_season.save()
                                        obj_old_booking.save()
                                    except:
                                        return Response(util.error(self, "season not same and userquota is empty"))
                                else:
                                    try:
                                        old_userquota_start_season = obj_old_user_quota.get(
                                            season_id=old_start_season_id)
                                        season_days_count = old_booking_details.get("total_day_count")

                                        old_userquota_start_season.available_nights = old_userquota_start_season.available_nights + season_days_count
                                        old_userquota_start_season.available_stays = old_userquota_start_season.available_stays + 1
                                        obj_old_booking.booking_status = 0

                                        old_userquota_start_season.save()
                                        obj_old_booking.save()

                                    except:
                                        return Response(util.error(self, "season are same and userquota is empty"))

                            else:

                                obj_old_user_quota_start_year = UserQuota.objects.filter(user_auth_id=old_user_auth_id,
                                                                                         property_id=old_property_id,
                                                                                         year=old_start_date_year)
                                obj_old_user_quota_end_year = UserQuota.objects.filter(user_auth_id=old_user_auth_id,
                                                                                       property_id=old_property_id,
                                                                                       year=old_end_date_year)

                                if old_start_season_id != old_end_season_id:
                                    start_season_days_count_start_year = old_booking_details.get(
                                        "start_season_days_count_start_year")
                                    end_season_days_count_start_year = old_booking_details.get(
                                        "end_season_days_count_start_year")
                                    userquota_start_season_start_year = obj_old_user_quota_start_year.get(
                                        season_id=old_start_season_id)
                                    userquota_end_season_start_year = obj_old_user_quota_start_year.get(
                                        season_id=old_end_season_id)

                                else:
                                    total_day_count_start_year = old_booking_details.get("total_day_count_start_year")
                                    userquota_start_season_start_year = obj_old_user_quota_start_year.get(
                                        season_id=old_start_season_id)

                                if old_end_year_start_season_id != old_end_year_end_season_id:

                                    start_season_days_count_end_year = old_booking_details.get(
                                        "start_season_days_count_end_year")
                                    end_season_days_count_end_year = old_booking_details.get(
                                        "end_season_days_count_end_year")

                                    userquota_start_season_end_year = obj_old_user_quota_end_year.get(
                                        season_id=old_end_year_start_season_id)
                                    userquota_end_season_end_year = obj_old_user_quota_end_year.get(
                                        season_id=old_end_year_end_season_id)
                                else:
                                    total_day_count_end_year = old_booking_details.get("total_day_count_end_year")
                                    userquota_start_season_end_year = obj_old_user_quota_end_year.get(
                                        season_id=old_end_year_start_season_id)

                                if old_start_season_id != old_end_season_id and old_end_year_start_season_id != old_end_year_end_season_id:

                                    try:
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

                                            if old_start_season_id.position < old_end_season_id.position:
                                                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                                            else:
                                                userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                        if start_season_days_count_end_year > end_season_days_count_end_year:
                                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                        elif start_season_days_count_end_year < end_season_days_count_end_year:
                                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                        elif start_season_days_count_end_year == end_season_days_count_end_year:

                                            if old_end_year_start_season_id.position < old_end_year_end_season_id.position:
                                                userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                                            else:
                                                userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                        obj_old_booking.booking_status = 0
                                        obj_old_booking.save()
                                        userquota_start_season_start_year.save()
                                        userquota_end_season_start_year.save()
                                        userquota_start_season_end_year.save()
                                        userquota_end_season_end_year.save()

                                    except:
                                        return Response(util.error(self, "season are same and userquota is empty"))

                                elif old_start_season_id != old_end_season_id and old_end_year_start_season_id == old_end_year_end_season_id:
                                    try:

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

                                            if old_start_season_id.position < old_end_season_id.position:
                                                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1
                                            else:
                                                userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                        obj_old_booking.booking_status = 0
                                        obj_old_booking.save()
                                        userquota_start_season_start_year.save()
                                        userquota_end_season_start_year.save()
                                        userquota_start_season_end_year.save()

                                    except:
                                        return Response(util.error(self, "season are same and userquota is empty"))

                                elif old_start_season_id == old_end_season_id and old_end_year_start_season_id == old_end_year_end_season_id:

                                    try:
                                        if total_day_count_end_year == 0:
                                            pass
                                        elif total_day_count_end_year > 0:
                                            userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                        userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                        obj_old_booking.booking_status = 0
                                        obj_old_booking.save()
                                        userquota_start_season_start_year.save()
                                        userquota_start_season_end_year.save()

                                    except:
                                        return Response(util.error(self, "season are same and userquota is empty"))

                                elif old_start_season_id == old_end_season_id and old_end_year_start_season_id != old_end_year_end_season_id:

                                    try:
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

                                            if old_end_year_start_season_id.position < old_end_year_end_season_id.position:
                                                userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1
                                            else:
                                                userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                        obj_old_booking.booking_status = 0
                                        obj_old_booking.save()
                                        userquota_start_season_start_year.save()
                                        userquota_start_season_end_year.save()
                                        userquota_end_season_end_year.save()
                                    except:
                                        return Response(util.error(self, "season are same and userquota is empty"))

                        elif obj_old_booking.booking_status == 0 or obj_old_booking.booking_status == 1 or obj_old_booking.booking_status == 4:
                            obj_old_booking.booking_status = 0
                            obj_old_booking.save()

                    if start_date_year == end_date_year:
                        obj_user_quota = UserQuota.objects.filter(user=user, property_id=property_id,
                                                                  year=start_date_year)

                        if start_season_id != end_season_id:
                            try:
                                userquota_start_season = obj_user_quota.get(season_id=start_season_id)
                                userquota_end_season = obj_user_quota.get(season_id=end_season_id)
                                if booking_details:
                                    start_season_days_count = booking_details.get("start_season_days_count")
                                    end_season_days_count = booking_details.get("end_season_days_count")

                                    if (
                                            end_season_days_count == 0 and userquota_start_season.available_nights >= start_season_days_count) or (
                                            end_season_days_count > 0 and userquota_start_season.available_nights >= start_season_days_count and userquota_end_season.available_nights >= end_season_days_count):

                                        if end_season_days_count == 0:
                                            pass
                                        elif end_season_days_count > 0:
                                            userquota_end_season.available_nights = userquota_end_season.available_nights - end_season_days_count

                                        userquota_start_season.available_nights = userquota_start_season.available_nights - start_season_days_count

                                        if start_season_days_count > end_season_days_count:
                                            userquota_start_season.available_stays = userquota_start_season.available_stays - 1

                                        elif start_season_days_count < end_season_days_count:
                                            userquota_end_season.available_stays = userquota_end_season.available_stays - 1

                                        elif start_season_days_count == end_season_days_count:

                                            if start_season_id.position < end_season_id.position:
                                                userquota_start_season.available_stays = userquota_start_season.available_stays - 1
                                            elif start_season_id.position > end_season_id.position:
                                                userquota_end_season.available_stays = userquota_end_season.available_stays - 1

                                        obj_booking.booking_status = booking_status
                                        obj_booking.booking_reason = booking_reason
                                        if lock_code:
                                            obj_booking.lock_code = lock_code
                                            obj_booking.lock_expires_at = lock_expires_at
                                            obj_booking.lock_code_status = 2

                                        userquota_start_season.save()
                                        userquota_end_season.save()
                                        obj_booking.save()

                                        # if old_booking_id != None and is_swap_booking == False:
                                        if old_booking_id != None and is_swap_booking == False:

                                            obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                            old_start_date = obj_old_booking.start_date
                                            old_end_date = obj_old_booking.end_date

                                            email_old_start_date = old_start_date.date()
                                            email_old_end_date = old_start_date.date()

                                            # Format the date as "Dec 24th, 2024"
                                            formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                            formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                            # Add "th", "st", "nd", "rd" suffix to the day
                                            formatted_old_start_date = formatted_old_start_date.replace(
                                                str(email_old_start_date.day),
                                                f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                            )
                                            formatted_old_end_date = formatted_old_end_date.replace(
                                                str(email_old_end_date.day),
                                                f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                            )

                                            data = {
                                                'email': user.primary_email,
                                                'property_address': property_id.address_line_1,
                                                'dates': f"{formatted_start_date} to {formatted_end_date}",
                                                'username': profileobj.first_name,
                                                'property': property_id.title,
                                                'admin_name': "Partment Admin",
                                                'lock_code': lock_code,
                                                'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                            }
                                            en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                          'Edit Booking Approved', data)
                                            en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                          'Booking request approved admin', data)

                                        elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data = data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)
                                        else:
                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)

                                        return Response(util.success(self, "Booking Approved"))
                                    else:
                                        return Response(
                                            util.error(self, "requested nights or stays are not available "))
                                else:
                                    return Response(util.error(self, "booking details is empty"))
                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))

                        else:
                            try:
                                userquota_start_season = obj_user_quota.get(season_id=start_season_id)
                                if booking_details:
                                    season_days_count = booking_details.get("total_day_count")

                                    if userquota_start_season.available_nights >= season_days_count and userquota_start_season.available_stays > 0:
                                        userquota_start_season.available_nights = userquota_start_season.available_nights - season_days_count
                                        userquota_start_season.available_stays = userquota_start_season.available_stays - 1
                                        obj_booking.booking_status = booking_status
                                        obj_booking.booking_reason = booking_reason
                                        if lock_code:
                                            obj_booking.lock_code = lock_code
                                            obj_booking.lock_expires_at = lock_expires_at
                                            obj_booking.lock_code_status = 2
                                        userquota_start_season.save()
                                        obj_booking.save()

                                        if old_booking_id != None and is_swap_booking == False:

                                            obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                            old_start_date = obj_old_booking.start_date
                                            old_end_date = obj_old_booking.end_date

                                            email_old_start_date = old_start_date.date()
                                            email_old_end_date = old_start_date.date()

                                            # Format the date as "Dec 24th, 2024"
                                            formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                            formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                            # Add "th", "st", "nd", "rd" suffix to the day
                                            formatted_old_start_date = formatted_old_start_date.replace(
                                                str(email_old_start_date.day),
                                                f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                            )
                                            formatted_old_end_date = formatted_old_end_date.replace(
                                                str(email_old_end_date.day),
                                                f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                            )

                                            data = {
                                                'email': user.primary_email,
                                                'property_address': property_id.address_line_1,
                                                'dates': f"{formatted_start_date} to {formatted_end_date}",
                                                'username': profileobj.first_name,
                                                'property': property_id.title,
                                                'admin_name': "Partment Admin",
                                                'lock_code': lock_code,
                                                'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                            }
                                            en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                          'Edit Booking Approved', data)
                                            en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                          'Booking request approved admin', data)

                                        elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data=data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)

                                        else:
                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)

                                        return Response(util.success(self, "Booking Approved"))
                                    else:
                                        return Response(
                                            util.error(self, "requested nights or stays are not available "))
                                else:
                                    return Response(util.error(self, "booking details is empty"))
                            except:
                                return Response(util.error(self, "season not same and userquota is empty"))

                    else:

                        # start and end year comparisons for user quota 
                        obj_user_quota_start_year = UserQuota.objects.filter(user=user,
                                                                             property_id=property_id,
                                                                             year=start_date_year)
                        obj_user_quota_end_year = UserQuota.objects.filter(user=user,
                                                                           property_id=property_id, year=end_date_year)

                        if start_season_id != end_season_id and end_year_start_season_id != end_year_end_season_id:

                            try:
                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)
                                userquota_end_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_end_season_id)

                                if booking_details:
                                    start_season_days_count_start_year = booking_details.get(
                                        "start_season_days_count_start_year")
                                    end_season_days_count_start_year = booking_details.get(
                                        "end_season_days_count_start_year")
                                    start_season_days_count_end_year = booking_details.get(
                                        "start_season_days_count_end_year")
                                    end_season_days_count_end_year = booking_details.get(
                                        "end_season_days_count_end_year")
                                else:
                                    return Response(util.error(self, "booking details is empty"))

                                if (
                                        end_season_days_count_end_year == 0 and userquota_start_season_end_year.available_nights >= start_season_days_count_end_year and userquota_start_season_start_year.available_nights >= start_season_days_count_start_year and userquota_end_season_start_year.available_nights >= end_season_days_count_start_year) or (
                                        end_season_days_count_end_year > 0 and userquota_start_season_end_year.available_nights >= start_season_days_count_end_year and userquota_end_season_end_year.available_nights >= end_season_days_count_end_year and userquota_start_season_start_year.available_nights >= start_season_days_count_start_year and userquota_end_season_start_year.available_nights >= end_season_days_count_start_year):

                                    if end_season_days_count_end_year == 0:
                                        pass
                                    elif end_season_days_count_end_year > 0:
                                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year
                                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - start_season_days_count_start_year
                                    userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights - end_season_days_count_start_year

                                    if start_season_days_count_start_year > end_season_days_count_start_year:
                                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                                    elif start_season_days_count_start_year < end_season_days_count_start_year:
                                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                                    elif start_season_days_count_start_year == end_season_days_count_start_year:

                                        if start_season_id.position < end_season_id.position:
                                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                                        elif start_season_id.position > end_season_id.position:
                                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                                    if start_season_days_count_end_year > end_season_days_count_end_year:
                                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                                    elif start_season_days_count_end_year == end_season_days_count_end_year:

                                        if end_year_start_season_id.position < end_year_end_season_id.position:
                                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                                        elif end_year_start_season_id.position > end_year_end_season_id.position:
                                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                                    obj_booking.booking_status = booking_status
                                    if lock_code:
                                        obj_booking.lock_code = lock_code
                                        obj_booking.lock_expires_at = lock_expires_at
                                        obj_booking.lock_code_status = 2

                                    if old_booking_id != None and is_swap_booking == False:

                                        obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                        old_start_date = obj_old_booking.start_date
                                        old_end_date = obj_old_booking.end_date

                                        email_old_start_date = old_start_date.date()
                                        email_old_end_date = old_start_date.date()

                                        # Format the date as "Dec 24th, 2024"
                                        formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                        formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                        # Add "th", "st", "nd", "rd" suffix to the day
                                        formatted_old_start_date = formatted_old_start_date.replace(
                                            str(email_old_start_date.day),
                                            f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                        )
                                        formatted_old_end_date = formatted_old_end_date.replace(
                                            str(email_old_end_date.day),
                                            f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                        )

                                        data = {
                                            'email': user.primary_email,
                                            'property_address': property_id.address_line_1,
                                            'dates': f"{formatted_start_date} to {formatted_end_date}",
                                            'username': profileobj.first_name,
                                            'property': property_id.title,
                                            'admin_name': "Partment Admin",
                                            'lock_code': lock_code,
                                            'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                        }
                                        en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                      'Edit Booking Approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                      'Booking request approved admin', data)
                                    
                                    elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data=data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)
                                    else:
                                        en.send_email(user.primary_email, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Holiday Booking approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Booking request approved admin', data)

                                    userquota_start_season_start_year.save()
                                    userquota_end_season_start_year.save()
                                    userquota_start_season_end_year.save()
                                    userquota_end_season_end_year.save()
                                    obj_booking.save()

                                    return Response(util.success(self, "Booking Approved"))
                                else:
                                    return Response(util.error(self, " requested nights or stays are not available "))

                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))

                        elif start_season_id != end_season_id and end_year_start_season_id == end_year_end_season_id:
                            try:
                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)

                                if booking_details:
                                    start_season_days_count_start_year = booking_details.get(
                                        "start_season_days_count_start_year")
                                    end_season_days_count_start_year = booking_details.get(
                                        "end_season_days_count_start_year")
                                    total_day_count_end_year = booking_details.get("total_day_count_end_year")
                                else:
                                    return Response(util.error(self, "booking details is empty"))

                                if (
                                        total_day_count_end_year == 0 and userquota_start_season_start_year.available_nights >= start_season_days_count_start_year and userquota_end_season_start_year.available_nights >= end_season_days_count_start_year) or (
                                        total_day_count_end_year > 0 and userquota_start_season_end_year.available_nights >= total_day_count_end_year and userquota_start_season_start_year.available_nights >= start_season_days_count_start_year and userquota_end_season_start_year.available_nights >= end_season_days_count_start_year):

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

                                        if start_season_id.position < end_season_id.position:
                                            userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                                        elif start_season_id.position > end_season_id.position:
                                            userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays - 1

                                    obj_booking.booking_status = booking_status
                                    if lock_code:
                                        obj_booking.lock_code = lock_code
                                        obj_booking.lock_expires_at = lock_expires_at
                                        obj_booking.lock_code_status = 2

                                    if old_booking_id != None and is_swap_booking == False:

                                        obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                        old_start_date = obj_old_booking.start_date
                                        old_end_date = obj_old_booking.end_date

                                        email_old_start_date = old_start_date.date()
                                        email_old_end_date = old_start_date.date()

                                        # Format the date as "Dec 24th, 2024"
                                        formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                        formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                        # Add "th", "st", "nd", "rd" suffix to the day
                                        formatted_old_start_date = formatted_old_start_date.replace(
                                            str(email_old_start_date.day),
                                            f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                        )
                                        formatted_old_end_date = formatted_old_end_date.replace(
                                            str(email_old_end_date.day),
                                            f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                        )

                                        data = {
                                            'email': user.primary_email,
                                            'property_address': property_id.address_line_1,
                                            'dates': f"{formatted_start_date} to {formatted_end_date}",
                                            'username': profileobj.first_name,
                                            'property': property_id.title,
                                            'admin_name': "Partment Admin",
                                            'lock_code': lock_code,
                                            'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                        }
                                        en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                      'Edit Booking Approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                      'Booking request approved admin', data)
                                        
                                    elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data=data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)
                                    else:
                                        en.send_email(user.primary_email, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Holiday Booking approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Booking request approved admin', data)

                                    userquota_start_season_start_year.save()
                                    userquota_end_season_start_year.save()
                                    userquota_start_season_end_year.save()
                                    obj_booking.save()

                                    return Response(util.success(self, "Booking Approved"))
                                else:
                                    return Response(util.error(self, "requested nights or stays are not available "))
                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))

                        elif start_season_id == end_season_id and end_year_start_season_id == end_year_end_season_id:

                            try:
                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)

                                if booking_details:
                                    total_day_count_start_year = booking_details.get("total_day_count_start_year")
                                    total_day_count_end_year = booking_details.get("total_day_count_end_year")
                                else:
                                    return Response(util.error(self, "booking details is empty"))

                                if (
                                        total_day_count_end_year == 0 and userquota_start_season_start_year.available_nights >= total_day_count_start_year) or (
                                        total_day_count_end_year > 0 and userquota_start_season_end_year.available_nights >= total_day_count_end_year and userquota_start_season_start_year.available_nights >= total_day_count_start_year):

                                    if total_day_count_end_year == 0:
                                        pass
                                    elif total_day_count_end_year > 0:
                                        userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - total_day_count_end_year
                                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                                    obj_booking.booking_status = booking_status
                                    if lock_code:
                                        obj_booking.lock_code = lock_code
                                        obj_booking.lock_expires_at = lock_expires_at
                                        obj_booking.lock_code_status = 2

                                    userquota_start_season_start_year.save()
                                    userquota_start_season_end_year.save()
                                    obj_booking.save()

                                    if old_booking_id != None and is_swap_booking == False:

                                        obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                        old_start_date = obj_old_booking.start_date
                                        old_end_date = obj_old_booking.end_date

                                        email_old_start_date = old_start_date.date()
                                        email_old_end_date = old_start_date.date()

                                        # Format the date as "Dec 24th, 2024"
                                        formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                        formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                        # Add "th", "st", "nd", "rd" suffix to the day
                                        formatted_old_start_date = formatted_old_start_date.replace(
                                            str(email_old_start_date.day),
                                            f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                        )
                                        formatted_old_end_date = formatted_old_end_date.replace(
                                            str(email_old_end_date.day),
                                            f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                        )

                                        data = {
                                            'email': user.primary_email,
                                            'property_address': property_id.address_line_1,
                                            'dates': f"{formatted_start_date} to {formatted_end_date}",
                                            'username': profileobj.first_name,
                                            'property': property_id.title,
                                            'admin_name': "Partment Admin",
                                            'lock_code': lock_code,
                                            'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                        }
                                        en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                      'Edit Booking Approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                      'Booking request approved admin', data)
                                    elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data=data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)
                                    else:
                                        en.send_email(user.primary_email, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Holiday Booking approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Booking request approved admin', data)

                                    userquota_start_season_start_year.save()
                                    userquota_start_season_end_year.save()
                                    obj_booking.save()

                                    return Response(util.success(self, "Booking Approved"))
                                else:
                                    return Response(util.error(self, "requested nights or stays are not available "))

                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))

                        elif start_season_id == end_season_id and end_year_start_season_id != end_year_end_season_id:

                            try:
                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)
                                userquota_end_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_end_season_id)

                                if booking_details:
                                    total_day_count_start_year = booking_details.get("total_day_count_start_year")
                                    start_season_days_count_end_year = booking_details.get(
                                        "start_season_days_count_end_year")
                                    end_season_days_count_end_year = booking_details.get(
                                        "end_season_days_count_end_year")
                                else:
                                    return Response(util.error(self, "booking details is empty"))

                                if (
                                        end_season_days_count_end_year == 0 and userquota_start_season_end_year.available_nights >= start_season_days_count_end_year and userquota_start_season_start_year.available_nights >= total_day_count_start_year) or (
                                        end_season_days_count_end_year > 0 and userquota_start_season_end_year.available_nights >= start_season_days_count_end_year and userquota_end_season_end_year.available_nights >= end_season_days_count_end_year and userquota_start_season_start_year.available_nights >= total_day_count_start_year):

                                    if end_season_days_count_end_year == 0:
                                        pass
                                    elif end_season_days_count_end_year > 0:
                                        userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights - end_season_days_count_end_year

                                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights - start_season_days_count_end_year

                                    userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights - total_day_count_start_year
                                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays - 1

                                    if start_season_days_count_end_year > end_season_days_count_end_year:
                                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                                    elif start_season_days_count_end_year < end_season_days_count_end_year:
                                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                                    elif start_season_days_count_end_year == end_season_days_count_end_year:

                                        if end_year_start_season_id.position < end_year_end_season_id.position:
                                            userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays - 1

                                        elif end_year_start_season_id.position > end_year_end_season_id.position:
                                            userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays - 1

                                    obj_booking.booking_status = booking_status
                                    if lock_code:
                                        obj_booking.lock_code = lock_code
                                        obj_booking.lock_expires_at = lock_expires_at
                                        obj_booking.lock_code_status = 2

                                    userquota_start_season_start_year.save()
                                    userquota_start_season_end_year.save()
                                    userquota_end_season_end_year.save()
                                    obj_booking.save()

                                    if old_booking_id != None and is_swap_booking == False:

                                        obj_old_booking = Booking.objects.get(id=old_booking_id.id)

                                        old_start_date = obj_old_booking.start_date
                                        old_end_date = obj_old_booking.end_date

                                        email_old_start_date = old_start_date.date()
                                        email_old_end_date = old_start_date.date()

                                        # Format the date as "Dec 24th, 2024"
                                        formatted_old_start_date = email_old_start_date.strftime("%b %d, %Y")
                                        formatted_old_end_date = email_old_end_date.strftime("%b %d, %Y")
                                        # Add "th", "st", "nd", "rd" suffix to the day
                                        formatted_old_start_date = formatted_old_start_date.replace(
                                            str(email_old_start_date.day),
                                            f"{email_old_start_date.day}{'th' if 11 <= email_old_start_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_start_date.day % 10, 'th')}"
                                        )
                                        formatted_old_end_date = formatted_old_end_date.replace(
                                            str(email_old_end_date.day),
                                            f"{email_old_end_date.day}{'th' if 11 <= email_old_end_date.day <= 31 else {1: 'st', 2: 'nd', 3: 'rd'}.get(email_old_end_date.day % 10, 'th')}"
                                        )

                                        data = {
                                            'email': user.primary_email,
                                            'property_address': property_id.address_line_1,
                                            'dates': f"{formatted_start_date} to {formatted_end_date}",
                                            'username': profileobj.first_name,
                                            'property': property_id.title,
                                            'admin_name': "Partment Admin",
                                            'lock_code': lock_code,
                                            'editdates': f"{formatted_old_start_date} to {email_old_end_date}",
                                        }
                                        en.send_email(user.primary_email, 'Edit Booking Request Confirmed', '',
                                                      'Edit Booking Approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, 'Edit Booking Request Confirmed', '',
                                                      'Booking request approved admin', data)
                                    
                                    elif family_member is not None:

                                            en.send_email(family_member.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data=data1)

                                            en.send_email(user.primary_email,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Holiday Booking approved', data)
                                            en.send_email(settings.ADMIN_EMAIL,
                                                          f'Booking Confirmed at {property_id.title}', '',
                                                          'Booking request approved admin', data)
                                    else:
                                        en.send_email(user.primary_email, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Holiday Booking approved', data)
                                        en.send_email(settings.ADMIN_EMAIL, f'Booking Confirmed at {property_id.title}',
                                                      '', 'Booking request approved admin', data)

                                    return Response(util.success(self, "Booking Approved"))

                                else:
                                    return Response(util.error(self, " requested nights or stays are not available "))

                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))

                elif int(booking_status) == 0:

                    obj_booking.booking_status = 0
                    obj_booking.save()
                    if family_member is not None:                        
                        en.send_email(family_member.primary_email, 'Holiday booking Denied', '', 'Holiday Booking reject', data=data1)
                                            
                    en.send_email(user.primary_email, 'Holiday booking Denied', '', 'Holiday Booking reject', data)
                    en.send_email(settings.ADMIN_EMAIL, 'Holiday booking Denied', '', 'Holiday Booking reject', data)
                    return Response(util.success(self, "booking rejected."))

                elif int(booking_status) == 4:

                    user_auth_id = obj_booking.user_auth_id
                    property_id = obj_booking.property_id
                    start_date_year = obj_booking.start_date.year
                    end_date_year = obj_booking.end_date.year
                    start_season_id = obj_booking.start_season
                    end_season_id = obj_booking.end_season
                    end_year_start_season_id = obj_booking.end_year_start_season
                    end_year_end_season_id = obj_booking.end_year_end_season
                    booking_details = obj_booking.booking_details
                    start_date = obj_booking.start_date
                    end_date = obj_booking.end_date

                    if start_date_year == end_date_year:
                        obj_user_quota = UserQuota.objects.filter(user=user, property_id=property_id,
                                                                  year=start_date_year)

                        if start_season_id != end_season_id:
                            try:
                                userquota_start_season = obj_user_quota.get(season_id=start_season_id)
                                userquota_end_season = obj_user_quota.get(season_id=end_season_id)

                                start_season_days_count = booking_details.get("start_season_days_count")
                                end_season_days_count = booking_details.get("end_season_days_count")

                                if end_season_days_count == 0:
                                    pass
                                elif end_season_days_count > 0:
                                    userquota_end_season.available_nights = userquota_end_season.available_nights + end_season_days_count

                                userquota_start_season.available_nights = userquota_start_season.available_nights + start_season_days_count

                                if start_season_days_count > end_season_days_count:
                                    userquota_start_season.available_stays = userquota_start_season.available_stays + 1
                                elif start_season_days_count < end_season_days_count:
                                    userquota_end_season.available_stays = userquota_end_season.available_stays + 1
                                elif start_season_days_count == end_season_days_count:
                                    if start_season_id.position < end_season_id.position:
                                        userquota_start_season.available_stays = userquota_start_season.available_stays + 1
                                    elif start_season_id.position > end_season_id.position:
                                        userquota_end_season.available_stays = userquota_end_season.available_stays + 1

                                obj_booking.booking_status = 4
                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season.save()
                                userquota_end_season.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))

                            except:
                                return Response(util.error(self, "season are same and userquota is empty"))
                        else:
                            try:
                                userquota_start_season = obj_user_quota.get(season_id=start_season_id)
                                total_day_count = booking_details.get("total_day_count")

                                userquota_start_season.available_nights = userquota_start_season.available_nights + total_day_count
                                userquota_start_season.available_stays = userquota_start_season.available_stays + 1
                                obj_booking.booking_status = 4

                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))
                            except:
                                return Response(util.error(self, "season not same and userquota is empty"))

                    else:

                        obj_user_quota_start_year = UserQuota.objects.filter(user=user,
                                                                             property_id=property_id,
                                                                             year=start_date_year)
                        obj_user_quota_end_year = UserQuota.objects.filter(user=user,
                                                                           property_id=property_id, year=end_date_year)

                        if start_season_id != end_season_id and end_year_start_season_id != end_year_end_season_id:
                            try:

                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)
                                userquota_end_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_end_season_id)

                                start_season_days_count_start_year = booking_details.get(
                                    "start_season_days_count_start_year")
                                end_season_days_count_start_year = booking_details.get(
                                    "end_season_days_count_start_year")
                                start_season_days_count_end_year = booking_details.get(
                                    "start_season_days_count_end_year")
                                end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                                if end_season_days_count_end_year == 0:
                                    pass
                                elif end_season_days_count_end_year > 0:
                                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year
                                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year

                                if start_season_days_count_start_year > end_season_days_count_start_year:
                                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                elif start_season_days_count_start_year > end_season_days_count_start_year:
                                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                elif start_season_days_count_start_year > end_season_days_count_start_year:
                                    if start_season_id.position < end_season_id.position:
                                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                    elif start_season_id.position > end_season_id.position:
                                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                if start_season_days_count_end_year > end_season_days_count_end_year:
                                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                elif start_season_days_count_end_year > end_season_days_count_end_year:
                                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                elif start_season_days_count_end_year > end_season_days_count_end_year:
                                    if end_year_start_season_id.position < end_year_end_season_id.position:
                                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                    elif end_year_start_season_id.position > end_year_end_season_id.position:
                                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                obj_booking.booking_status = 4
                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season_start_year.save()
                                userquota_end_season_start_year.save()
                                userquota_start_season_end_year.save()
                                userquota_end_season_end_year.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))

                            except:
                                return Response(util.error(self, "Userquota is empty"))

                        elif start_season_id != end_season_id and end_year_start_season_id == end_year_end_season_id:

                            try:

                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_end_season_start_year = obj_user_quota_start_year.get(season_id=end_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)

                                start_season_days_count_start_year = booking_details.get(
                                    "start_season_days_count_start_year")
                                end_season_days_count_start_year = booking_details.get(
                                    "end_season_days_count_start_year")
                                total_day_count_end_year = booking_details.get("total_day_count_end_year")

                                if total_day_count_end_year == 0:
                                    pass
                                elif total_day_count_end_year > 0:

                                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + start_season_days_count_start_year
                                userquota_end_season_start_year.available_nights = userquota_end_season_start_year.available_nights + end_season_days_count_start_year

                                if start_season_days_count_start_year > end_season_days_count_start_year:
                                    userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                elif start_season_days_count_start_year > end_season_days_count_start_year:
                                    userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                elif start_season_days_count_start_year > end_season_days_count_start_year:
                                    if start_season_id.position < end_season_id.position:
                                        userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                    elif start_season_id.position > end_season_id.position:
                                        userquota_end_season_start_year.available_stays = userquota_end_season_start_year.available_stays + 1

                                obj_booking.booking_status = 4
                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season_start_year.save()
                                userquota_end_season_start_year.save()
                                userquota_start_season_end_year.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))

                            except:
                                return Response(util.error(self, "Userquota is empty"))

                        elif start_season_id == end_season_id and end_year_start_season_id == end_year_end_season_id:

                            try:
                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)

                                total_day_count_start_year = booking_details.get("total_day_count_start_year")
                                total_day_count_end_year = booking_details.get("total_day_count_end_year")

                                if total_day_count_end_year == 0:
                                    pass
                                elif total_day_count_end_year > 0:
                                    userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + total_day_count_end_year
                                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                obj_booking.booking_status = 4
                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season_start_year.save()
                                userquota_start_season_end_year.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))

                            except:
                                return Response(util.error(self, "Userquota is empty"))

                        elif start_season_id == end_season_id and end_year_start_season_id != end_year_end_season_id:

                            try:

                                userquota_start_season_start_year = obj_user_quota_start_year.get(
                                    season_id=start_season_id)
                                userquota_start_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_start_season_id)
                                userquota_end_season_end_year = obj_user_quota_end_year.get(
                                    season_id=end_year_end_season_id)

                                total_day_count_start_year = booking_details.get("total_day_count_start_year")
                                start_season_days_count_end_year = booking_details.get(
                                    "start_season_days_count_end_year")
                                end_season_days_count_end_year = booking_details.get("end_season_days_count_end_year")

                                if end_season_days_count_end_year == 0:
                                    pass
                                elif end_season_days_count_end_year > 0:
                                    userquota_end_season_end_year.available_nights = userquota_end_season_end_year.available_nights + end_season_days_count_end_year

                                userquota_start_season_end_year.available_nights = userquota_start_season_end_year.available_nights + start_season_days_count_end_year

                                userquota_start_season_start_year.available_nights = userquota_start_season_start_year.available_nights + total_day_count_start_year
                                userquota_start_season_start_year.available_stays = userquota_start_season_start_year.available_stays + 1

                                if start_season_days_count_end_year > end_season_days_count_end_year:
                                    userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                elif start_season_days_count_end_year > end_season_days_count_end_year:
                                    userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                elif start_season_days_count_end_year > end_season_days_count_end_year:
                                    if end_year_start_season_id.position < end_year_end_season_id.position:
                                        userquota_start_season_end_year.available_stays = userquota_start_season_end_year.available_stays + 1

                                    elif end_year_start_season_id.position > end_year_end_season_id.position:
                                        userquota_end_season_end_year.available_stays = userquota_end_season_end_year.available_stays + 1

                                obj_booking.booking_status = 4
                                en.send_email(user_auth_id.email, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                              'Cancel request approved', data)
                                userquota_start_season_start_year.save()
                                userquota_start_season_end_year.save()
                                userquota_end_season_end_year.save()
                                obj_booking.save()
                                return Response(util.success(self, "Cancel Request for booking approved."))

                            except:
                                return Response(util.error(self, "Userquota is empty"))

                elif int(booking_status) == 5:
                    obj_booking.booking_status = 5
                    obj_booking.save()
                    en.send_email(user_auth_id.email, 'Holiday Cancellation Denied', '', 'Cancel request reject', data)
                    en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Denied', '', 'Cancel request reject',
                                  data)
                    return Response(util.success(self, "Cancel Request for booking rejected."))

                else:
                    return Response(util.error(self, "Status Not Enter!"))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong !", str(e)))

    # eligible for edit a booking
    def post(self, request, format=None):
        try:
            data = request.data.copy()
            serializer = BookingEditSerializer(data=data)
            if serializer.is_valid():
                validated_data = serializer.validated_data
                data = serializer.data
                # return Response(validated_data, status=200)
            else:
                errors = serializer.errors
                return Response({'status': 'failed', 'code': 400, 'errmsg': errors}, status=400)
        except Exception as e:
            return Response({'status': 'failed', 'code': 400, 'errmsg': str(e)}, status=400)

        # IF values in request-payload are valid then....
        if validated_data:
            obj_booking = Booking.objects.select_related('property_id', 'user_auth_id').get(id=data['booking_id'])

            is_short_booking = obj_booking.is_short_booking
            old_star_nights = obj_booking.star_nights
            user_auth_id = obj_booking.user_auth_id.id
            property_id = obj_booking.property_id.id

            purchase_request = (PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id')
                    .get(property_id=obj_booking.property_id, user_auth_id=obj_booking.user_auth_id,
                    purchase_status=2, is_booking_allow=True, is_active_co_owner=True))

            obj_property = purchase_request.property_id
            obj_user = User.objects.get(user_id=user_auth_id)
            booking_rule = purchase_request.booking_rules
            property_holiday = purchase_request.property_id.propertyholidayrule

            # Find HolidayPlans for the given date range
            overlapping_holiday_plans = HolidayPlan.objects.filter(
                Q(city_id=property_holiday.city_id, holiday_start_date__lte=validated_data['new_booking_last_date'],
                  holiday_end_date__gte=validated_data['new_booking_start_date']) |
                Q(city_id=property_holiday.city_id, is_start_night=True,
                  holiday_start_date__lte=validated_data['new_booking_last_date'],
                  holiday_end_date__gte=validated_data['new_booking_start_date'])
            ).distinct()

            context = {
                "start_date": validated_data['new_booking_start_date'].date(),
                "end_date": validated_data['new_booking_last_date'].date(),
                "booking_id": validated_data['booking_id']
            }

            if data['is_same_year']:

                star_night_count = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, validated_data['new_booking_start_date'], validated_data['new_booking_last_date']
                )

                result, message = BookingEditService.booking_switch_condition(old_star_nights, star_night_count)
                if not result:
                    return Response(util.error(self, message))

                #  start date season and end date season
                start_season_id, start_season_position, end_season_id, end_season_position = BookingEligibleService.get_season_info(
                    overlapping_holiday_plans, validated_data['new_booking_start_date'], validated_data['new_booking_last_date']
                )

                if not start_season_id  or not end_season_id :
                    raise Exception('Season not define for given dates.')

                # start season and end season day count
                start_season_days_count, end_season_days_count, total_day_count = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, start_season_id, end_season_id, validated_data['new_booking_start_date'],
                    validated_data['new_booking_last_date']
                )

                BookingEligibleService.pending_previous_booking_quota_deduction(user_auth_id , property_id )
                # if obj_booking.booking_status == 2 or obj_booking.booking_status == 5:
                BookingEditService.previous_booking_quota_add(booking_id = validated_data['booking_id'])

                  # user quota of start season and end season
                user_quota_start_season, user_quota_end_season = BookingEligibleService.get_user_quota(
                    obj_user, obj_property, validated_data['new_booking_start_date'].year, start_season_id, end_season_id
                )

                if not (user_quota_start_season or user_quota_end_season):
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                    raise Exception("User quota start season and user quota end season is not define.")

                if start_season_id != end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_same_year_condition_1(
                            start_season_days_count, end_season_days_count, start_season_position,
                            end_season_position, user_quota_start_season, user_quota_end_season)

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

                else:
                    try:
                        if total_day_count <= user_quota_start_season.available_nights and user_quota_start_season.available_stays > 0:
                            pass
                        else:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(util.error(self, "Sorry! you do not have enough nights left to make this booking."))
                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

                if booking_rule.is_short_booking_available:
                    difference_day, booking_star_night_count, booking_normal_night_count, number_of_star_night_booking, \
                        number_of_normal_booking = BookingEligibleService.check_booking_rules(
                        booking_rule, validated_data['new_booking_start_date'], user_auth_id,
                        property_id, purchase_request
                    )


                    if not is_short_booking and (old_star_nights == 0 or old_star_nights is None ):
                        booking_normal_night_count -= 1
                    elif old_star_nights != 0 or old_star_nights is None:
                        booking_star_night_count -= 1

                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])

                    is_success, message = BookingEligibleService.check_normal_booking_rules(
                        booking_rule, difference_day, context, booking_star_night_count,
                        number_of_star_night_booking, star_night_count, booking_normal_night_count,
                        number_of_normal_booking
                    )

                    if is_success:
                        return Response(util.success(self, context))
                    else:
                        return Response(util.error(self, message))
                else:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                    return Response(util.error(self, "Short booking is not allowed"))

            else:

                # Calculate the last date of the last month for start_date_year
                last_date_of_start_year = "31-12-" + str(validated_data['new_booking_start_date'].year)
                last_date_start_year = datetime.strptime(last_date_of_start_year, '%d-%m-%Y').replace(hour=15, minute=0, second=0)

                # Calculate the first date of the first month for end_date_year
                first_date_of_end_year = "01-01-" + str(validated_data['new_booking_last_date'].year)
                first_date_end_year = datetime.strptime(first_date_of_end_year, '%d-%m-%Y').replace(hour=11, minute=0,second=0)

                # star night of start year
                star_night_count_start_year = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, validated_data['new_booking_start_date'], last_date_start_year
                )

                star_night_count_start_year = BookingEligibleService.calculate_star_night_count_cross_year(
                    overlapping_holiday_plans, validated_data['new_booking_start_date'], last_date_start_year,
                    star_night_count_start_year)

                # star night of end year
                star_night_count_end_year = BookingEligibleService.calculate_star_night_count(
                    overlapping_holiday_plans, first_date_end_year, validated_data['new_booking_last_date'])

                result, message = BookingEditService.booking_switch_condition(old_star_nights, (star_night_count_start_year + star_night_count_end_year))

                if not result:
                    return Response(util.error(self, message))

                # season of start year
                start_season_id, start_season_position, end_season_id, end_season_position = BookingEligibleService.get_season_info(
                    overlapping_holiday_plans, validated_data['new_booking_start_date'], last_date_start_year
                )

                # season of end year
                end_year_start_season_id, end_year_start_season_position, end_year_end_season_id, \
                    end_year_end_season_position = BookingEligibleService.get_season_info(
                    overlapping_holiday_plans, first_date_end_year, validated_data['new_booking_last_date']
                )

                if not start_season_id or not end_season_id or not end_year_start_season_id or not end_year_end_season_id :
                    raise Exception('Season not define for given dates.')

                # season_days_count of start year
                start_season_days_count_start_year, end_season_days_count_start_year, \
                    total_day_count_start_year = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, start_season_id, end_season_id, validated_data['new_booking_start_date'],
                    last_date_start_year
                )

                if start_season_id == end_season_id:
                    total_day_count_start_year = +1
                else:
                    end_season_days_count_start_year = +1

                # season_days_count of end year
                start_season_days_count_end_year, end_season_days_count_end_year, \
                    total_day_count_end_year = BookingEligibleService.calculate_season_days(
                    overlapping_holiday_plans, end_year_start_season_id, end_year_end_season_id,
                    first_date_end_year, validated_data['new_booking_last_date']
                )

                BookingEligibleService.pending_previous_booking_quota_deduction(user_auth_id, property_id)
                BookingEditService.previous_booking_quota_add(booking_id = validated_data['booking_id'])

                # user quota start year
                user_quota_start_season_start_year, user_quota_end_season_start_year = BookingEligibleService.get_user_quota(
                    obj_user, obj_property, validated_data['new_booking_start_date'].year, start_season_id, end_season_id
                )

                # user quota end year
                user_quota_start_season_end_year, user_quota_end_season_end_year = BookingEligibleService.get_user_quota(
                    obj_user, obj_property, validated_data['new_booking_last_date'].year, end_year_start_season_id,
                    end_year_end_season_id
                )

                if user_quota_start_season_start_year is None or user_quota_end_season_start_year is None or user_quota_start_season_end_year is None or user_quota_end_season_end_year is None:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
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
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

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
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

                elif start_season_id == end_season_id and end_year_start_season_id == end_year_end_season_id:
                    try:
                        is_success = BookingEligibleService.check_user_quota_deduction_cross_year_condition_3(
                            total_day_count_start_year, total_day_count_end_year, user_quota_start_season_start_year,
                            user_quota_start_season_end_year)

                        if not is_success:
                            BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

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
                            BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                            return Response(
                                util.error(self, "Sorry! you do not have enough nights left to make this booking."))

                    except Exception as e:
                        BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                        BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                        return Response(util.error(self, f"Something went wrong! Exception: {e}"))

                if booking_rule.is_short_booking_available:
                    difference_day, booking_star_night_count, booking_normal_night_count, number_of_star_night_booking, \
                    number_of_normal_booking = BookingEligibleService.check_booking_rules( booking_rule,
                        validated_data['new_booking_start_date'], user_auth_id,property_id, purchase_request
                    )

                    if not is_short_booking and (old_star_nights == 0 or old_star_nights is None ):
                        booking_normal_night_count -= 1
                    elif old_star_nights != 0 or old_star_nights is None:
                        booking_star_night_count -= 1

                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])

                    is_success, message = BookingEligibleService.check_normal_booking_rules(
                        booking_rule, difference_day, context, booking_star_night_count,
                        number_of_star_night_booking, (star_night_count_start_year + star_night_count_end_year),
                        booking_normal_night_count, number_of_normal_booking
                    )

                    if is_success:
                        return Response(util.success(self, context))
                    else:
                        return Response(util.error(self, message))
                else:
                    BookingEligibleService.pending_previous_booking_quota_add(user_auth_id, property_id)
                    BookingEditService.previous_booking_quota_deduction(booking_id = validated_data['booking_id'])
                    return Response(util.error(self, "Short booking is not allowed"))



    def get(self, request, format=None):
        try:
            property_id = request.GET.get('property_id')
            user_id = request.GET.get('user_id')
            if property_id != None and user_id != None:
                obj_property = Property.objects.get(id=property_id)
                obj_user_auth = User.objects.get(id=user_id)
                obj_property_purchase_lead = PropertyPurchaseLead.objects.filter(
                    user_auth_id=obj_user_auth, property_id=obj_property, purchase_status=2
                ).first()
                if obj_property_purchase_lead is not None:
                    purchase_lead_serializer = PropertyPurchaseLeadApprovedGetSerializer(
                        obj_property_purchase_lead).data
                    return Response(util.success(self, purchase_lead_serializer))
                else:
                    return Response(util.error(self, "Property purchase lead not found"))
            else:
                return Response(util.error(self, "property id and user id is required"))
        except Exception as e:
            return Response(util.error(self, str(e)))


class SpecificBookingCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            today = datetime.now().date()
            # thirty_days_from_now = today + timedelta(days=30)
            # obj_booking = Booking.objects.filter(start_date__gte=thirty_days_from_now,booking_status = 2)
            obj_booking = Booking.objects.filter(start_date__gte=today, booking_status=2)
            serializers_booking = BookingSerializer(obj_booking, many=True).data
            return Response(util.success(self, serializers_booking))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class FamilyMemberBookingStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            fm_booking_status = request.data.get('booking_status')

            try:
                obj_booking = Booking.objects.get(id=booking_id)
            except Booking.DoesNotExist:
                return Response(util.error(self, "Booking not found."))

            family_member_id = obj_booking.family_member
            obj_user = User.objects.get(user_id=obj_booking.user_auth_id.id)
            obj_property = obj_booking.property_id
            start_date = obj_booking.start_date
            end_date = obj_booking.end_date

            try:
                profileobj = UserProfileDetail.objects.get(user=family_member_id)
                profile_obj = UserProfileDetail.objects.get(user=obj_user)

            except UserProfileDetail.DoesNotExist:
                return Response(util.error(self, "Profile not found."))

            email_start_date = start_date.date()
            email_end_date = end_date.date()

            start_date = start_date.strftime("%Y-%m-%d")
            end_date = end_date.strftime("%Y-%m-%d")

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
                'email': family_member_id.primary_email,
                'dates': f"{formatted_start_date} to {formatted_end_date}",
                'username': profileobj.first_name,

            }

            if int(fm_booking_status) == 2:
                obj_booking.familymemberbooking_status = 2
                en.send_email(family_member_id.primary_email, 'Booking Request Accepted By Super Admin', '',
                              'family member booking request approved', data)
                data = {
                    'email': obj_user.primary_email,
                    'property_address': obj_property.address_line_1,
                    'dates': f"{formatted_start_date} to {formatted_end_date}",
                    'username': profile_obj.first_name,
                    'property': obj_property.title,
                    'admin_name': "Partment Admin",
                }
                en.send_email(settings.ADMIN_EMAIL, 'Holiday Booking Request', '', 'Holiday Booking request admin',
                              data)
                obj_booking.save()

            elif int(fm_booking_status) == 0:
                obj_booking.familymemberbooking_status = 0
                obj_booking.booking_status = 0
                en.send_email(family_member_id.primary_email, 'Booking Request Rejected By Super Admin', '',
                              'family member booking request rejected', data)
                obj_booking.save()

            return Response(util.success(self, 'Booking status updated successfully.'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong !", str(e)))
