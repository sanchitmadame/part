import random
import string
from datetime import datetime

from django.utils import timezone
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import BookingRule, QuotaManagement, HolidayPlan
from apps.master import util
from apps.properties.models import (
    PropertyShare, PropertyPurchaseLead, UserQuota, UserPropertyAgreement, PropertyHolidayRule
)
from apps.properties.serializers import (
    PropertyPurchaseLeadSerializer, BookingRuleViewSerializer, UserPropertyAgreementSerializers,
    PropertyPurchaseLeadWriteSerializer
)
from apps.users.mange_fernet import ManageFernet
from apps.users.models import ProfileTable, EmailLog
from apps.users.notification import EmailNotification


def generate_random_alphanumeric_value(length=8):
    alphanumeric_chars = string.ascii_lowercase + string.digits
    return ''.join(random.choice(alphanumeric_chars) for _ in range(length))


class PropertyPurchaseLeadsView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


    def send_email_notification(self, prop_purchase_lead, action):
        if action == 'create':
            try:
                user = prop_purchase_lead.user_auth_id
                profile = prop_purchase_lead.user_auth_id.profiletable
                property = prop_purchase_lead.property_id

                en = EmailNotification()
                data = {
                    'username': profile.first_name,
                    'email': user.email,
                    'shares': prop_purchase_lead,
                    'property': property.title,
                    'property_address': property.address_line_1
                }
                email_status = en.send_email(user.email, 'Share Purchase Request ', '', 'Booking request', data)
                mf = ManageFernet()
                code = mf.encrypt(user.id, user.email)
                code = code.decode('utf-8')

                data = {
                    'username': "Partment Admin",
                    'admin_name': "Partment Admin",
                    'email': settings.ADMIN_EMAIL,
                    'shares': prop_purchase_lead,
                    'property': property.title,
                    'property_address': property.address_line_1
                }
                expires_at = timezone.now() + timezone.timedelta(hours=4)
                email_status_admin = en.send_email(settings.ADMIN_EMAIL, 'Share Purchase Request', '',
                                                   'Booking request admin', data)
                EmailLog.objects.get_or_create(
                    sent_to=user, email_sent_status=email_status, unique_code=code, email_type=email_status_admin,
                    expires_at=expires_at
                )
                return True
            except Exception:
                return False

    def post(self, request):
        try:
            user_auth_id = request.query_params.get('userauth_id')
            if not user_auth_id:
                raise Exception('Required query-param: userauth_id')

            data = request.data.copy()
            data['user_auth_id'] = user_auth_id
            serializer = PropertyPurchaseLeadWriteSerializer(data=data)
            if serializer.is_valid():
                ppl = serializer.save()
                is_sent = self.send_email_notification(prop_purchase_lead=ppl, action='create')
                return Response(util.success(self, f"Lead added successfully, is email sent: {is_sent}"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def get(self, request):
        try:
            purchase_request_id = request.query_params.get("purchaserequest_id")
            if purchase_request_id:
                obj_purchaselead = PropertyPurchaseLead.objects.get(id=purchase_request_id)
                serializer = PropertyPurchaseLeadSerializer(obj_purchaselead)
            else:
                obj_purchaselead = PropertyPurchaseLead.objects.all().order_by('-id')
                serializer = PropertyPurchaseLeadSerializer(obj_purchaselead, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            purchase_request_id = request.GET.get('purchaserequest_id')
            agreement_file = request.FILES.getlist('agreement_file')
            number_of_shares_approved = request.POST.get("number_of_shares_approved")
            closing_date = request.POST.get("closing_date")
            closing_price = request.POST.get("closing_pric")
            purchase_status = request.POST.get("purchase_status")
            booking_rule_id = request.POST.get('booking_rule_id')
            star_night_and_holiday_rule_selection = request.POST.get(
                'star_night_and_holiday_rule_selection')  # 0-property star nights and holidayrule, 1-user tar nights and holidayrule, 2-combination of both
            description = request.POST.get('description', None)

            obj_purchaselead = PropertyPurchaseLead.objects.get(id=purchase_request_id)
            en = EmailNotification()

            # Purchase request approved
            if obj_purchaselead.purchase_status != 2 and int(purchase_status) == 2:
                number_of_shares_approved = int(number_of_shares_approved)
                # closing_price = int(closing_price)
                obj_property_share = PropertyShare.objects.get(property_id=obj_purchaselead.property_id)

                if obj_property_share.total_share == obj_property_share.original_sold_share:
                    return Response(util.error(self, "Property already sold"))

                if number_of_shares_approved > obj_property_share.original_available_share:
                    return Response(util.error(self,
                                               f" Only {obj_property_share.original_available_share} shares available for that property"))

                obj_profileTable = ProfileTable.objects.get(user_auth=obj_purchaselead.user_auth_id)
                obj_userauth = obj_profileTable.user_auth
                # obj_userauth = UserAuth.objects.get(id= obj_purchaselead.user_auth_id)   # Retrieve the associated UserAuth instance
                obj_property = obj_purchaselead.property_id

                datas = {
                    'username': obj_profileTable.first_name,
                    'property': obj_property.title,
                    'property_address': obj_property.address_line_1,
                    'admin_name': obj_profileTable.first_name,
                }

                # Catch Approved number of share, closing date, closing_price
                obj_purchaselead.number_of_shares_approved = number_of_shares_approved
                obj_purchaselead.closing_date = closing_date
                obj_purchaselead.closing_price = closing_price
                obj_purchaselead.purchase_status = int(purchase_status)

                # Approved number of share
                obj_property_share = PropertyShare.objects.get(property_id=obj_purchaselead.property_id)
                obj_property_share.original_available_share = obj_property_share.original_available_share - int(
                    number_of_shares_approved)
                obj_property_share.original_sold_share = obj_property_share.total_share - obj_property_share.original_available_share

                if not obj_userauth.referral_code :
                    # Generate referral code and mark the user as referrer
                    obj_userauth.referral_code = generate_random_alphanumeric_value()
                    obj_userauth.is_referrer = True

                # Get Booking Rule 
                obj_bookingrule = BookingRule.objects.get(id=booking_rule_id)
                obj_purchaselead.booking_rules = obj_bookingrule

                # Quota Calculation

                obj_quota_management = QuotaManagement.objects.filter(bookingrule_id=booking_rule_id,
                                                                      sharepattern=obj_property_share.total_share,
                                                                      month=datetime.now().month)
                obj_quota_management_for_next_year = QuotaManagement.objects.filter(bookingrule_id=booking_rule_id,
                                                                                    sharepattern=obj_property_share.total_share,
                                                                                    month=13)

                if not UserQuota.objects.filter(propertypurchaselead_id=obj_purchaselead,
                                                year=int(datetime.now().year)).exists():
                    # for i in range(int(number_of_shares_approved)) :
                    for item in obj_quota_management:
                        UserQuota.objects.create(
                            propertypurchaselead_id=obj_purchaselead,
                            property_id=obj_purchaselead.property_id,
                            user_auth_id=obj_purchaselead.user_auth_id,
                            year=int(datetime.now().year),
                            season_id=item.season,
                            total_allocated_nights=item.night * int(number_of_shares_approved),
                            total_allocated_stays=item.stay * int(number_of_shares_approved),
                            available_nights=item.night * int(number_of_shares_approved),
                            available_stays=item.stay * int(number_of_shares_approved)
                        )
                if not UserQuota.objects.filter(propertypurchaselead_id=obj_purchaselead,
                                                year=int(datetime.now().year) + 1).exists():
                    # for i in range(int(number_of_shares_approved)) :    
                    for item in obj_quota_management_for_next_year:
                        UserQuota.objects.create(
                            propertypurchaselead_id=obj_purchaselead,
                            property_id=obj_purchaselead.property_id,
                            user_auth_id=obj_purchaselead.user_auth_id,
                            year=int(datetime.now().year) + 1,
                            season_id=item.season,
                            total_allocated_nights=item.night * int(number_of_shares_approved),
                            total_allocated_stays=item.stay * int(number_of_shares_approved),
                            available_nights=item.night * int(number_of_shares_approved),
                            available_stays=item.stay * int(number_of_shares_approved)
                        )

                # Upload AggrementFiles
                for item in agreement_file:
                    UserPropertyAgreement.objects.create(
                        property_id=obj_purchaselead.property_id,
                        user_auth_id=obj_purchaselead.user_auth_id,
                        agreement_file=item
                    )

                # Starnights and holidayrule calculation on property
                if int(star_night_and_holiday_rule_selection) == 0:
                    obj_propertyholiday = PropertyHolidayRule.objects.get(property_id=obj_purchaselead.property_id)
                    obj_propertyholiday_property_city = obj_propertyholiday.city_id
                    property_star_night_holidayplan_obj = HolidayPlan.objects.filter(
                        city_id=obj_propertyholiday_property_city, is_start_night=True)
                    obj_purchaselead.allocated_star_nights_ids.clear()
                    for item in range(int(number_of_shares_approved)):
                        obj_purchaselead.allocated_star_nights_ids.add(*property_star_night_holidayplan_obj)

                elif int(star_night_and_holiday_rule_selection) == 1:
                    user_city = obj_profileTable.city_id
                    user_star_night_holidayplan_obj = HolidayPlan.objects.filter(city_id=user_city, is_start_night=True)
                    obj_purchaselead.allocated_star_nights_ids.clear()
                    for item in range(int(number_of_shares_approved)):
                        obj_purchaselead.allocated_star_nights_ids.add(*user_star_night_holidayplan_obj)
                elif int(star_night_and_holiday_rule_selection) == 2:
                    property_city = obj_purchaselead.property_id.city_id
                    property_star_night_holidayplan_obj = HolidayPlan.objects.filter(city_id=property_city,
                                                                                     is_start_night=True)
                    user_city = obj_profileTable.city_id
                    user_star_night_holidayplan_obj = HolidayPlan.objects.filter(city_id=user_city, is_start_night=True)

                    obj_purchaselead.allocated_star_nights_ids.clear()
                    for item in range(int(number_of_shares_approved)):
                        obj_purchaselead.allocated_star_nights_ids.add(*property_star_night_holidayplan_obj)
                        obj_purchaselead.allocated_star_nights_ids.add(*user_star_night_holidayplan_obj)
                en.send_email(obj_userauth.email, 'Share Purchase Request Approved ', '', 'Booking request approved',
                              datas)
                email_status_admin = en.send_email(settings.ADMIN_EMAIL, 'Share Purchase Request Approved ', '',
                                                   'Booking request approved admin', datas)

                expires_at = timezone.now() + timezone.timedelta(hours=4)
                mf = ManageFernet()
                code = mf.encrypt(obj_userauth.id, obj_userauth.email)
                code = code.decode('utf-8')
                EmailLog.objects.get_or_create(sent_to=obj_userauth, email_sent_status=email_status_admin,
                                               unique_code=code, email_type="Booking", expires_at=expires_at)
                obj_purchaselead.is_active_co_owner = True
                obj_purchaselead.is_booking_allow = True
                obj_property_share.save()
                obj_purchaselead.save()
                obj_profileTable.save()
                obj_userauth.save()
                return Response(util.success(self, "Purchase Request Approved"))

            else:
                obj_profileTable = ProfileTable.objects.get(user_auth=obj_purchaselead.user_auth_id)
                obj_userauth = obj_profileTable.user_auth  # Retrieve the associated UserAuth instance
                obj_property = obj_purchaselead.property_id

                data = {
                    'username': obj_profileTable.first_name,
                    'property': obj_property.title,
                    'property_address': obj_property.address_line_1,
                    'admin_name': obj_profileTable.first_name,
                }
                obj_purchaselead.purchase_status = int(purchase_status)
                obj_purchaselead.description = description
                obj_userauth.save()
                obj_purchaselead.save()

                en.send_email(obj_userauth.email, 'Share Purchase Request Rejected', '', 'Share Booking request reject',
                              data)
                return Response(util.success(self, "Purchase Request Rejected"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class BookingRulesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            booking_rules = BookingRule.objects.all()
            booking_rules_data = BookingRuleViewSerializer(booking_rules, many=True).data
            return Response(util.success(self, booking_rules_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class PropertyPurchaseLeadsUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            purchase_request_id = request.query_params.get("purchaserequest_id")
            if not purchase_request_id:
                raise Exception('Required query-param: purchaserequest_id.')

            obj_purchaselead = PropertyPurchaseLead.objects.get(id=purchase_request_id)

            obj_property_agreement = UserPropertyAgreement.objects.filter(
                property_id=obj_purchaselead.property_id, user_auth_id=obj_purchaselead.user_auth_id
            )
            serializers_property_agreement = UserPropertyAgreementSerializers(obj_property_agreement, many=True).data
            return Response(util.success(self, serializers_property_agreement))

        except PropertyPurchaseLead.DoesNotExist:
            return Response(util.error(self, "Purchase request not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)), status=400)

    def post(self, request):
        try:
            agreement_file_id = request.query_params.get("agreement_file_id")
            if not agreement_file_id:
                raise Exception('Required query-param: agreement_file_id.')

            agreement_file = request.data.get('agreement_file')
            upa = UserPropertyAgreement.objects.get(id=agreement_file_id)
            if agreement_file is not None:
                upa.agreement_file = agreement_file
                upa.save()
            return Response(util.success(self, "User property agreement file updated successfully."))
        except UserPropertyAgreement.DoesNotExist:
            return Response(util.error(self, "Purchase agreement file not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            purchase_request_id = request.query_params.get("purchaserequest_id")
            if not purchase_request_id:
                raise Exception('Required query-param: purchaserequest_id.')

            closing_price = request.data.get("closing_price")
            ppl = PropertyPurchaseLead.objects.get(id=purchase_request_id)

            if closing_price is not None:
                ppl.closing_price = closing_price
                ppl.save()
            return Response(util.success(self, "Property purchase lead price updated successfully"))

        except PropertyPurchaseLead.DoesNotExist:
            return Response(util.error(self, "Purchase request not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            agreement_file_id = request.query_params.get("agreement_file_id")
            if not agreement_file_id:
                raise Exception('Required query-param: agreement_file_id.')

            UserPropertyAgreement.objects.get(id=agreement_file_id).delete()
            return Response(util.success(self, "Purchase agreement file deleted successfully"))
        except UserPropertyAgreement.DoesNotExist:
            return Response(util.error(self, "Purchase agreement file not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)), status=400)


class PropertyAgreementFileView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            purchase_request_id = request.query_params.get("purchaserequest_id")
            if not purchase_request_id:
                raise Exception('Required query-param: purchaserequest_id.')

            agreement_file = request.data.get('agreement_file')

            ppl = PropertyPurchaseLead.objects.get(id=purchase_request_id)

            UserPropertyAgreement.objects.create(
                property_id=ppl.property_id,
                user_auth_id=ppl.user_auth_id,
                agreement_file=agreement_file
            )
            return Response(util.success(self, "Purchase agreement file created successfully."))
        except PropertyPurchaseLead.DoesNotExist:
            return Response(util.error(self, "Purchase request not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)), status=400)
