import random
import string
from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.booking_model import Booking
from apps.marketplace.models import PropertyResalePurchaseLead, ResaleProperty
from apps.master import util
from apps.properties.models import PropertyPurchaseLead, UserPropertyAgreement, UserQuota
from django.contrib.auth import get_user_model

User = get_user_model()


def generate_random_alphanumeric_value(length=8):
    alphanumeric_chars = string.ascii_lowercase + string.digits
    return ''.join(random.choice(alphanumeric_chars) for _ in range(length))


class ShareTranferStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:

            data = request.data
            PropertyResalePurchaseLead_id = data.get("propertyresalepurchaseLead_id")
            purchase_status = data.get("status")
            resaleproperty_id = data.get("resaleproperty_id")

            try:
                PropertyResalePurchaseLead_obj = PropertyResalePurchaseLead.objects.get(id=PropertyResalePurchaseLead_id)
            except PropertyResalePurchaseLead.DoesNotExist as e:
                return Response(util.error(self, "property resale purchaselead  not found.", str(e)))

            if purchase_status == 2:
                today_datetime = datetime.now()

                try:
                    resalepropertyid_obj = ResaleProperty.objects.get(id=resaleproperty_id)
                except ResaleProperty.DoesNotExist as e:
                    return Response(util.error(self, "property resale not found.", str(e)))

                if resalepropertyid_obj.is_sold_share is True:
                    return Response(util.error(self, "resale property already sale"))

                try:
                    obj_new_user = User.objects.get(user_id=PropertyResalePurchaseLead_obj.old_user.user_id)
                except User.DoesNotExist as e:
                    return Response(util.error(self, " user not found.", str(e)))

                if PropertyResalePurchaseLead.objects.filter(resaleproperty_id=resalepropertyid_obj, status=2).exists():
                    return Response(util.error(self, "Property Resale Purchaselead Already Approved for Another User."))

                old_user_purchaserequest_lead = PropertyResalePurchaseLead_obj.old_user_purchaserequest_lead
                old_user_purchaserequest_lead.is_active_co_owner = False
                old_user_purchaserequest_lead.is_booking_allow = False

                new_entry = PropertyPurchaseLead(
                    property_id=old_user_purchaserequest_lead.property_id,
                    user=PropertyResalePurchaseLead_obj.new_user,
                    number_of_shares=old_user_purchaserequest_lead.number_of_shares,
                    is_fully_interested=old_user_purchaserequest_lead.is_fully_interested,
                    requested_date=old_user_purchaserequest_lead.requested_date,
                    schedule_call=old_user_purchaserequest_lead.schedule_call,
                    purchase_status=old_user_purchaserequest_lead.purchase_status,
                    number_of_shares_approved=old_user_purchaserequest_lead.number_of_shares_approved,
                    booking_rules=old_user_purchaserequest_lead.booking_rules,
                    closing_date=today_datetime,
                    closing_price=resalepropertyid_obj.user_amount,
                    description=old_user_purchaserequest_lead.description,
                    is_active_co_owner=True,
                    is_booking_allow=True,

                )
                new_entry.save()

                if not obj_new_user.referral_code :
                    # Generate reffralcode and mark the user as referrer
                    obj_new_user.referral_code = generate_random_alphanumeric_value()
                    obj_new_user.is_referrer = True

                # Starnights and holidayrule calculation on property
                for star_nights in old_user_purchaserequest_lead.allocated_star_nights_ids.all():
                    new_entry.allocated_star_nights_ids.add(star_nights)

                # Upload AggrementFiles
                old_user_property_agreement = UserPropertyAgreement.objects.filter(
                    property_id=old_user_purchaserequest_lead.property_id,
                    user=PropertyResalePurchaseLead_obj.old_user)

                for item in old_user_property_agreement:
                    UserPropertyAgreement.objects.create(
                        property_id=old_user_purchaserequest_lead.property_id,
                        user=PropertyResalePurchaseLead_obj.new_user,
                        agreement_file=item.agreement_file
                    )

                # Quota Calculation
                old_user_userquota_for_current_year = UserQuota.objects.filter(
                    property_id=old_user_purchaserequest_lead.property_id,
                    user=PropertyResalePurchaseLead_obj.old_user,
                    propertypurchaselead_id=PropertyResalePurchaseLead_obj.old_user_purchaserequest_lead,
                    year=int(datetime.now().year)
                )

                old_user_userquota_for_next_year = UserQuota.objects.filter(
                    property_id=old_user_purchaserequest_lead.property_id,
                    user=PropertyResalePurchaseLead_obj.old_user,
                    propertypurchaselead_id=PropertyResalePurchaseLead_obj.old_user_purchaserequest_lead,
                    year=int(datetime.now().year)
                )

                if not UserQuota.objects.filter(propertypurchaselead_id=new_entry,
                                                year=int(datetime.now().year)).exists():
                    # for i in range(int(number_of_shares_approved)) :
                    for item in old_user_userquota_for_current_year:
                        UserQuota.objects.create(
                            propertypurchaselead_id=new_entry,
                            property_id=old_user_purchaserequest_lead.property_id,
                            user=PropertyResalePurchaseLead_obj.new_user,
                            year=int(datetime.now().year),
                            season_id=item.season_id,
                            total_allocated_nights=item.total_allocated_nights,
                            total_allocated_stays=item.total_allocated_stays,
                            available_nights=item.available_nights,
                            available_stays=item.available_stays
                        )

                if not UserQuota.objects.filter(propertypurchaselead_id=new_entry, year=int(datetime.now().year) + 1).exists():
                    # for i in range(int(number_of_shares_approved)) :
                    for item in old_user_userquota_for_next_year:
                        UserQuota.objects.create(
                            propertypurchaselead_id=new_entry,
                            property_id=old_user_purchaserequest_lead.property_id,
                            user=PropertyResalePurchaseLead_obj.new_user,
                            year=int(datetime.now().year) + 1,
                            season_id=item.season_id,
                            total_allocated_nights=item.total_allocated_nights,
                            total_allocated_stays=item.total_allocated_stays,
                            available_nights=item.available_nights,
                            available_stays=item.available_stays
                        )

                # Get upcoming bookings for old user
                obj_bookings = Booking.objects.filter(
                    user=PropertyResalePurchaseLead_obj.old_user,
                    property_id=old_user_purchaserequest_lead.property_id,
                    start_date__gte=today_datetime
                ).exclude(booking_status__in=[0, 4])

                for obj_booking in obj_bookings:
                    obj_newbooking = Booking.objects.create(
                        booking_id=obj_booking.booking_id,
                        property_id=old_user_purchaserequest_lead.property_id,
                        user=PropertyResalePurchaseLead_obj.new_user,
                        start_season=obj_booking.start_season,
                        end_season=obj_booking.end_season,
                        end_year_start_season=obj_booking.end_year_start_season,
                        end_year_end_season=obj_booking.end_year_end_season,
                        start_date=obj_booking.start_date,
                        end_date=obj_booking.end_date,
                        star_nights=obj_booking.star_nights,
                        lock_code=obj_booking.lock_code,
                        lock_expires_at=obj_booking.lock_expires_at,
                        lock_code_status=obj_booking.lock_code_status,
                        request_extended_time=obj_booking.request_extended_time,
                        request_extended_status=obj_booking.request_extended_status,
                        is_edited=obj_booking.is_edited,
                        booking_details=obj_booking.booking_details,
                        booking_status=obj_booking.booking_status,
                        is_short_booking=obj_booking.is_short_booking,
                        is_swap_booking=obj_booking.is_swap_booking
                    )
                    obj_newbooking.booking_number = self.generate_booking_number()
                    obj_newbooking.save()
                    obj_booking.booking_status = 0
                    obj_booking.save()

                PropertyResalePurchaseLead_obj.status = 2
                resalepropertyid_obj.is_sold_share = True
                # old_user_purchaserequest_lead.number_of_shares_approved = 0
                PropertyResalePurchaseLead_obj.save()
                old_user_purchaserequest_lead.save()
                obj_new_user.save()
                new_entry.save()

                return Response(util.success(self, "Property Resale PurchaseLead Approved."))
            elif purchase_status == 0:
                PropertyResalePurchaseLead_obj.status = 0
                PropertyResalePurchaseLead_obj.save()
                return Response(util.success(self, "Property Resale PurchaseLead Rejected."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"
