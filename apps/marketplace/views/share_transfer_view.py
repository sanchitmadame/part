import random
from datetime import datetime

from django.utils import timezone
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.booking_model import Booking
from apps.marketplace.models import PropertyResalePurchaseLead, ShareTransferOTPVerifyStatus
from apps.marketplace.serializers import PropertyResalePurchaseLeadSerializer
from apps.master import util
from apps.payments.models import *
from apps.properties.models import PropertyPurchaseLead, UserQuota, UserPropertyAgreement
from apps.properties.serializers import PropertyCoOwnerSerializers
from apps.users.serializers import PropertyPurchaseLeadGetSerializer, UserAuthGetSerializers
from django.contrib.auth import get_user_model

User = get_user_model()


class ActiveCoownersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')

            if property_id is not None:
                try:
                    property_obj = Property.objects.get(id=property_id)
                except Property.DoesNotExist:
                    return Response(util.error(self, "Property does not exist"))

                users_data = PropertyPurchaseLead.objects.filter(
                    property_id=property_obj, purchase_status=2
                ).exclude(is_active_co_owner=False).order_by('id')
                serializers_purchaselead = PropertyPurchaseLeadGetSerializer(users_data, many=True).data
                return Response(util.success(self, serializers_purchaselead))
            else:
                property_obj = Property.objects.all()
                propertycoowner_serializer = PropertyCoOwnerSerializers(property_obj, many=True).data
                return Response(util.success(self, propertycoowner_serializer))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class AllRegisterUsersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            try:
                obj_user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            obj_users = User.objects.all().exclude(is_staff=True).exclude(is_superuser=True).order_by("-id")
            obj_users = obj_users.exclude(user_account_type_id=3)
            obj_users = obj_users.exclude(user_id=obj_user.user_id)
            serializers_users = UserAuthGetSerializers(obj_users, many=True).data
            return Response(util.success(self, serializers_users))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class ValidateInvoicesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            old_user_id = data.get('old_user_id')
            new_user_id = data.get('new_user_id')
            property_id = data.get('property_id')

            try:
                obj_user = User.objects.get(user_id=old_user_id)
                obj_new_user = User.objects.get(user_id=new_user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User Does Not Exist."))

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property Does Not Exist."))

            # try:
            #     obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user = obj_user)
            # except PaymentGatewayCustomer.DoesNotExist:
            #     return Response(util.error(self, "Payment Gateway Customer Does Not Exist."))

            try:
                propertypurchaselead_obj = PropertyPurchaseLead.objects.get(
                    property_id=obj_property,
                    user=obj_user,
                    is_active_co_owner=True,
                    is_booking_allow=True,
                    purchase_status=2
                )
            except PropertyPurchaseLead.DoesNotExist as e:
                return Response(util.error(self, "Purchase lead not found!", str(e)))

            # invoice_paid = True
            # addocinvoicobj=AddhocInvoice.objects.filter(user_id=obj_user).filter(is_validated=True).order_by('-id')
            # adhocinvoiceidunpaidlist=addocinvoicobj.exclude(status="Paid").exclude(status = "Void")
            # customerId=obj_payment_gateway_customer.paymentgateway_id

            # gettokendata = GetPayemntGatewayServerToken()
            # if gettokendata:
            #     token = gettokendata['getApiToken']['value']
            #     url = PAYMENTBASEURL+'/core/graphql'
            #     headers = {
            #         'Authorization': 'Bearer ' + token,
            #         'Content-Type': 'application/json',
            #         'x-site-id': SITEID
            #         }

            # for item in adhocinvoiceidunpaidlist:
            #     payload={
            #                 "operationName": "GetInvoice",
            #                 "variables": {
            #                     "siteId": SITEID,
            #                     "invoiceId": item.PaymentGatewayDraftId
            #                 },
            #                 "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
            #             }
            #     try:
            #         response= requests.post(url, headers=headers, json=payload )
            #         data = json.loads(response.content)
            #         if response.status_code == 200:
            #             item.status=data['data']['invoice']['status'] 
            #             item.save()
            #         else:
            #             pass
            #     except:
            #         pass    

            # payload={
            #         "operationName": "GetCustomer",
            #         "variables": {
            #             "siteId": SITEID,
            #             "customerId": customerId
            #         },
            #         "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    invoices {\n      id\n      billedOn\n      dueOn\n      details {\n        currency\n      }\n      number\n      status\n      total\n    }\n  }\n}\n"
            #     }

            # try:
            #     response=requests.post(url, headers=headers, json=payload)
            #     data = json.loads(response.content)
            #     if response.status_code == 200:
            #         invoice=data['data']['customer']['invoices']
            #         for item in invoice:
            #             try:
            #                 AddhocInvoice.objects.get(PaymentGatewayDraftId=item['id'])
            #             except:
            #                 payload2={
            #                             "operationName": "GetInvoice",
            #                             "variables": {
            #                                 "siteId": SITEID,
            #                                 "invoiceId": item['id']
            #                             },
            #                             "query":"query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    data\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n  definition{type\n value}\n  }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
            #                             }
            #                 response=requests.post(url, headers=headers, json=payload2)
            #                 data = json.loads(response.content)
            #                 adhocobj=AddhocInvoice.objects.create(user_id=obj_user,
            #                                                 billedOn=data['data']['invoice']['billedOn'],
            #                                                 dueOn=data['data']['invoice']['dueOn'],
            #                                                 PaymentGatewayDraftId=data['data']['invoice']['id'],
            #                                                 invoicenumber=data['data']['invoice']['number'],
            #                                                 comments="Subscription",
            #                                                 is_validated=True,
            #                                                 subtotal=data['data']['invoice']['subTotal'],
            #                                                 total=data['data']['invoice']['total'],
            #                                                 status=data['data']['invoice']['status'],
            #                                                 currency='egp'
            #                                                 )

            #                 for item1 in data['data']['invoice']['details']['lineItems']:
            #                     LineItem.objects.create(addhocInvoice_id=adhocobj,item=item1['item'],quantity=item1['quantity'],unitPrice=item1['unitPrice'])

            #                 if data['data']['invoice']['details']['taxes']:
            #                     for item1 in data['data']['invoice']['details']['taxes']:
            #                         ExtraCharges.objects.create(AddhocInvoice_id =adhocobj, description= item1["description"],  amount=item1["amount"], amounttype =item1["definition"]["type"], value=item1["definition"]["value"] )

            #         addocinvoicobj=AddhocInvoice.objects.filter(user_id=obj_user).filter(is_validated=True).order_by('-id') 
            #         adhocinvoiceidunpaidlist=addocinvoicobj.exclude(status="Paid").exclude(status = "Void")

            #         if adhocinvoiceidunpaidlist.exists():
            #             invoice_paid = False
            #             response_data = {
            #                 "message": f"Adhoc Invoice is Pending",
            #                 "email_old_user": obj_user.email,
            #                 "email_new_user": obj_new_user.email,
            #                 "invoice_paid": invoice_paid,
            #             }
            #             serializer=AddhocInvoiceSerializer(adhocinvoiceidunpaidlist, many=True)
            #             return Response(util.error(self, response_data)) 
            #         else :
            #             pass
            #     else:
            #         return Response(util.error(self,"Something Went Wrong!"))
            # except Exception as e:
            #     return Response(util.error(self,str(e)))

            if PropertyResalePurchaseLead.objects.filter(
                    old_user_auth_id=obj_user, old_user_purchaserequest_lead=propertypurchaselead_obj, status = 0
            ).exists():
                return Response(util.error(self, "Property Share Transfer Already Registered."))

            # email_status_old_user = util.otp_send_sharetransfer(self, obj_user)   #
            # email_status_new_user = util.otp_send_sharetransfer(self, obj_new_user) #

            obj_propertyresalepurchaselead = PropertyResalePurchaseLead.objects.create(
                old_user_auth_id=obj_user,
                new_user_auth_id=obj_new_user,
                old_user_purchaserequest_lead=propertypurchaselead_obj,
                status=1
            )

            # ShareTransferOTPVerifyStatus.objects.create(
            #     propertyresalepurchaselead_id=obj_propertyresalepurchaselead
            # )

            response_data = {
                # "message": "Otp verification mail has been sent",
                "message": "Property share Transfer has been sent",
                "email_old_user": obj_user.primary_email,
                "email_new_user": obj_new_user.primary_email,
                "property_id": obj_property.id,
                # "invoice_paid": invoice_paid,
            }

            # if email_status_old_user and email_status_new_user:   #
            return Response(util.success(self, response_data))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request):
        try:
            email_old_user = request.data.get('email_old_user', None)
            email_new_user = request.data.get('email_new_user', None)
            otp_old_user = request.data.get('otp_old_user', None)
            otp_new_user = request.data.get('otp_new_user', None)
            share_transfer_otp_verify_id = request.data.get('share_transfer_otp_verify_id')

            try:
                obj_share_transfer_otp_verify = ShareTransferOTPVerifyStatus.objects.get(id=share_transfer_otp_verify_id)
            except ShareTransferOTPVerifyStatus.DoesNotExist:
                return Response(util.error(self, "Share Transfer OTP Verify Does Not Exist."))

            now = timezone.now()
            if email_old_user and otp_old_user:
                lowercase_email_old_user = email_old_user.lower()
                try:
                    obj_old_user = User.objects.get(email=lowercase_email_old_user)
                except  User.DoesNotExist:
                    return Response(util.error(self, "User not found"))

                if now > obj_old_user.otp_expire_at:
                    return Response(util.error(self, "OTP expired"))

                if otp_old_user != obj_old_user.otp:
                    return Response(util.error(self, "Invalid OTP."))

                obj_share_transfer_otp_verify.old_user_auth_status = True
                obj_share_transfer_otp_verify.save()

            if email_new_user and otp_new_user:
                lowercase_email_new_user = email_new_user.lower()
                try:
                    obj_new_user = User.objects.get(email=lowercase_email_new_user)
                except  User.DoesNotExist:
                    return Response(util.error(self, "User not found"))

                if (now > obj_new_user.otp_expire_at):
                    return Response(util.error(self, "OTP expired"))

                if (otp_new_user != obj_new_user.otp):
                    return Response(util.error(self, "Invalid OTP."))

                obj_share_transfer_otp_verify.new_user_auth_status = True
                obj_share_transfer_otp_verify.save()

            response_data = {
                "message": "Otp verification Successfully.",
                "email_old_user": obj_old_user.primary_email if email_old_user else None,
                "email_new_user": obj_new_user.primary_email if email_new_user else None,
                "otp_verify_status_old_user": obj_share_transfer_otp_verify.old_user_auth_status,
                "otp_verify_status_new_user": obj_share_transfer_otp_verify.new_user_auth_status
            }

            return Response(util.success(self, response_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ShareTransferPurchaseLeadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            obj_propertyresalepurchaselead = PropertyResalePurchaseLead.objects.filter(resaleproperty_id=None).order_by("-id")
            paginated_queryset = paginator.paginate_queryset(obj_propertyresalepurchaselead, request)
            serializers_propertyresalepurchaselead = PropertyResalePurchaseLeadSerializer(paginated_queryset, many=True).data
            all_data = {
                "purchaselead_data": serializers_propertyresalepurchaselead,
                "purchaselead_count": obj_propertyresalepurchaselead.count(),
            }
            return Response(util.success(self, all_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ReSendOTPForShareTranferView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_email = request.data.get('user_email')

            try:
                obj_user = User.objects.get(email=user_email)
            except User.DoesNotExist:
                return Response(util.error(self, "User Does Not Exist."))

            email_status_user = util.otp_send_sharetransfer(self, obj_user)
            if email_status_user:
                return Response(util.success(self, "OTP Send Successfully."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ShareTranferView(APIView):
    def post(self, request):
        try:
            data = request.data
            email_old_user = data.get("email_old_user")
            property_id = data.get("property_id")
            email_new_user = data.get("email_new_user")
            property_resale_purchase_lead_id = data.get("property_resale_purchase_lead_id")

            # Check if the old and new users exist
            try:
                obj_userauth = User.objects.get(email=email_old_user)
                obj_new_userauth = User.objects.get(email=email_new_user)
            except User.DoesNotExist as e:
                return Response(util.error(self, "User not found!", str(e)))

            # Check if the property exists
            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist as e:
                return Response(util.error(self, "Property not found!", str(e)))

            try:
                obj_property_resale_purchase_lead = PropertyResalePurchaseLead.objects.get(
                    id=property_resale_purchase_lead_id)
            except PropertyResalePurchaseLead.DoesNotExist as e:
                return Response(util.error(self, "Property Resale Purchaselead not found!", str(e)))

            # Check if the purchase lead exists
            try:
                propertypurchaselead_obj = PropertyPurchaseLead.objects.get(
                    property_id=obj_property,
                    user=obj_userauth,
                    is_active_co_owner=True,
                    is_booking_allow=True,
                    purchase_status=2
                )
            except PropertyPurchaseLead.DoesNotExist as e:
                return Response(util.error(self, "Purchase lead not found!", str(e)))

            # Get current year and upcoming year
            current_year = datetime.now().year
            upcoming_year = current_year + 1
            today = datetime.now().date()

            user_quota_old_user = UserQuota.objects.filter(
                propertypurchaselead_id=propertypurchaselead_obj,
                year__in=[current_year, upcoming_year]
            )

            # Get upcoming bookings for old user
            obj_bookings = Booking.objects.filter(
                user=obj_userauth,
                property_id=obj_property,
                start_date__gte=today
            ).exclude(booking_status__in=[0, 4])

            if PropertyPurchaseLead.objects.filter(
                    property_id=obj_property, user=obj_new_userauth, purchase_status=2
            ).exists():
                propertypurchaselead_new_user_obj = PropertyPurchaseLead.objects.filter(
                    property_id=obj_property,
                    user=obj_new_userauth,
                    purchase_status=2
                ).first()

                propertypurchaselead_new_user_obj.number_of_shares_approved += propertypurchaselead_obj.number_of_shares_approved
                propertypurchaselead_new_user_obj.closing_price += propertypurchaselead_obj.closing_price
                propertypurchaselead_new_user_obj.is_active_co_owner = True
                propertypurchaselead_new_user_obj.is_booking_allow = True
                propertypurchaselead_new_user_obj.save()

                user_quota_new_user = UserQuota.objects.filter(
                    propertypurchaselead_id=propertypurchaselead_new_user_obj,
                    year__in=[current_year, upcoming_year]
                )

                for old_quota in user_quota_old_user:
                    for new_quota in user_quota_new_user:
                        if old_quota.year == new_quota.year and old_quota.season_id == new_quota.season_id:
                            new_quota.total_allocated_nights += old_quota.total_allocated_nights
                            new_quota.total_allocated_stays += old_quota.total_allocated_stays
                            new_quota.available_nights += old_quota.available_nights
                            new_quota.available_stays += old_quota.available_stays
                            old_quota.total_allocated_nights = 0
                            old_quota.total_allocated_stays = 0
                            old_quota.available_nights = 0
                            old_quota.available_stays = 0
                            new_quota.save()
                            old_quota.save()
            else:
                propertypurchaselead_new_user_obj = PropertyPurchaseLead.objects.create(
                    property_id=obj_property,
                    user=obj_new_userauth,
                    number_of_shares=propertypurchaselead_obj.number_of_shares,
                    is_fully_interested=propertypurchaselead_obj.is_fully_interested,
                    requested_date=propertypurchaselead_obj.requested_date,
                    schedule_call=propertypurchaselead_obj.schedule_call,
                    purchase_status=2,
                    number_of_shares_approved=propertypurchaselead_obj.number_of_shares_approved,
                    booking_rules=propertypurchaselead_obj.booking_rules,
                    closing_date=today,
                    closing_price=propertypurchaselead_obj.closing_price,
                    description=propertypurchaselead_obj.description,
                    is_active_co_owner=True,
                    is_booking_allow=True
                )

                for star_nights in propertypurchaselead_obj.allocated_star_nights_ids.all():
                    propertypurchaselead_new_user_obj.allocated_star_nights_ids.add(star_nights)

                propertypurchaselead_new_user_obj.save()

                for old_quota in user_quota_old_user:
                    UserQuota.objects.create(
                        property_id=obj_property,
                        propertypurchaselead_id=propertypurchaselead_new_user_obj,
                        user=obj_new_userauth,
                        season_id=old_quota.season_id,
                        year=old_quota.year,
                        total_allocated_nights=old_quota.total_allocated_nights,
                        total_allocated_stays=old_quota.total_allocated_stays,
                        available_nights=old_quota.available_nights,
                        available_stays=old_quota.available_stays,
                    )

                    old_quota.total_allocated_nights = 0
                    old_quota.total_allocated_stays = 0
                    old_quota.available_nights = 0
                    old_quota.available_stays = 0
                    old_quota.save()

            # Upload Agreement Files
            old_user_property_agreement = UserPropertyAgreement.objects.filter(
                property_id=propertypurchaselead_obj.property_id,
                user=propertypurchaselead_obj.user,
            )

            for item in old_user_property_agreement:
                UserPropertyAgreement.objects.create(
                    property_id=propertypurchaselead_new_user_obj.property_id,
                    user=propertypurchaselead_new_user_obj.user,
                    agreement_file=item.agreement_file,
                )

            # Create bookings for new user
            for obj_booking in obj_bookings:
                obj_newbooking = Booking.objects.create(
                    booking_id=obj_booking.booking_id,
                    property_id=obj_property,
                    user=obj_new_userauth,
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

            obj_property_resale_purchase_lead.status = 2
            propertypurchaselead_obj.is_active_co_owner = False
            propertypurchaselead_obj.is_booking_allow = False
            # propertypurchaselead_obj.number_of_shares_approved = 0
            propertypurchaselead_obj.save()
            obj_property_resale_purchase_lead.save()

            return Response(util.success(self, "Share transfer successfully."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def generate_booking_number(self):
        return f"{random.randint(1000, 9999)}.{random.randint(100, 999)}.{random.randint(100, 999)}"
