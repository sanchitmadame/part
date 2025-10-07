from datetime import datetime, timedelta, date

from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone
from django.views import View
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.marketplace.models import ResaleProperty, InterestedUserForProperty, PropertyResalePurchaseLead
from apps.marketplace.serializers import ResalePropertySerializer, PropertyResalePurchaseLeadSerializer
from apps.master import util
from apps.properties.models import PropertyPurchaseLead, Property
from apps.users.notification import EmailNotification
from apps.users.serializers import UserAuthGetSerializers
from django.contrib.auth import get_user_model

User = get_user_model()


class ResalePropertyStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            property_id = request.query_params.get('property_id')
            if user_id and property_id:
                propert_lead_obj = PropertyPurchaseLead.objects.get(property_id=property_id, user=user_id)
                purchase_date = propert_lead_obj.closing_date

                if isinstance(purchase_date, date):
                    time_difference = timezone.now().date() - purchase_date
                    if time_difference < timedelta(days=365):
                        return Response(util.success(self, False))
                    else:
                        return Response(util.success(self, True))
                else:
                    return Response(util.error(self, "Invalid data!"))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# sell share 1st page
class UserPropertyShare(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            property_id = data.get('property_id')
            user_id = data.get('user_id')
            if property_id and user_id:
                try:
                    property_obj = Property.objects.get(id=property_id)
                    user_obj = User.objects.get(user_id=user_id)
                except Property.DoesNotExist or User.DoesNotExist as e:
                    return Response(util.error(self, "Something went wrong!", str(e)))
                property_lead_obj = PropertyPurchaseLead.objects.filter(
                    user=user_id, property_id=property_id, purchase_status=2
                )
                # property_lead_obj = PropertyPurchaseLead.objects.filter(user=user_id, property_id=property_id, purchase_status=2)
                lst = []
                for property_lead in property_lead_obj:
                    dct = {}
                    dct['id'] = property_lead.id
                    dct['property_name'] = property_lead.property_id.title
                    purchase_date = property_lead.closing_date
                    dct['purchase_date'] = purchase_date
                    dct['purchase_month'] = purchase_date.month
                    dct['total_share'] = property_lead.number_of_shares_approved
                    if purchase_date != 0 and purchase_date is not None:
                        purchase_date = datetime.combine(purchase_date, datetime.min.time())

                        current_date = datetime.now()

                        months_since_purchase = (current_date.year - purchase_date.year) * 12 + current_date.month - purchase_date.month

                    else:
                        months_since_purchase = 0
                    dct['duration'] = months_since_purchase

                    # if isinstance(purchase_date, date):
                    #     time_difference = timezone.now().date() - purchase_date.date()
                    #     if time_difference < timedelta(days=365):
                    #         dct["resale_status"] = False
                    #     else:
                    #         dct["resale_status"] = True
                    # else:
                    #     dct["resale_status"] = False   

                    obj_resaleproperty = ResaleProperty.objects.filter(propertypurchaselead_id=property_lead).last()
                    if obj_resaleproperty:
                        resaleproperty_status = obj_resaleproperty.resale_request_status
                        dct["resale_status"] = resaleproperty_status
                    else:
                        resaleproperty_status = 0
                        dct["resale_status"] = resaleproperty_status

                    lst.append(dct)
                return Response(util.success(self, lst))

            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# sale share 2nd form 
# All Resale Property request Admin Side
class ResalePropertyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            user_id = request.data.get('user_id')
            property_id = request.data.get('property_id')
            purchase_share = request.data.get('share')
            propertypurchaselead_id = request.data.get('propertypurchaselead_id')
            if user_id and property_id and purchase_share:
                try:
                    user_obj = User.objects.get(id=user_id)
                    property_obj = Property.objects.get(id=property_id)
                    propertypurchaselead_obj = PropertyPurchaseLead.objects.get(id=propertypurchaselead_id)
                except Exception as e:
                    return Response(util.error(self, "User or Property not found."))
                ResaleProperty.objects.create(
                    user_id=user_obj, property_id=property_obj, share=purchase_share,
                    propertypurchaselead_id=propertypurchaselead_obj
                )
                return Response(util.success(self, "Request to sell your Partment Share submitted successfully."))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def get(self, request, format=None):
        try:
            # resale_obj = ResaleProperty.objects.all().distinct().annotate(months_since_purchase=ExpressionWrapper(Now() - F('property_id__propertypurchaselead__closing_date'),output_field=IntegerField()), full_name=ExpressionWrapper(F('user_id__profiletable__first_name') + Value(' ') + F('user_id__profiletable__last_name'),output_field=CharField())).distinct().values("share", "amount", "user_amount", full_name=F("full_name"), months_since_purchase=F("months_since_purchase"), property_name=F('property_id__title'), purchase_date = F('property_id__propertypurchaselead__closing_date'))
            # resale_obj = ResaleProperty.objects.all().values("share", "amount", "user_amount", months_since_purchase=ExpressionWrapper(Now() - F('property_id__propertypurchaselead__closing_date'),output_field=IntegerField()),full_name=F("user_id__profiletable__first_name"), property_name=F('property_id__title'), purchase_date = F('property_id__propertypurchaselead__closing_date')).distinct()
            resale_obj = ResaleProperty.objects.all().order_by("-id")

            serializers_resaleproperty = ResalePropertySerializer(resale_obj, many=True).data

            #     lst = []
            #     for resale_prop in resale_obj:
            #         dct = {}
            #         dct["id"] = resale_prop.id
            #         dct["property_name"] = resale_prop.property_id.title
            #         dct["share"] = resale_prop.share
            #         dct["admin_amount"] = resale_prop.amount
            #         dct["user_amount"] = resale_prop.user_amount
            #         try:
            #             purchase_date = PropertyPurchaseLead.objects.get(user_auth_id=resale_prop.user_id,property_id=resale_prop.property_id).closing_date
            #         except PropertyPurchaseLead.DoesNotExist:
            #             purchase_date = 0
            #         dct["purchase_date"] = purchase_date
            #         dct["full_name"] = resale_prop.user_id.profiletable.first_name
            #         if purchase_date!=0 and purchase_date!=None:
            #             purchase_date = datetime.combine(purchase_date, datetime.min.time())
            #             current_date = datetime.now()
            #             months_since_purchase = (current_date.year - purchase_date.year) * 12 + current_date.month - purchase_date.month
            #         else:
            #             months_since_purchase = 0

            #         dct["months_since_purchase"] = months_since_purchase
            #         dct["owner_action"] = resale_prop.owner_action
            #         dct["admin_action"] = resale_prop.resale_request_status
            #         lst.append(dct)
            return Response(util.success(self, serializers_resaleproperty))
        except Exception as e:
            return Response(util.error(self, str(e)))


# admin side resell request approve reject        
class ResaleAdminActionView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        try:
            data = request.data
            resale_id = data.get('resale_id')
            minimum_amount = data.get('minimum_amount', None)
            maximum_amount = data.get('maximum_amount', None)
            amount = data.get('amount', None)
            resale_request_status = data.get('resale_request_status')
            if resale_id:
                resale_obj = ResaleProperty.objects.get(id=resale_id)
                if resale_request_status == 2:
                    if minimum_amount is not None and minimum_amount is not None and amount is not None:
                        resale_obj.amount = amount
                        resale_obj.minimum_amount = minimum_amount
                        resale_obj.maximum_amount = maximum_amount
                        resale_obj.resale_request_status = resale_request_status
                        resale_obj.save()
                    else:
                        resale_obj.owner_action = 2
                        resale_obj.resale_request_status = resale_request_status
                        resale_obj.save()

                elif resale_request_status == 3:
                    resale_obj.owner_action = 2
                    resale_obj.resale_request_status = 2
                    resale_obj.save()
                else:
                    resale_obj.owner_action = 0
                    resale_obj.resale_request_status = resale_request_status
                    resale_obj.save()
                return Response(util.success(self, "Resale Request status updated."))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Resale Property not found.", str(e)))


# Resale Control - Slider data       
class ResaleRequestStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            user_id = data.get('user_id')
            property_id = data.get('property_id')
            if user_id and property_id:
                try:
                    resale_property_obj = ResaleProperty.objects.filter(
                        user_id=user_id, property_id=property_id
                    ).exclude(resale_request_status=0).exclude(resale_request_status=1)
                    resale_serializer = ResalePropertySerializer(resale_property_obj, many=True).data

                except ResaleProperty.DoesNotExist:
                    # return Response(util.error(self, "Resale request not found!"))
                    resale_serializer = []
                return Response(util.success(self, resale_serializer))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# submit price
class ResaleUserActionView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        try:
            data = request.data
            resale_id = data.get('resale_id')
            user_amount = data.get('user_amount', None)
            owner_action_status = data.get('owner_action_status')
            if resale_id:
                try:
                    resale_obj = ResaleProperty.objects.get(id=resale_id)
                except ResaleProperty.DoesNotExist:
                    return Response(util.error(self, "Resale property request not found."))

                if owner_action_status == 2:
                    resale_obj.user_amount = resale_obj.amount
                    resale_obj.owner_action = owner_action_status
                    resale_obj.save()
                elif owner_action_status == 3:
                    resale_obj.user_amount = user_amount
                    resale_obj.owner_action = owner_action_status
                    resale_obj.save()
                    # en = EmailNotification()
                    # propertypurchase_obj = PropertyPurchaseLead.objects.filter(property_id=resale_obj.property_id, purchase_status=2)
                    # emails  = propertypurchase_obj.annotate(email=F('user_auth_id__email')).values_list('email')
                    # list_emails = list(map(lambda x: x[0], emails))
                    # property_name = resale_obj.property_id.title
                    # email_subject = f"{property_name} is on SALE!"
                    # data = {
                    #     "email":resale_obj.user_id.email
                    # }
                    # lst = []
                    # for propertypurchase in propertypurchase_obj:
                    #     data = {}
                    #     data["email"] = propertypurchase.user_auth_id.email
                    #     data["name"] = propertypurchase.user_auth_id or None
                    #     data["property"] = propertypurchase.property_id.title
                    #     user = UserAuth.objects.get(id=propertypurchase.user_auth_id.id)
                    #     refresh = DynamicRefreshToken.for_user(user)
                    #     token = str(refresh.access_token)  
                    #     additional_info = {'property_id': propertypurchase.property_id.id}
                    #     query_params = '&'.join([f'{key}={value}' for key, value in additional_info.items()])
                    #     data["url"] = f"http://localhost:8000/api/v2/interest/{token}/?{query_params}"

                    #     lst.append(data)

                    # en.send_emails(list_emails, email_subject, lst)
                else:
                    resale_obj.owner_action = owner_action_status
                    resale_obj.save()

                return Response(util.success(self, "Resale asking price successfully submitted."))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# send mail to Co Owners
class SendMailsToCoOwners(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            resale_id = request.query_params.get('resale_id')
            if resale_id:
                try:
                    resale_obj = ResaleProperty.objects.get(id=resale_id)
                except ResaleProperty.DoesNotExist:
                    return Response(util.error(self, "Resale property request not found."))
                if resale_obj.owner_action == 2:

                    en = EmailNotification()
                    propertypurchase_obj = PropertyPurchaseLead.objects.filter(
                        property_id=resale_obj.property_id, purchase_status=2
                    ).exclude(user=resale_obj.user)
                    # emails  = propertypurchase_obj.annotate(email=F('user_auth_id__email')).values_list('email')
                    # list_emails = list(map(lambda x: x[0], emails))
                    list_emails = []
                    for purchase_lead in propertypurchase_obj:
                        emails = purchase_lead.user.primary_email
                        list_emails.append(emails)

                    property_name = resale_obj.property_id.title
                    email_subject = f"{property_name} is on SALE!"
                    data = {
                        "email": resale_obj.user_id.email
                    }
                    lst = []
                    for propertypurchase in propertypurchase_obj:
                        data = {}
                        data["email"] = propertypurchase.user.primary_email
                        data["name"] = propertypurchase.user or None
                        data["property"] = propertypurchase.property_id.title
                        user = User.objects.get(user_id=propertypurchase.user.user_id)
                        refresh = DynamicRefreshToken.for_user(user)
                        refresh_token = str(refresh)
                        access_token = str(refresh.access_token)

                        additional_info = {'property_id': propertypurchase.property_id.id}
                        query_params = '&'.join([f'{key}={value}' for key, value in additional_info.items()])
                        data["url"] = f"https://devapi.partment.co/api/v2/interest/{access_token}/?{query_params}"

                        lst.append(data)

                    en.send_emails(list_emails, email_subject, lst)
                    return Response(util.error(self, "Email sent to Co-Owners successfully."))
                else:
                    return Response(util.error(self, "Owner haven't accepted the request."))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# Interested users
class InterestedUserView(View):
    permission_classes = [IsAuthenticated]

    def get(self, request, token):

        property_id = request.query_params.get('property_id')
        decoded_token = AccessToken(token)
        user_id = decoded_token.payload['user_id']
        if user_id and property_id:
            try:
                user_obj = User.objects.get(id=user_id)
                property_obj = Property.objects.get(id=property_id)
                InterestedUserForProperty.objects.create(user_id=user_obj, property_id=property_obj, is_active_status=True)
                # return redirect('property_details', property_id=property_id)
                return render(request, 'email_templates/interest_page.html', {'token': token})
            except Exception as e:
                return render(request, 'email_templates/interest_page.html', {'token': token})
        else:
            return render(request, 'email_templates/interest_page.html', {'token': token})


class PropertyResalePurchaseLeadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            old_user_id = data.get('old_user_auth_id')
            new_user_id = data.get('new_user_auth_id')
            old_user_purchaserequest_lead = data.get('old_user_purchaserequest_lead')
            resaleproperty_id = data.get('resaleproperty_id')

            if old_user_id != None and new_user_id != None and old_user_purchaserequest_lead != None:
                try:
                    obj_old_user_auth_id = User.objects.get(id=old_user_id)
                    obj_new_user_auth_id = User.objects.get(id=new_user_id)
                    old_user_purchaserequest_lead = PropertyPurchaseLead.objects.get(id=old_user_purchaserequest_lead)
                    obj_resaleproperty_id = ResaleProperty.objects.get(id=resaleproperty_id)

                except Exception as e:
                    return Response(util.error(self, "User not found.", str(e)))

                if PropertyPurchaseLead.objects.filter(
                    property_id=old_user_purchaserequest_lead.property_id,
                    user=obj_new_user_auth_id,
                    purchase_status=2
                ).exists() :
                    return Response(util.error(self, "This property has already been assigned to the user."))

                if PropertyResalePurchaseLead.objects.filter(
                        old_user_auth_id=obj_old_user_auth_id,
                        new_user_auth_id=obj_new_user_auth_id,
                        old_user_purchaserequest_lead=old_user_purchaserequest_lead
                ).exists():
                    return Response(util.error(self, "user already having resale purchase lead request."))
                else:

                    PropertyResalePurchaseLead.objects.create(
                        old_user_auth_id=obj_old_user_auth_id,
                        new_user_auth_id=obj_new_user_auth_id,
                        old_user_purchaserequest_lead=old_user_purchaserequest_lead,
                        resaleproperty_id=obj_resaleproperty_id
                    )

                    return Response(util.success(self, "Property Resale Purchase Lead generated Successfully."))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request):
        try:
            obj_propertyresalepurchaselead = PropertyResalePurchaseLead.objects.all().order_by("-id").exclude(resaleproperty_id=None)
            serializers_propertyresalepurchaselead = PropertyResalePurchaseLeadSerializer(obj_propertyresalepurchaselead, many=True).data
            return Response(util.success(self, serializers_propertyresalepurchaselead))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ResaleRegisterUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            search = request.query_params.get('search')

            if search:
                q_object = Q(email__icontains=search)
                obj_userauth = User.objects.filter(q_object).exclude(is_staff=True, is_superuser=True).order_by("-id")
                obj_userauth = obj_userauth.exclude(is_staff=True, is_superuser=False).order_by("-id")
                obj_userauth = obj_userauth.exclude(user_account_type_id__user_type__in=[1, 3])
            else:
                obj_userauth = User.objects.all().exclude(is_staff=True, is_superuser=True).order_by("-id")
                obj_userauth = obj_userauth.exclude(is_staff=True, is_superuser=False).order_by("-id")
                obj_userauth = obj_userauth.exclude(user_account_type_id__user_type__in=[1, 3])

            serializers_userauth = UserAuthGetSerializers(obj_userauth, many=True).data

            return Response(util.success(self, serializers_userauth))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
