from datetime import datetime, timedelta

from django.db.models import Q
from django.conf import settings
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import Booking
from apps.booking.models import HolidayPlan
from apps.booking.serializers import BookingSerializer
from apps.master import util
from apps.properties.models import Property, UserQuota
from apps.profiles.models import UserProfileDetail
from apps.notifications.compat import EmailNotificationCompat as EmailNotification
from django.contrib.auth import get_user_model

User = get_user_model()


class PropertyAvailableStatusView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            user_id = request.GET.get('user_id')
            if user_id:
                obj_user = User.objects.get(user_id=user_id)
                s_start_date = request.GET.get('start_date')
                s_end_date = request.GET.get('end_date')
                start_date = datetime.strptime(s_start_date, '%Y-%m-%d')
                end_date = datetime.strptime(s_end_date, '%Y-%m-%d')
                days = (end_date - start_date).days
                property_id = request.GET.get('property_id')
                if property_id:
                    obj_property = Property.objects.get(id=property_id)
                    property_city_id = obj_property.city_id
                    user_quota = UserQuota.objects.filter(
                        propertypurchaselead_id__property_id=property_id, propertypurchaselead_id__user=user_id
                    )
                    available_stays = user_quota.last().available_stays
                    available_nights = user_quota.last().available_nights
                    season_name = user_quota.last().season_id
                    holiday_plan = HolidayPlan.objects.get(
                        city_id=property_city_id, property_season_id__season_name=season_name
                    )

                    if available_stays > 0:
                        if start_date.date() >= holiday_plan.holiday_start_date and end_date.date() <= holiday_plan.holiday_end_date:
                            if available_nights > days:
                                if holiday_plan.is_start_night:
                                    return Response(util.success(self, "You can book upto 7 days only."))
                                else:
                                    return Response(util.success(self, "Dates are available according to your choice."))
                            else:
                                remaining_days = days - available_nights
                                return Response(util.success(self,
                                                             f"Only {remaining_days} days are left for {season_name} season!"))
                        else:
                            return Response(util.success(self, "Sorry!, No dates are available."))
                    else:
                        return Response(util.error(self, "Sorry!, No stays are available."))
                else:
                    return Response(util.error(self, "Something went wrong!"))
            else:
                return Response(util.error(self, "Something went wrong!"))

        except Exception as e:
            return Response(util.error(self, str(e)))


class MyBookingView(APIView):
    def get(self, request, format=None):
        try:
            user_id = request.GET.get('user_id')
            obj_all_bookings = Booking.objects.filter(user=user_id).order_by('-id')
            booking_serializer = BookingSerializer(obj_all_bookings, many=True).data
            return Response(util.success(self, booking_serializer))
        except Exception as e:
            return Response(util.error(self, str(e)))


class AllCancelledBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            all_cancelled_booking = Booking.objects.filter(booking_status__in=[3, 4, 5]).order_by('id').reverse()
            cancelled_booking_serializer = BookingSerializer(all_cancelled_booking, many=True).data
            return Response(util.success(self, cancelled_booking_serializer))
        except Exception as e:
            return Response(util.error(self, str(e)))


class CancelRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            user_id = request.GET.get('user_id')
            booking_id = request.GET.get('booking_id')
            if user_id:
                obj_user = User.objects.get(user_id=user_id)
                profileobj = UserProfileDetail.objects.get(user=obj_user)
                obj_booking = Booking.objects.get(id=booking_id, user=obj_user)
                booking_date = obj_booking.start_date
                booking_end_date = obj_booking.end_date
                days = (booking_date - timezone.now()).days

                email_start_date = booking_date.date()
                email_end_date = booking_end_date.date()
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
                    'property_address': obj_booking.property_id.address_line_1,
                    'dates': f"{formatted_start_date} to {formatted_end_date}",
                    'username': profileobj.first_name,
                    'property': obj_booking.property_id.title,
                    'admin_name': "Partment Admin",
                }

                if days > 30:

                    if obj_booking.booking_status == 1:
                        obj_booking.booking_status = 4
                        obj_booking.save()
                        en.send_email(obj_user.primary_email, 'Holiday Cancellation Confirmed', '', 'Cancel request approved',
                                      data)
                        en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Confirmed', '',
                                      'Cancel request approved', data)
                        return Response(util.success(self, "Cancel Request for booking approved."))

                    elif obj_booking.booking_status == 2:
                        obj_booking.booking_status = 3
                        obj_booking.save()

                        en.send_email(obj_user.primary_email, 'Holiday Cancellation Request', '', 'Cancel request', data)
                        en.send_email(settings.ADMIN_EMAIL, 'Holiday Cancellation Request', '', 'Cancel request', data)
                        return Response(util.success(self, "Your booking to cancel is send for approvel."))
                else:
                    return Response(util.error(self, "You can't cancel the booking less than 30 days."))
            else:
                return Response(util.error(self, "Not a valid user."))

        except Exception as e:
            return Response(util.error(self, str(e)))


class ChangeStatusCancelApproved(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                status = request.POST.get('status')
                obj_booking.booking_status = status
                obj_booking.save()
                return Response(util.success(self, "Status Changed."))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


# Access Code Re-generation Request  user
class UserRequestForCodeView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            booking_id = request.POST.get("booking_id")
            obj_booking = Booking.objects.get(id=booking_id)
            if obj_booking:
                obj_booking.lock_code_status = 1
                obj_booking.save()

                user = obj_booking.user
                profileobj = UserProfileDetail.objects.get(user=user)
                en = EmailNotification()
                property = obj_booking.property_id
                start_date = obj_booking.start_date
                end_date = obj_booking.end_date

                email_start_date = start_date.date()
                email_end_date = end_date.date()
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

                data = {
                    'user': profileobj.first_name,
                    'dates': f"{formatted_start_date} to {formatted_end_date}",
                    'property_address': property.address_line_1,
                    'admin_name': "Partment",
                    'property': property.title
                }

                en.send_email(user.email, 'Access Code Re-genertion Request', '', 'code regenration req', data)
                en.send_email(settings.ADMIN_EMAIL, 'Access Code Re-genertion Request', '', 'code regenration req',
                              data)
                return Response(util.success(self, "Your request for code is send."))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


# Access Code Re-generation Request Approved
class CouponCodeView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            booking_id = request.GET.get('booking_id')
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                lock_code = request.POST.get('lock_code')
                lock_expires = request.POST.get('lock_expires')

                booking_date = obj_booking.start_date
                booking_end_date = obj_booking.end_date
                obj_user = obj_booking.user
                obj_profile = UserProfileDetail.objects.get(user=obj_user)

                if lock_code and lock_expires:
                    obj_booking.lock_code = lock_code
                    obj_booking.lock_expires_at = lock_expires
                    obj_booking.lock_code_status = 2

                    email_start_date = booking_date.date()
                    email_end_date = booking_end_date.date()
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
                        'property_address': obj_booking.property_id.address_line_1,
                        'dates': f"{formatted_start_date} to {formatted_end_date}",
                        'username': obj_profile.first_name,
                        'property': obj_booking.property_id.title,
                        'code': lock_code,
                        'admin_name': "Partment Admin",
                    }

                    en.send_email(obj_user.primary_email, 'Access Code Re-generation Request Approved', '',
                                  'code regenration approved', data)
                    # en.send_email(settings.ADMIN_EMAIL, 'Cancel request approved', '', 'Cancel request approved', datas)

                    obj_booking.save()
                    return Response(util.success(self, "Booking updated!"))
                else:
                    return Response(util.error(self, "Please enter valid data."))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


# lock code time extension request from user
class LockCodeExtensionView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            booking_id = request.GET.get("booking_id")
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                data = request.data
                hours_to_extend = int(data.get('hours_to_extend'))
                obj_booking.request_extended_time = hours_to_extend
                obj_booking.request_extended_status = 1
                obj_booking.save()
                user = obj_booking.user
                profileobj = UserProfileDetail.objects.get(user=user)
                if obj_booking.lock_expires_at is None:
                    return Response(util.error(self, "Your lock code not generated"))

                en = EmailNotification()
                # admin_obj=User.objects.filter(is_superuser=True).last()
                property = obj_booking.property_id
                date = obj_booking.end_date
                date = date + timedelta(hours=hours_to_extend)
                time = date.time()
                lock_expires_at_formatted = time.strftime("%I:%M %p")

                data = {
                    'user': profileobj.first_name,
                    'property_address': property.address_line_1,
                    'admin_name': "Partment",
                    'time': lock_expires_at_formatted,
                    'property': property.title
                }

                en.send_email(settings.ADMIN_EMAIL, 'Time Extension Code Re-generation Request', '',
                              'code extension req', data)
                en.send_email(user.email, 'Time Extension Code Re-generation Request', '', 'code extension req', data)
                # cc_list = [user.email, ]
                # USER EMAIL NOT SEND
                # email_status = en.send_email(cc_list, 'Access Code Re-generation Request', '', 'code regenration req',data)
                start_date = obj_booking.start_date
                end_date = obj_booking.end_date
                return Response(util.success(self,
                                             "Your access code generation request from {} to {} has been sent".format(
                                                 start_date.strftime("%Y-%m-%d %H:%M:%S"),
                                                 end_date.strftime("%Y-%m-%d %H:%M:%S"))))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


# lock code time extension approved by admin
class ChangeStatusLCExtensionView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            data = request.data
            booking_id = request.GET.get("booking_id")
            if booking_id:
                obj_booking = Booking.objects.get(id=booking_id)
                status = data.get("extend_status")

                if int(status) == 2:
                    date = obj_booking.end_date
                    lock_expires_at_date = obj_booking.lock_expires_at
                    hours_to_extend = obj_booking.request_extended_time
                    if hours_to_extend:
                        date = date + timedelta(hours=hours_to_extend)
                        obj_booking.end_date = date

                        lock_expires_at = lock_expires_at_date + timedelta(hours=hours_to_extend)
                        obj_booking.lock_expires_at = lock_expires_at

                        obj_booking.request_extended_status = status
                        obj_booking.save()
                        user = obj_booking.user
                        profileobj = UserProfileDetail.objects.get(user=user)
                        property = obj_booking.property_id
                        en = EmailNotification()
                        property = obj_booking.property_id
                        lock_code = obj_booking.lock_code
                        lock_expires_at_date = obj_booking.lock_expires_at
                        lock_expires_at_formatted = lock_expires_at_date.strftime("%I:%M %p")

                        data = {
                            'property': property.title,
                            'username': profileobj.first_name,
                            'code': lock_code,
                            'admin_name': "Partment",
                            'req_extended_time': obj_booking.request_extended_time,
                            # Add req_extended_time to the dictionary
                            'lock_expire_at': lock_expires_at_formatted
                        }
                        email_status = en.send_email(user.email, 'Access Code Time Extension Request Approved', '',
                                                     'code extension approved', data)
                        return Response(util.success(self, "Status Updated."))
                    else:
                        return Response(util.error(self, "Hour to extend are not present."))
                else:
                    obj_booking.request_extended_status = status
                    obj_booking.save()
                    user = obj_booking.user
                    profileobj = UserProfileDetail.objects.get(user=user)
                    property = obj_booking.property_id
                    en = EmailNotification()
                    admin_obj = User.objects.filter(is_superuser=True).last()
                    property = obj_booking.property_id
                    lock_code = obj_booking.lock_code
                    lock_expires_at = obj_booking.lock_expires_at
                    lock_expires_at_formatted = lock_expires_at.strftime("%I:%M %p")

                    data = {
                        'property': property.title,
                        'username': profileobj.first_name,
                        'code': lock_code,
                        'admin_name': "Partment",
                        'req_extended_time': obj_booking.request_extended_time,
                        # Add req_extended_time to the dictionary
                        'lock_expire_at': lock_expires_at_formatted
                    }
                    email_status = en.send_email(user.email, 'Access Code Time Extension Request Reject', '',
                                                 'code extension approved', data)
                    return Response(util.success(self, "Status Updated."))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))


# Access Code Re-generation Request All
class RequestCodeChangeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            # obj_booking = Booking.objects.filter(request_extended_status__isnull=True, lock_code_status__isnull=True)
            # obj_booking = Booking.objects.filter(lock_code_status=1)

            obj_booking = Booking.objects.exclude(Q(lock_code_status__isnull=True))  # ***************************
            obj_booking = obj_booking.order_by('id').reverse()
            booking_serializer = BookingSerializer(obj_booking, many=True).data
            return Response(util.success(self, booking_serializer))
        except Exception as e:
            return Response(util.error(self, str(e)))


# lock code time extension request All
class RequestExtendedChangeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            # obj_booking = Booking.objects.filter(lock_code_status = 2, request_extended_status__isnull=False)
            # obj_booking = Booking.objects.exclude(Q(request_extended_status__isnull=True))

            obj_booking = Booking.objects.filter(lock_code_status=2)
            obj_booking = obj_booking.exclude(Q(request_extended_status__isnull=True))
            obj_booking = obj_booking.order_by('id').reverse()
            booking_serializer = BookingSerializer(obj_booking, many=True).data
            return Response(util.success(self, booking_serializer))
        except Exception as e:
            return Response(util.error(self, str(e)))


class LockCodeExtensionRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            booking = Booking.objects.filter(request_for_extention=True).order_by('-id')
            booking_serializer = BookingSerializer(booking, many=True).data
            return Response(util.success(self, booking_serializer))
        except Exception as e:
            return Response(util.error(self, str(e)))


class UserReRequestForCodeView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, format=None):
        try:
            booking_id = request.POST.get("booking_id")
            user_id = request.POST.get("user_id")
            obj_booking = Booking.objects.get(id=booking_id, user=user_id)
            if obj_booking:
                obj_booking.lock_code_status = 1
                obj_booking.save()
                return Response(util.success(self, "Your request for code is send."))
            else:
                return Response(util.error(self, "Booking not found."))
        except Exception as e:
            return Response(util.error(self, str(e)))