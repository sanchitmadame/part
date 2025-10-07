import json
from datetime import datetime
from datetime import timedelta

import requests
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.models import Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.models import Invoice
from apps.master import util
from apps.payments.models import (
    PaymentGatewayCustomer, NewSubscriptionData, AllPaymentGatewayLog, AddhocInvoice,
    LineItem, ExtraCharges, Discount, BillinCycle, DigitalBudgetCategory, AssignCoupon, TotalDigitalBudget,
    DigitalBudget, CustomerUsageHistory, UsagesCount
)
from apps.payments.serializers import (
    PaymentGatewayCustomerSerializer, AddhocInvoiceSerializer, AdhocInvoiceSerilaizerWithAllData, LineItemSerializer,
    ExtraChargesSerializer, DiscountSerializer, UserDetailSerializer, InvoiceSerializer, SubscriptionDataSerializer,
    EndDateOfSubscriptionDataSerializer, GetAddhocInvoiceSerializer, DigitalBudgetCategorySerializer,
    CreateCouponSerializer, AssignCouponSerializer, DigitalBudgetSerializer, TransationSerializer,
    AssignCouponToUserSerializer, AssignCouponWithStatusSerializer, CustomerUsageHistorySerializer,
    UsagesCountSerializer, AssignCouponWithStatusSerializerNew
)
from apps.properties.models import PropertyPurchaseLead, Property
from apps.referral.models import Coupon, CouponAssignment
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.notification import EmailNotification

API_SECRET = settings.API_SECRET
PAYMENT_BASE_URL = settings.PAYMENT_BASE_URL
SITE_ID = settings.SITE_ID


def GetPayemntGatewayServerToken():
    try:
        url = PAYMENT_BASE_URL + '/auth'
        headers = {
            'Content-Type': 'application/json',
            'x-site-id': SITE_ID,  # add x-site-id header
        }
        payload = {
            "query": "query GetApiToken($siteId: String!, $apiSecret: String!) { getApiToken(siteId: $siteId, apiSecret: $apiSecret) { isSuccess, value, message}}",
            "operationName": "GetApiToken",
            "variables": {
                "siteId": SITE_ID,
                "apiSecret": API_SECRET
            }
            }
        try:
            response = requests.post(url, headers=headers, json=payload)

            if response.status_code == 200:
                data = json.loads(response.content)
                return data['data']

            else:
                return False
        except:
            return False
    except:
        return False


class CreatePaymentGatewayCustomer(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'x-site-id': SITE_ID}
            payload = {
                "query": "mutation CreateCustomer($siteId: String!, $customer: CustomerGQLInputType!) { createCustomer(siteId: $siteId, customer: $customer) { isSuccess, message, value{customerId, firstName, lastName, emailAddress, id}}}",
                "operationName": "CreateCustomer",
                "variables": {"customer": {
                    "customerId": None,
                    "emailAddress": data.get('email'),
                    "firstName": data.get('first_name'),
                    "lastName": data.get('last_name')
                },
                    "siteId": SITE_ID
                }
            }
            try:
                user = User.objects.get(user_id=data.get("user_id"))
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['createCustomer']['isSuccess']:
                    if PaymentGatewayCustomer.objects.filter(user=user).exists():
                        return Response(util.error(self, "Payment Gateway Account Already Conected."))
                    else:
                        paymentgateway_customer = PaymentGatewayCustomer.objects.create(
                            user=user,
                            paymentgateway_id=data['data']['createCustomer']['value']['customerId'],
                            paymentgatewaycustomer_id=data['data']['createCustomer']['value']['id']
                        )
                        # Note: subsbase_connected field 
                        return Response(util.success(self, "Payment Gateway Account Created"))
                else:
                    return Response(util.error(self, data['data']['createCustomer']['message']))

            except Exception as e:
                return Response(util.error(self, "Something went wrong!", str(e)))
        else:
            return Response(util.error(self, "Invalid Data"))


class PaymentGatewayCustomerTokenAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # try:
        data = request.data
        user_id = data.get('user_id')
        gettokendata = GetPayemntGatewayServerToken()

        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            paymentgatewaycustomerobj = PaymentGatewayCustomer.objects.get(user_id=user_id)
            payload = {
                "query": "query GetCustomerToken($customerId: String!) { getCustomerToken (customerId:$customerId) { isSuccess,  value,  message} }",
                "operationName": "GetCustomerToken",
                "variables": {
                    "customerId": paymentgatewaycustomerobj.paymentgateway_id
                }
            }
            response = requests.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                data = json.loads(response.content)
                return Response(util.success(self, data))
            else:
                return Response(util.error(self, response.status_code))
        else:
            return Response(util.error(self, "Invalid Data"))
    # except Exception as e:
    #     return Response(util.error(self,"Something went wrong!", str(e)))


class PaymentGatewayCustomerAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            gettokendata = GetPayemntGatewayServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/core/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }
                payload = {
                    "query": "query GetCustomers($siteId:String!,) { customers(siteId:$siteId,pagination:$pagination) { isSuccess, message, data{customerId,status,firstName,lastName,emailAddress,subscriptions}}}",
                    "operationName": "GetCustomers",
                    "variables": {
                        "siteId": SITE_ID
                    }
                }
                try:
                    response = requests.post(url, headers=headers, json=payload)
                    print(response)
                    if response.status_code == 200:
                        data = json.loads(response.content)
                        return Response(data['data']['customers']['data'])
                    else:
                        return Response({"error": "Invalid Data"})
                except:
                    return Response({"error": "Invalid Data"})

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class GetUserDetailBasedOnPropertyId(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        propertyid = data.get("propertyid", "")
        print(propertyid)
        mupltiple_user_list_with_payment_gateway_id = []
        if PropertyPurchaseLead.objects.filter(property_id=propertyid).exists():
            leadsobj = PropertyPurchaseLead.objects.filter(property_id=propertyid).filter(purchase_status=2)

            # mupltiple_user_list_with_payment_gateway_id=[]
            gettokendata = GetPayemntGatewayServerToken()
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            print(leadsobj)
            for item in leadsobj:
                print(item)
                user_data = {}
                email = item.user_id.email
                full_name = item.user_id.first_name + ' ' + item.user_id.last_name

                payload = {
                    "query": "query GetCustomers($siteId: String!,$filter: FilterGQLInputType) { customers(siteId: $siteId, filter: $filter) { isSuccess, message, data { customerId, emailAddress,subscriptions}}}",
                    "operationName": "GetCustomers", "variables": {"siteId": SITE_ID, "filter": {"field": "emailAddress",
                                                                                                "operator": "Equal",
                                                                                                "value": email}}}

                # try:
                response = requests.post(url, headers=headers, json=payload)
                if response.status_code == 200:
                    data = json.loads(response.content)
                    try:
                        payment_gateway_customer_id = data['data']['customers']['data']['customerId']
                    except:
                        payment_gateway_customer_id = None

                    user_data['email'] = email
                    user_data['full_name'] = full_name
                    user_data['payment_gateway_customer_id'] = payment_gateway_customer_id

                    mupltiple_user_list_with_payment_gateway_id.append(user_data)
                    print(mupltiple_user_list_with_payment_gateway_id)
                    # return Response(util.success(self,"Success"))
                else:
                    return Response(util.error(self, "Invalid Data"))

                # except:
                #     return Response({"error": "Invalid Data"})
        return Response(util.success(self, mupltiple_user_list_with_payment_gateway_id))


class GetUserAndCustomerUserList(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        property_id = request.data.get('property_id')
        leadsobj = PropertyPurchaseLead.objects.filter(property_id=property_id)
        # Loop through the list of users and retrieve their corresponding subsbase_customer objects
        payload_list = []
        for lead in leadsobj:
            user = lead.user
            user_profile = UserProfileDetail.objects.get(user=user)
            try:
                payment_gateway_customer = PaymentGatewayCustomer.objects.get(user=user)
                customer_id = payment_gateway_customer.paymentgateway_id
                payement_gateway_customer_id = payment_gateway_customer.paymentgatewaycustomer_id
            except:
                customer_id = None
                payement_gateway_customer_id = None
            data = {
                "user_id": str(user.user_id),
                "user_first_name": user_profile.first_name,
                "user_last_name": user_profile.last_name,
                "user_email": user.primary_email,
                "customer_id": customer_id,
                "payement_gateway_customer_id": payement_gateway_customer_id,
            }
            payload_list.append(data)

        return Response(util.success(self, payload_list))


class GetUserList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payment_gateway_customer = PaymentGatewayCustomer.objects.all()
        return Response(util.success(self, {'payment_gateway_customer': payment_gateway_customer}))


class AllocateSubscriptionToUser(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        property_id = data.get('property_id', None)
        user_id = data.get('user_id', None)
        plancode = data.get('plancode')
        days = data.get('days', 0)

        obj_property = Property.objects.get(id=property_id)
        obj_payment_customer_customer = PaymentGatewayCustomer.objects.get(user_id=user_id)

        if NewSubscriptionData.objects.filter(paymentgatewaycustomerobj=obj_payment_customer_customer,
                                              planCode=plancode).exists():
            return Response(util.error(self, "User is already having this subscription plan"))

        else:
            if property_id is not None and user_id is not None:
                leadobj = PropertyPurchaseLead.objects.filter(property_id=property_id).filter(user_id=user_id)
                totalshares = 0
                for i in leadobj:
                    user_profile = UserProfileDetail.objects.get(user=i.user)
                    if i.number_of_shares_approved is not None and i.number_of_shares_approved != "":
                        totalshares += int(i.number_of_shares_approved)

                if gettokendata:
                    token = gettokendata['getApiToken']['value']
                    url = PAYMENT_BASE_URL + '/core/v2/graphql'
                    headers = {
                        'Authorization': 'Bearer ' + token,
                        'Content-Type': 'application/json',
                        'x-site-id': SITE_ID
                    }

                    payload = {
                        "operationName": "AssignPlanMutation",
                        "variables": {
                            "siteId": SITE_ID,
                            "customerId": obj_payment_customer_customer.paymentgateway_id,
                            "planCode": plancode,
                            "planQuantity": totalshares,
                            "addonsQuantity": None,
                            "version": "v2",
                            "infoFields": [],
                            "futureStart": {
                                "duration": days,
                                "unit": "Day"
                            },
                            "invoiceId": None,
                            "adminRequirements": {
                                "infoFields": [],
                                "addons": [],
                                "needPlanQuantity": False
                            }
                        },
                        "query": "mutation AssignPlanMutation($siteId: String!, $customerId: String!, $planCode: String!, $planQuantity: Long, $addonsQuantity: [KeyValuePairGQLInputType!], $infoFields: [CustomerInfoFieldGQLInputType!], $futureStart: IntervalGQLInputType, $invoiceId: String, $adminRequirements: AdminRequirementsGQLInputType, $version: String) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    subscriptions {\n      add(\n        planCode: $planCode\n        planQuantity: $planQuantity\n        addonsQuantity: $addonsQuantity\n        infoFields: $infoFields\n        futureStart: $futureStart\n        invoiceId: $invoiceId\n        adminRequirements: $adminRequirements\n        version: $version\n      ) {\n        isSuccess\n        message\n        value {\n          needCustomization\n          needPaymentMethod\n          needInfoFields\n          checkoutUrl\n        }\n      }\n    }\n  }\n}\n"
                    }

                try:
                    response = requests.post(url, headers=headers, json=payload)
                    data = json.loads(response.content)
                    if response.status_code == 200 and data['data']['customer']['subscriptions']['add']['isSuccess']:

                        payload = {
                            "operationName": "GetSubscriptions",
                            "variables": {
                                "siteId": SITE_ID,
                                "customerId": obj_payment_customer_customer.paymentgateway_id
                            },
                            "query": "query GetSubscriptions($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    status\n    subscriptions {\n      id\n      currency\n      quantity\n      status\n      startedOn\n      endedOn\n      futureStart\n      activeCoupon {\n        status\n        data {\n          billingCycleStartIndex\n          usageCount\n        }\n        couponCode {\n          code\n          coupon {\n            usageLimit\n            name\n            id\n          }\n        }\n      }\n      currentBillingCycleIndex\n      currentBillingCycleStart\n      currentBillingCycleEnd\n      currentBillingCycleId\n      plan {\n        planCode\n        id\n        name\n        data\n        description\n        pricingModel\n        billingType\n        billingModel\n        billingCycle {\n          duration\n          termLimit {\n            actionOnEnd\n            cycles\n          }\n          usageQuery {\n            endpoint\n            codes\n            method\n          }\n          unit\n        }\n        fixedPricing {\n          price\n        }\n        perUnitPricing {\n          pricePerUnit\n          unit\n          freeQuantity\n        }\n        variablePricing {\n          type\n          unit\n          tiers {\n            from\n            to\n            price\n          }\n        }\n        defaultCurrency {\n          code\n          displayText\n          symbol\n        }\n      }\n      addOns {\n        quantity\n        id\n        addOn {\n          name\n          description\n          status\n          code\n          billingCycle {\n            duration\n            unit\n          }\n          billingType\n          billingModel\n          pricingModel\n          fixedPricing {\n            price\n          }\n          perUnitPricing {\n            pricePerUnit\n            unit\n            freeQuantity\n          }\n          variablePricing {\n            type\n            unit\n            tiers {\n              from\n              to\n              price\n            }\n          }\n        }\n      }\n      pausingInfo {\n        timestamp\n        pausingDuration\n        remainingPeriodWhenPaused\n      }\n    }\n    subscriptionsSummary(to: \"2024-01-29T18:29:59.999Z\") {\n      nextPaymentDate\n      totalDuePayments\n      totalOverDuePayments\n      currency\n    }\n  }\n}\n"
                        }
                        try:
                            response = requests.post(url, headers=headers, json=payload)
                            data = json.loads(response.content)
                            if response.status_code == 200:
                                usersubscriptions = data['data']['customer']['subscriptions']
                                for item in usersubscriptions:
                                    if NewSubscriptionData.objects.filter(alocationid=item['id']):
                                        pass
                                    else:

                                        NewSubscriptionData.objects.create(
                                            paymentgatewaycustomerobj=obj_payment_customer_customer,
                                            propertyobj=obj_property,
                                            planCode=plancode,
                                            alocationid=item['id'],
                                            currentBillingCycleStart=item['currentBillingCycleStart'],
                                            currentBillingCycleEnd=item['currentBillingCycleEnd'],
                                            currentBillingCycleIndex=item['currentBillingCycleIndex'],
                                            plan=item['plan'],
                                            quantity=item['quantity'],
                                            startedOn=item['startedOn'],
                                            status=item['status'],
                                            currency=item['currency']
                                            )
                                        AllPaymentGatewayLog.objects.create(data=usersubscriptions)
                                return Response(util.success(self, {'usersub': usersubscriptions}))
                            else:
                                return Response(util.error(self, "Invalid Data2"))
                        except:
                            return Response(util.error(self, "Inavlid Data"))
                    else:
                        return Response(util.error(self, data))
                except Exception as e:
                    return Response(util.error(self, "Something went wrong!", str(e)))
            else:
                return Response(util.error(self, "Inavlid Data1"))


class GetAllPaymentGatewayCustomer(APIView):
    permission_classes = [IsAuthenticated]

    def get(request, self):
        obj_payment_gateway_customer = PaymentGatewayCustomer.objects.all()
        seralizer = PaymentGatewayCustomerSerializer(obj_payment_gateway_customer, many=True)
        return Response(util.success(self, seralizer.data))


class GetAllPaymentGatewaySubscription(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = {
                "operationName": "Plans",
                "variables": {
                    "siteId": SITE_ID,
                    "sorting": [
                        {
                            "field": "name",
                            "direction": "Ascending"
                        }
                    ]
                },
                "query": "query Plans($siteId: String!, $sorting: [SortingGQLInputType], $filter: FilterGQLInputType) {\n  plans(\n    siteId: $siteId\n    sorting: $sorting\n    filter: $filter\n  ) {\n    isSuccess\n    message\n    pagination {\n      page\n      perPage\n      totalRecords\n    }\n    data {\n      id\n      planCode\n      name\n      billingModel\n      billingType\n      pricingModel\n      fixedPricing {\n        price\n      }\n      perUnitPricing {\n        pricePerUnit\n        unit\n        freeQuantity\n      }\n      variablePricing {\n        type\n        unit\n        tiers {\n          from\n          to\n          price\n        }\n      }\n      status\n      defaultCurrency {\n        code\n      }\n      description\n      productName\n      invoiceName\n      accountingCode\n      effectiveStartDate\n      effectiveEndDate\n      setupFee\n      trialPeriod {\n        duration\n        requiresCreditCard\n        unit\n      }\n      billingCycle {\n        duration\n        termLimit {\n          actionOnEnd\n          cycles\n        }\n        unit\n      }\n    }\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['plans']['isSuccess']:
                    return Response(util.success(self, data['data']['plans']['data']))
                else:
                    return Response(util.error(self, "Something went Wrong!"))

            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Something went Wrong!"))


# get user having all subscription plans
class AllSubscriptionsPlans(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, ):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = {
                "operationName": "GetCustomer",
                "variables": {
                    "siteId": SITE_ID,
                    "customerId": data.get('customerid')
                },
                "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    status\n    subscriptions {\n      id\n      currency\n      quantity\n      status\n      startedOn\n      endedOn\n      currentBillingCycleIndex\n      currentBillingCycleStart\n      currentBillingCycleEnd\n      plan {\n        planCode\n        id\n        name\n        description\n        pricingModel\n        billingType\n        billingModel\n        billingCycle {\n          duration\n          termLimit {\n            actionOnEnd\n            cycles\n          }\n          usageQuery {\n            endpoint\n            codes\n            method\n          }\n          unit\n        }\n        fixedPricing {\n          price\n        }\n        perUnitPricing {\n          pricePerUnit\n          unit\n          freeQuantity\n        }\n        variablePricing {\n          type\n          unit\n          tiers {\n            from\n            to\n            price\n          }\n        }\n        defaultCurrency {\n          code\n          displayText\n          symbol\n        }\n      }\n      addOns {\n        quantity\n        id\n        addOn {\n          name\n          description\n          status\n          code\n          billingCycle {\n            duration\n            unit\n          }\n          billingType\n          billingModel\n          pricingModel\n          fixedPricing {\n            price\n          }\n          perUnitPricing {\n            pricePerUnit\n            unit\n            freeQuantity\n          }\n          variablePricing {\n            type\n            unit\n            tiers {\n              from\n              to\n              price\n            }\n          }\n        }\n      }\n      pausingInfo {\n        timestamp\n        pausingDuration\n        remainingPeriodWhenPaused\n      }\n    }\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200:
                    return Response(util.success(self, data['data']['customer']))
                else:
                    return Response(util.error(self, "Invalid Data"))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Inavlid Data"))


# Pause Subscription Plans
class PauseSubscriptionPlan(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "PauseSubscriptionWithIntervalMutation",
                "variables": {
                    "planSubscription": {
                        "siteId": SITE_ID,
                        "planSubscriptionId": data.get('planSubscriptionId'),
                        "interval": {
                            "unit": "day",
                            "duration": 10
                        }
                    }
                },
                "query": "mutation PauseSubscriptionWithIntervalMutation($planSubscription: PauseSubscriptionGQLInputType!) {\n  pauseSubscriptionWithInterval(planSubscription: $planSubscription) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                print(response)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['pauseSubscriptionWithInterval']['isSuccess']:

                    return Response(util.success(self, "Customer has been Pause Plan"))

                else:
                    return Response(util.error(self, data['data']['pauseSubscriptionWithInterval']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Inavlid Data"))


# Resume subscription Plan
class ResumeSubscriptionPlan(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "ResumeSubscription",
                "variables": {
                    "siteId": SITE_ID,
                    "planSubscriptionId": data.get('planSubscriptionId')
                },
                "query": "mutation ResumeSubscription($siteId: String!, $planSubscriptionId: String!) {\n  resumeSubscription(siteId: $siteId, planSubscriptionId: $planSubscriptionId) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                print(response)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['resumeSubscription']['isSuccess']:

                    return Response(util.success(self, "Resume Subscription Plan"))
                else:
                    return Response(util.error(self, data['data']['resumeSubscription']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Inavlid Data"))


# Immediate Cancle Subscription Plans
class ImmediatelyCancelSubscriptionPlan(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "CancelSubscription",
                "variables": {
                    "siteId": SITE_ID,
                    "planSubscriptionId": data.get('planSubscriptionId'),
                    "immediateCancellation": True
                },
                "query": "mutation CancelSubscription($siteId: String!, $planSubscriptionId: String!, $immediateCancellation: Boolean!) {\n  cancelSubscription(\n    siteId: $siteId\n    planSubscriptionId: $planSubscriptionId\n    immediateCancellation: $immediateCancellation\n  ) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                print(response)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['cancelSubscription']['isSuccess']:

                    return Response(util.success(self, "Immediately Cancelled Plan"))
                else:
                    return Response(util.error(self, data['data']['cancelSubscription']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Inavlid Data"))


# End of Billing Cycles Cancle Subscription Plans
class EndofBillingCyclesCancelSubscriptionPlans(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "CancelSubscription",
                "variables": {
                    "siteId": SITE_ID,
                    "planSubscriptionId": data.get('planSubscriptionId'),
                    "immediateCancellation": False
                },
                "query": "mutation CancelSubscription($siteId: String!, $planSubscriptionId: String!, $immediateCancellation: Boolean!) {\n  cancelSubscription(\n    siteId: $siteId\n    planSubscriptionId: $planSubscriptionId\n    immediateCancellation: $immediateCancellation\n  ) {\n    isSuccess\n    message\n  }\n}\n"
            }
            # try:
            response = requests.post(url, headers=headers, json=payload)
            print(response)
            data = json.loads(response.content)
            if response.status_code == 200 and data['data']['cancelSubscription']['isSuccess']:

                return Response(util.success(self, "End of Billing Cycles Canclled Subscription Plans"))
            else:
                return Response(util.error(self, data['data']['cancelSubscription']['message']))
            # except Exception as e:
            #     return Response(util.error(self,"Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Inavlid Data"))


# Adhoc Incoices
class CreateDraftInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            email = data.get('email', '')
            property_id = data.get('property_id', '')
            userobj = User.objects.get(primary_email=email)
            userprofileobj = UserProfileDetail.objects.get(user=userobj)
            if property_id:
                propertyobj = Property.objects.get(id=property_id)
            else:
                propertyobj = None

            obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=userobj.user_id)
            customerId = obj_payment_gateway_customer.paymentgatewaycustomer_id
            billedOn = data.get('InvoiceDate', '')
            dueOn = data.get('dueDate', '')
            comments = data.get('comments', '')
            currency = data.get('currency', '')
            lineItems = data.get('lineItems', [])
            discounts = data.get('discounts', [])
            taxes = data.get('taxes', [])
            extraFees = data.get('extraFees', [])
            billingInfo = {"email": email, "lastName": userprofileobj.last_name, "firstName": userprofileobj.first_name}
            # billingInfo={"email":email}

            gettokendata = GetPayemntGatewayServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/core/v2/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }
                payload = {
                    "operationName": "CreateDraftInvoice",
                    "variables": {
                        "siteId": SITE_ID,
                        "draftInvoice": {
                            "customerId": customerId,
                            "billedOn": billedOn,
                            "dueOn": dueOn,
                            "billingInfo": billingInfo,

                            "details": {
                                "terms": None,
                                "currency": currency,
                                "lineItems": lineItems,
                                "discounts": discounts,
                                "taxes": taxes,
                                "extraFees": extraFees,
                            },
                            "data": None
                        }
                    },
                    "query": "mutation CreateDraftInvoice($siteId: String!, $draftInvoice: DraftInvoiceGQLInputType!) {\n  draftInvoices(siteId: $siteId) {\n    create(draftInvoice: $draftInvoice) {\n      isSuccess\n      message\n      value {\n        id\n      }\n    }\n  }\n}\n"
                }

                try:
                    response = requests.post(url, headers=headers, json=payload)
                    data = json.loads(response.content)
                    if response.status_code == 200:
                        # draft_invoice_id = data['data']['draftInvoices']['value']['id']
                        draft_invoice_id = data['data']['draftInvoices']['create']['value']['id']

                        if draft_invoice_id:
                            adhocinvoiceobj = AddhocInvoice.objects.create(user_id=userobj,
                                                                           property_id=propertyobj,
                                                                           billedOn=billedOn,
                                                                           dueOn=dueOn,
                                                                           PaymentGatewayDraftId=draft_invoice_id,
                                                                           comments=comments, currency=currency.upper()
                                                                           )
                        else:
                            return Response(util.error(self, "Invalid data: 'value' field not found"))

                        for item in lineItems:
                            LineItem.objects.create(addhocInvoice_id=adhocinvoiceobj, quantity=item['quantity'],
                                                    unitPrice=item['unitPrice'], item=item['item'])

                        for item in taxes:
                            ExtraCharges.objects.create(AddhocInvoice_id=adhocinvoiceobj,
                                                        description=item['description'],
                                                        amount=item['amount'],
                                                        amounttype=item['definition']['type'],
                                                        # Use integer index to access list item
                                                        value=item['definition']['value'])
                        for item in discounts:
                            Discount.objects.create(AddhocInvoice_id=adhocinvoiceobj,
                                                    description=item['description'],
                                                    amount=(item['amount']) * (-1),
                                                    amounttype=item['definition']['type'],
                                                    # Use integer index to access list item
                                                    value=item['definition']['value'])
                        payload2 = {
                            "operationName": "DraftInvoice",
                            "variables": {
                                "siteId": SITE_ID,
                                "draftInvoiceId": draft_invoice_id
                            },
                            "query": "query DraftInvoice($siteId: String!, $draftInvoiceId: String!) {\n  draftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    id\n    billedOn\n    createdOn\n    dueOn\n    billingInfo {\n      additionalInfo\n      address {\n        countryCode\n        city\n        province\n        postalCode\n        line1\n        line2\n      }\n      name\n    }\n    details {\n      currency\n      comments\n      header\n      footer\n      lineItems {\n        item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n        data\n      }\n      discounts {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      extraFees {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      paymentDetails\n      terms\n    }\n    siteId\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n      firstName\n      lastName\n      status\n      emailAddress\n    }\n    data\n  }\n}\n"
                        }
                        response2 = requests.post(url, headers=headers, json=payload2)
                        data2 = json.loads(response2.content)

                        if response2.status_code == 200:
                            adhocinvoiceobj.subtotal = data2['data']['draftInvoice']['subTotal']
                            adhocinvoiceobj.total = data2['data']['draftInvoice']['total']

                            adhocinvoiceobj.save()

                        return Response(util.success(self, data2))
                    else:
                        return Response(util.error(self, f"invalid data {response.content}"))
                except Exception as e:
                    return Response(util.error(self, "Inavlid Data", str(e)))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class ValidateDraftInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            AddhocInvoiceObj = AddhocInvoice.objects.get(id=data.get('AddhocInvoiceId', ''))
            draftInvoiceId = AddhocInvoiceObj.PaymentGatewayDraftId
            billedOn = str(AddhocInvoiceObj.billedOn)
            billedOn = datetime.strptime(billedOn, "%Y-%m-%d %H:%M:%S%z")
            billedOn = billedOn.strftime("%Y-%m-%dT%H:%M:%S")
            dueOn = str(AddhocInvoiceObj.dueOn)
            dueOn = datetime.strptime(dueOn, "%Y-%m-%d %H:%M:%S%z")
            dueOn = dueOn.strftime("%Y-%m-%dT%H:%M:%S")
            # plan_status=data.get('plan_status','False')
            gettokendata = GetPayemntGatewayServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/core/v2/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }

                payload = {
                    "operationName": "CreateInvoiceFromDraft",
                    "variables": {
                        "siteId": SITE_ID,
                        "invoiceFromDraft": {
                            "draftInvoiceId": draftInvoiceId,
                        }
                    },
                    "query": "mutation CreateInvoiceFromDraft($siteId: String!, $invoiceFromDraft: InvoiceFromDraftGQLInputType!) {\n  invoice(siteId: $siteId) {\n    createFromDraft(invoiceFromDraft: $invoiceFromDraft) {\n      isSuccess\n      message\n    }\n  }\n}\n"
                }

                try:
                    response = requests.post(url, headers=headers, json=payload)
                    print(response.content)
                    data = json.loads(response.content)
                    if response.status_code == 200 and data['data']["invoice"]['createFromDraft']['isSuccess']:

                        payload = {
                            "operationName": "GetInvoice",
                            "variables": {
                                "siteId": SITE_ID,
                                "invoiceId": draftInvoiceId
                            },
                            "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    data\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
                        }
                        response = requests.post(url, headers=headers, json=payload)
                        data = json.loads(response.content)
                        AddhocInvoiceObj.invoicenumber = data['data']['invoice']['number']
                        AddhocInvoiceObj.is_validated = True
                        AddhocInvoiceObj.save()

                        AddhocInvoiceObj.plan_status = True
                        AddhocInvoiceObj.save()
                        return Response(util.success(self, "Draft Invoice Validated"))
                    else:
                        return Response(util.error(self, data['data']["invoice"]['createFromDraft']['message']))
                except Exception as e:
                    return Response(util.error(self, "Something Went Wrong!", str(e)))
            else:
                return Response(util.error(self, "Token Not Received"))
        except Exception as e:
            return Response(util.error(self, "Something Went Wrong!", str(e)))


# Get Data Direct From Payment Gateway with pagination
class GetAllDraftInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        page_no = data.get("page_no", 1)
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "Invoices",
                "variables": {
                    "siteId": SITE_ID,
                    "pagination": {
                        "perPage": 15,
                        "page": page_no
                    },
                    "sorting": [
                        {
                            "field": "dueOn",
                            "direction": "Descending"
                        }
                    ]
                },
                "query": "query Invoices($siteId: String!, $pagination: PaginationGQLInputType, $sorting: [SortingGQLInputType], $filter: FilterGQLInputType) {\n  draftInvoices(\n    siteId: $siteId\n    pagination: $pagination\n    sorting: $sorting\n    filter: $filter\n  ) {\n    isSuccess\n    message\n    pagination {\n      page\n      perPage\n      totalRecords\n    }\n    data {\n      id\n      billedOn\n      createdOn\n      dueOn\n      details {\n        currency\n      }\n      total\n      customer {\n        fullName\n        manualPayment\n        paymentMethods {\n          type\n        }\n      }\n    }\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['draftInvoices']['isSuccess']:
                    return Response(util.success(self, data['data']['draftInvoices']))
                else:
                    return Response(util.error(self, data['data']['draftInvoices']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


class GetAllValidatedInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        page_no = data.get("page_no", 1)
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "Invoices",
                "variables": {
                    "siteId": SITE_ID,
                    "pagination": {
                        "perPage": 15,
                        "page": page_no
                    },
                    "sorting": [
                        {
                            "field": "billedOn",
                            "direction": "Descending"
                        }
                    ]
                },
                "query": "query Invoices($siteId: String!, $pagination: PaginationGQLInputType, $sorting: [SortingGQLInputType], $filter: FilterGQLInputType) {\n  invoices(\n    siteId: $siteId\n    pagination: $pagination\n    sorting: $sorting\n    filter: $filter\n  ) {\n    isSuccess\n    message\n    pagination {\n      page\n      perPage\n      totalRecords\n    }\n    data {\n      id\n      dueOn\n      billedOn\n      details {\n        currency\n      }\n      number\n      status\n      total\n      customer {\n        fullName\n        manualPayment\n        paymentMethods {\n          type\n        }\n      }\n    }\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['invoices']['isSuccess']:
                    return Response(util.success(self, data['data']['invoices']))
                else:
                    return Response(util.error(self, data['data']['invoices']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


# Partment
class GetAllAddhocInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_id = request.GET.get('user_id')
        if user_id:
            addocinvoicobj = AddhocInvoice.objects.filter(user_id=user_id).filter(is_validated=False).order_by('-id')
            serializer = AddhocInvoiceSerializer(addocinvoicobj, many=True)  # total ammount with taxes
            return Response(util.success(self, serializer.data))
        else:
            addocinvoicobj = AddhocInvoice.objects.all().filter(is_validated=False).order_by('-id')
            serializer = AddhocInvoiceSerializer(addocinvoicobj, many=True)  # total ammount with taxes
            return Response(util.success(self, serializer.data))


class GetAddhocInvoiceById(APIView):
    def get(self, request, id):
        try:
            addhocinvoice_obj = AddhocInvoice.objects.get(id=id)
            serializer = AdhocInvoiceSerilaizerWithAllData(addhocinvoice_obj)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            print(e)  # Print the actual exception for debugging purposes
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Update Data to Payment Gateway as well as in PartmentDB
class UpdateAdhocInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        addocid = data.get('addocid')
        adhocinvoiceobj = AddhocInvoice.objects.get(id=addocid)
        billedOn = data.get('InvoiceDate', '')
        dueOn = data.get('dueOn', '')
        comments = data.get('comments', '')
        currency = data.get('currency', '')
        lineItemsforparent = data.get('lineItems', [])
        lineItemsforpaymentgateway = []
        discounts = data.get('discounts', [])
        discountsforpaymentgateway = []
        taxesforparent = data.get('taxes', [])
        taxtesforpaymentgateway = []

        # Remove id from line items
        for item in lineItemsforparent:
            lineItemsforpaymentgateway.append({
                'item': item['item'],
                'quantity': item['quantity'],
                'unitPrice': item['unitPrice'],
                "total": float(item['total']),
                "data": "null"
            })

        # Remove id from taxes
        for item in discounts:
            discountsforpaymentgateway.append({
                "order": 0,
                'description': item['description'],
                'amount': item['amount'],
                'definition': item['definition']  #
            })

        # Remove id from taxes
        for item in taxesforparent:
            taxtesforpaymentgateway.append({
                "order": 0,
                'description': item['description'],
                'amount': item['amount'],
                'definition': item['definition']  #
            })

        extraFees = data.get('extraFees', [])
        userobj = User.objects.get(user_id=adhocinvoiceobj.user_id)
        userprofileobj = UserProfileDetail.objects.get(user=userobj)
        billingInfo = {
            "email": userobj.primary_email,
            "lastName": userprofileobj.last_name,
            "firstName": userprofileobj.first_name
        }

        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/v2/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = {
                "operationName": "UpdateDraftInvoice",
                "variables": {
                    "siteId": SITE_ID,
                    "draftInvoiceId": adhocinvoiceobj.PaymentGatewayDraftId,
                    "draftInvoice": {
                        "billedOn": billedOn,
                        "dueOn": dueOn,
                        "billingInfo": billingInfo,  #
                        "details": {
                            "terms": None,
                            "comments": comments,
                            "header": "",
                            "footer": "",
                            "currency": currency.lower(),
                            "lineItems": lineItemsforpaymentgateway,  #
                            "discounts": discountsforpaymentgateway,  #
                            "taxes": taxtesforpaymentgateway,
                            "extraFees": extraFees,
                        },
                        "data": None  #
                    }
                },
                "query": "mutation UpdateDraftInvoice($siteId: String!, $draftInvoiceId: String!, $draftInvoice: DraftInvoiceGQLInputType!) {\n  draftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    update(draftInvoice: $draftInvoice) {\n      isSuccess\n      message\n    }\n  }\n}\n"

            }

            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
            except Exception as e:
                return Response(util.error(self, "Something Went Wrong!", str(e)))

            if response.status_code == 200 and data['data']['draftInvoice']['update']['isSuccess']:

                try:
                    # delete lineitems, taxes, discounts
                    adhocinvoiceobj.lineitem_set.all().delete()
                    ExtraCharges.objects.filter(AddhocInvoice_id=adhocinvoiceobj).delete()
                    Discount.objects.filter(AddhocInvoice_id=adhocinvoiceobj).delete()
                    payload = {
                        "operationName": "DraftInvoice",
                        "variables": {
                            "siteId": SITE_ID,
                            "draftInvoiceId": adhocinvoiceobj.PaymentGatewayDraftId
                        },
                        # "query": "query DraftInvoice($siteId: String!, $draftInvoiceId: String!) {\n  draftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    id\n    billedOn\n    createdOn\n    dueOn\n    details {\n      currency\n      billingInfo {\n        additionalInfo\n        address {\n          countryCode\n          city\n          province\n          postalCode\n          line1\n          line2\n        }\n        name\n      }\n      comments\n      header\n      footer\n      lineItems {\n        item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n        data\n      }\n      discounts {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      extraFees {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      paymentDetails\n      terms\n    }\n    siteId\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n      status\n      emailAddress\n      address {\n        city\n        line1\n        line2\n        province\n      }\n    }\n    data\n  }\n}\n"
                        "query": "query DraftInvoice($siteId: String!, $draftInvoiceId: String!) {\n  draftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    id\n    billedOn\n    createdOn\n    dueOn\n       billingInfo {\n        additionalInfo\n        address {\n          countryCode\n          city\n          province\n          postalCode\n          line1\n          line2\n        }\n        name\n      }\n      details {\n      currency\n      comments\n      header\n      footer\n      lineItems {\n        item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n        data\n      }\n      discounts {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      extraFees {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      paymentDetails\n      terms\n    }\n    siteId\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n      status\n      emailAddress\n      address {\n        city\n        line1\n        line2\n        province\n      }\n    }\n    data\n  }\n}\n"
                    }

                    response = requests.post(url, headers=headers, json=payload)
                    response_content = response.content.decode('utf-8')
                    # # data = json.loads(response.content)
                    data = json.loads(response_content)

                    if response.status_code == 200:
                        adhocinvoiceobj.billedOn = data['data']['draftInvoice']['billedOn']
                        adhocinvoiceobj.dueOn = data['data']['draftInvoice']['dueOn']
                        adhocinvoiceobj.comments = data['data']['draftInvoice']['details']['comments']
                        adhocinvoiceobj.currency = data['data']['draftInvoice']['details']['currency']
                        adhocinvoiceobj.subtotal = data['data']['draftInvoice']['subTotal']
                        adhocinvoiceobj.total = data['data']['draftInvoice']['total']
                        adhocinvoiceobj.save()

                        lineitem = data['data']['draftInvoice']['details']['lineItems']
                        discount = data['data']['draftInvoice']['details']['discounts']
                        tax = data['data']['draftInvoice']['details']['taxes']

                        LineItem.objects.bulk_create([
                            LineItem(addhocInvoice_id=adhocinvoiceobj, item=item['item'], quantity=item['quantity'],
                                     unitPrice=item['unitPrice'])
                            for item in lineitem
                        ])

                        Discount.objects.bulk_create([
                            Discount(AddhocInvoice_id=adhocinvoiceobj, description=item['description'],
                                     amount=item['amount'], amounttype=item['definition']['type'],
                                     value=item['definition']['value'])
                            for item in discount
                        ])

                        ExtraCharges.objects.bulk_create([
                            ExtraCharges(AddhocInvoice_id=adhocinvoiceobj, description=item['description'],
                                         amount=item['amount'], amounttype=item['definition']['type'],
                                         value=item['definition']['value'])
                            for item in tax
                        ])
                        return Response(util.success(self, "Ad-hoc Invoice Updated Successfullly."))

                    else:
                        return Response(util.success(self, "Invalid Response"))

                except Exception as e:
                    return Response(util.error(self, "Something Went Wrong!", str(e)))

            else:
                return Response(util.error(self, "Bad Response From Payment Gateway!"))
        else:
            return Response(util.error(self, "Invalid Data"))


# Delete Data to Payment Gateway as well as in PartmentDB
class DeleteDraftInvoice(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        addhocinvoiceid = data.get('id')
        addhocinvoiceobj = AddhocInvoice.objects.get(id=addhocinvoiceid)

        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "DeleteDraftInvoiceMutation",
                "variables": {
                    "siteId": SITE_ID,
                    "draftInvoiceId": addhocinvoiceobj.PaymentGatewayDraftId
                },
                "query": "mutation DeleteDraftInvoiceMutation($siteId: String!, $draftInvoiceId: String!) {\n  deleteDraftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['deleteDraftInvoice']['isSuccess']:
                    addhocinvoiceobj.delete()
                    return Response(util.success(self, "Invoice Deleted Successfullly"))
                else:
                    return Response(util.error(self, data['data']['deleteDraftInvoice']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


class AllLineItemsAndExtraChanges(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        AddhocInvoiceid = request.GET.get('AddhocInvoiceid')
        # Retrieve LineItem and ExtraCharges objects related to AddhocInvoiceid
        # try:
        addhocinvoiceobj = AddhocInvoice.objects.get(id=AddhocInvoiceid)
        lineitemobj = LineItem.objects.filter(addhocInvoice_id=AddhocInvoiceid)
        extrachargesobj = ExtraCharges.objects.filter(AddhocInvoice_id=AddhocInvoiceid)
        discountobj = Discount.objects.filter(AddhocInvoice_id=AddhocInvoiceid)
        # customerobj=AddhocInvoice.objects.filter(user_id=AddhocInvoiceid)
        customerobj = User.objects.get(user_id=addhocinvoiceobj.user_id.user_id)
        user_profile = UserProfileDetail.objects.get(user=customerobj)

        # find total lineitems in customer
        totallineitems = sum(float(lineitem_obj.unitPrice) * lineitem_obj.quantity for lineitem_obj in lineitemobj)

        lineitem_data = LineItemSerializer(lineitemobj, many=True).data
        extracharges_data = ExtraChargesSerializer(extrachargesobj, many=True).data
        addhoc_invoice_data = AddhocInvoiceSerializer(addhocinvoiceobj).data
        discount_data = DiscountSerializer(discountobj, many=True).data
        customerobj_data = UserDetailSerializer(customerobj).data

        data = {
            'addocinvoices': addhoc_invoice_data,
            'lineitems': lineitem_data,
            'extracharges': extracharges_data,
            'discount': discount_data,
            'customerdata': customerobj_data,
            'total': totallineitems,
            "user_first_name": user_profile.first_name,
            "user_last_name": user_profile.last_name,
        }
        return Response(util.success(self, data))
        # except Exception as e:
        # return Response(util.error(self,"Something went Wrong!", str(e)))


# Get all validated True addoc invoice
class GetAllValidatedInvoiceTrue(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            if user_id:
                userobj = User.objects.get(user_id=user_id)
                obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=user_id)
                customerId = obj_payment_gateway_customer.paymentgateway_id
                addocinvoicobj = AddhocInvoice.objects.filter(user_id=user_id).filter(is_validated=True).order_by('-id')
                adhocinvoiceidunpaidlist = addocinvoicobj.exclude(status="Paid").exclude(status="Void")
                gettokendata = GetPayemntGatewayServerToken()
                if gettokendata:
                    token = gettokendata['getApiToken']['value']
                    url = PAYMENT_BASE_URL + '/core/graphql'
                    headers = {
                        'Authorization': 'Bearer ' + token,
                        'Content-Type': 'application/json',
                        'x-site-id': SITE_ID
                    }

                for item in adhocinvoiceidunpaidlist:
                    payload = {
                        "operationName": "GetInvoice",
                        "variables": {
                            "siteId": SITE_ID,
                            "invoiceId": item.PaymentGatewayDraftId
                        },
                        "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
                    }
                    try:
                        response = requests.post(url, headers=headers, json=payload)
                        data = json.loads(response.content)
                        if response.status_code == 200:
                            item.status = data['data']['invoice']['status']
                            item.save()
                        else:
                            pass
                    except:
                        pass

                payload = {
                    "operationName": "GetCustomer",
                    "variables": {
                        "siteId": SITE_ID,
                        "customerId": customerId
                    },
                    "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    invoices {\n      id\n      billedOn\n      dueOn\n      details {\n        currency\n      }\n      number\n      status\n      total\n    }\n  }\n}\n"
                }

                try:
                    response = requests.post(url, headers=headers, json=payload)
                    data = json.loads(response.content)
                    if response.status_code == 200:
                        invoice = data['data']['customer']['invoices']
                        for item in invoice:
                            try:
                                AddhocInvoice.objects.get(PaymentGatewayDraftId=item['id'])
                            except:
                                payload2 = {
                                    "operationName": "GetInvoice",
                                    "variables": {
                                        "siteId": SITE_ID,
                                        "invoiceId": item['id']
                                    },
                                    "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    data\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
                                }
                                response = requests.post(url, headers=headers, json=payload2)
                                data = json.loads(response.content)
                                adhocobj = AddhocInvoice.objects.create(user_id=userobj,
                                                                        billedOn=data['data']['invoice']['billedOn'],
                                                                        dueOn=data['data']['invoice']['dueOn'],
                                                                        PaymentGatewayDraftId=data['data']['invoice'][
                                                                            'id'],
                                                                        invoicenumber=data['data']['invoice']['number'],
                                                                        comments="Subscription",
                                                                        is_validated=True,
                                                                        subtotal=data['data']['invoice']['subTotal'],
                                                                        total=data['data']['invoice']['total'],
                                                                        status=data['data']['invoice']['status'],
                                                                        currency='egp'
                                                                        )

                                for item1 in data['data']['invoice']['details']['lineItems']:
                                    LineItem.objects.create(addhocInvoice_id=adhocobj, item=item1['item'],
                                                            quantity=item1['quantity'], unitPrice=item1['unitPrice'])

                                if data['data']['invoice']['details']['taxes']:
                                    for item1 in data['data']['invoice']['details']['taxes']:
                                        ExtraCharges.objects.create(AddhocInvoice_id=adhocobj,
                                                                    description=item1["description"],
                                                                    amount=item1["amount"],
                                                                    amounttype=item1["definition"]["type"],
                                                                    value=item1["definition"]["value"])

                        addocinvoicobj = AddhocInvoice.objects.filter(user_id=user_id).filter(
                            is_validated=True).order_by('-id')
                        serializer = AddhocInvoiceSerializer(addocinvoicobj, many=True)
                        return Response(util.success(self, serializer.data))
                    else:
                        return Response(util.error(self, "Something Went Wrong!"))
                except Exception as e:
                    return Response(util.error(self, "Something went wrong!"))
            else:
                addocinvoicobj = AddhocInvoice.objects.all().filter(is_validated=True).order_by('-id')
                serializer = AddhocInvoiceSerializer(addocinvoicobj, many=True)
                return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Send Payment Link to AddhocInvoice user
class SendPaymentlink(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        addhocinvoiceid = data.get('addhocinvoiceid')
        addhocinvoiceobj = AddhocInvoice.objects.get(id=addhocinvoiceid)

        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = {
                "operationName": "SendInvoicePaymentLink",
                "variables": {
                    "siteId": SITE_ID,
                    "invoiceId": addhocinvoiceobj.PaymentGatewayDraftId
                },
                "query": "mutation SendInvoicePaymentLink($siteId: String!, $invoiceId: String!) {\n sendInvoicePaymentLink(siteId: $siteId, invoiceId: $invoiceId) {\n isSuccess\n message\n }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['sendInvoicePaymentLink']['isSuccess']:
                    return Response(util.success(self, "Invoice Mail Send Successfullly"))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


# Send Payment Link to AddhocInvoice user
class SendPdfLink(APIView):
    def post(self, request):
        data = request.data
        addhocinvoiceid = data.get('id')
        addhocinvoiceobj = AddhocInvoice.objects.get(id=addhocinvoiceid)
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = "https://api.subsbase.io/exporter/invoices"
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = [addhocinvoiceobj.PaymentGatewayDraftId]
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)

                if response.status_code == 200:
                    return Response(util.success(self, data))

                else:
                    return Response(util.error(self, "Invalid Data1"))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


class GetInvoiceBasedOnProperty(APIView):
    def get(self, request):
        try:
            propertyid = request.GET.get("property_id", '')
            invoiceobj = Invoice.objects.filter(property_id=propertyid).order_by('-id')
            serializer = InvoiceSerializer(invoiceobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class GetInvoiceBasedOnUser(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get("user_id", '')
            # Updated to use new User model - user_id should be UUID string
            property_idlist = PropertyPurchaseLead.objects.filter(user_id=user_id).values_list('property_id',
                                                                                                flat=True)
            invoiceobj = Invoice.objects.filter(property_id__in=property_idlist)
            serializer = InvoiceSerializer(invoiceobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get all coupons from Payment gateway
class GetCouponsFromPaymentGateway(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        page_no = data.get('page_no', 1)
        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "Coupons",
                "variables": {
                    "siteId": SITE_ID,
                    "pagination": {
                        "perPage": 10,
                        "page": page_no
                    },
                    "sorting": [
                        {
                            "field": "name",
                            "direction": "Ascending"
                        }
                    ]
                },
                "query": "query Coupons($siteId: String!, $pagination: PaginationGQLInputType, $sorting: [SortingGQLInputType],$filter:FilterGQLInputType) {\n coupons(\n siteId: $siteId\n pagination: $pagination\n sorting: $sorting\n filter: $filter\n ){\n isSuccess\n message\n pagination {\n page\n perPage\n totalRecords\n }\n data {\n id\n name\n type\n value\n status\n couponCodes {\n code\n redemptionCount\n }\n }\n }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200:
                    return Response(util.success(self, data['data']['coupons']))
                else:
                    return Response(util.error(self, data['data']['coupons']['message']))

            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))

    # delete couopns


class DeleteCoupons(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        couponid = data.get('couponid')

        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "DeleteCouponMutation",
                "variables": {
                    "siteId": SITE_ID,
                    "couponId": couponid
                },
                "query": "mutation DeleteCouponMutation($siteId: String!, $couponId: String!) {\n  deleteCoupon(siteId: $siteId, couponId: $couponId) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                if response.status_code == 200 and data['data']['deleteCoupon']['isSuccess']:

                    return Response(util.success(self, "Coupon Deleted Successfullly"))
                else:
                    return Response(util.error(self, data['data']['deleteCoupon']['message']))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


# get creadit debit amount per user
class GetCreaditDebitAmount(APIView):
    def get(self, request):
        property_id = request.GET.get('property_id')
        start_year = datetime.strptime(request.GET.get('start_year'), "%m/%Y")
        end_year = datetime.strptime(request.GET.get('end_year'), "%m/%Y")
        plancode = request.GET.get('plancode')
        property = Property.objects.get(id=property_id)
        # totalshares = property.shares
        # soldshares = property.sold_share
        totalshares = 0
        soldshares = 0

        # user_list_id=PropertyPurchaseLead.objects.filter(property_id=property_id, req_status="approved").values_list('user_id',flat=True)
        user_list_id = PropertyPurchaseLead.objects.filter(property_id=property_id, purchase_status=2).values_list(
            'user_auth_id', flat=True)

        # SubsbaseCustomerobj=SubsbaseCustomer.objects.filter(user_id__in = user_list_id)
        # serializer = SubsbaseCustomerserializer(SubsbaseCustomerobj,context={'plan_code': plancode} ,many=True)

        totalamount = 0
        newsubscriptionobj = NewSubscriptionData.objects.filter(propertyobj=property, planCode=plancode,
                                                                currentBillingCycleStart__gte=start_year,
                                                                currentBillingCycleStart__lte=end_year)
        totalindex = 0
        for item in newsubscriptionobj:
            totalindex += int(item.currentBillingCycleIndex)

        invoiceobj = Invoice.objects.filter(property_id=property_id, billing_month__gte=start_year,
                                            billing_month__lte=end_year)
        invoices = {}
        total_bill = 0
        per_head_amount = 0
        for invoice in invoiceobj:
            invoices[invoice.id] = invoice.billing_amount
            total_bill += float(invoice.billing_amount)
            per_head_amount = total_bill / totalshares
            print(per_head_amount)
            print(invoices)

        gettokendata = GetPayemntGatewayServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }

            payload = {
                "operationName": "GetPlan",
                "variables": {
                    "planCode": "maintenance-fees-500",
                    "siteId": SITE_ID
                },
                "query": "query GetPlan($siteId: String!, $planCode: String!) {\n  plan(siteId: $siteId, planCode: $planCode) {\n    id\n    data\n    planCode\n    name\n    billingModel\n    billingType\n    hostedPageUrl\n    pricingModel\n    displaySettings\n    discountedFrom\n    hasActiveSubscribers\n    data\n    planPausingDurations {\n      id\n      displayText\n      pausingValue {\n        unit\n        duration\n      }\n    }\n    planFutureStarts {\n      id\n      displayText\n      interval {\n        unit\n        duration\n      }\n    }\n    fixedPricing {\n      price\n      displayCurrencyConversion\n      taxes {\n        name\n        type\n        value\n      }\n      extraFees {\n        name\n        type\n        value\n        rule {\n          name\n          operation\n          key\n          value\n          valueType\n          operands {\n            name\n            operation\n            key\n            value\n            valueType\n          }\n        }\n      }\n    }\n    perUnitPricing {\n      pricePerUnit\n      unit\n      freeQuantity\n      displayCurrencyConversion\n      taxes {\n        name\n        type\n        value\n      }\n      extraFees {\n        name\n        type\n        value\n        rule {\n          name\n          operation\n          key\n          value\n          valueType\n          operands {\n            name\n            operation\n            key\n            value\n            valueType\n          }\n        }\n      }\n      rules {\n        values {\n          label\n          value\n        }\n        min\n        max\n        step\n      }\n    }\n    variablePricing {\n      type\n      unit\n      displayCurrencyConversion\n      taxes {\n        name\n        type\n        value\n      }\n      extraFees {\n        name\n        type\n        value\n        rule {\n          name\n          operation\n          key\n          value\n          valueType\n          operands {\n            name\n            operation\n            key\n            value\n            valueType\n          }\n        }\n      }\n      tiers {\n        from\n        to\n        price\n      }\n      rules {\n        values {\n          label\n          value\n        }\n        min\n        max\n        step\n      }\n    }\n    status\n    defaultCurrency {\n      code\n      displayText\n      symbol\n    }\n    displayCurrency {\n      code\n      displayText\n      symbol\n    }\n    description\n    imageUrl\n    productName\n    invoiceName\n    accountingCode\n    effectiveStartDate\n    effectiveEndDate\n    setupFee\n    trialPeriod {\n      duration\n      requiresCreditCard\n      unit\n    }\n    billingCycle {\n      duration\n      termLimit {\n        actionOnEnd\n        cycles\n      }\n      unit\n      dueInvoiceDueSettings {\n        duration\n        unit\n        action\n      }\n      earlyInvoiceCreationSettings {\n        duration\n        unit\n      }\n      usageQuery {\n        codes\n        method\n        endpoint\n        customHeaders\n      }\n    }\n    changeLog {\n      by\n      description\n      id\n      timestamp\n    }\n    infoFields {\n      name\n      label\n      type\n      validation\n      required\n      editable\n    }\n    planRules {\n      maxTotalAddonsQuantity\n      exactTotalAddonsQuantity\n    }\n    addOns {\n      name\n      data\n      code\n      billingModel\n      description\n      imageUrl\n      status\n      displaySettings\n      billingCycle {\n        duration\n        unit\n      }\n      billingType\n      pricingModel\n      fixedPricing {\n        price\n        required\n      }\n      perUnitPricing {\n        pricePerUnit\n        unit\n        freeQuantity\n        rules {\n          values {\n            label\n            value\n          }\n          min\n          max\n          step\n        }\n      }\n      variablePricing {\n        type\n        unit\n        tiers {\n          from\n          to\n          price\n        }\n        rules {\n          values {\n            label\n            value\n          }\n          min\n          max\n          step\n        }\n      }\n    }\n    dunningProfile {\n      id\n      name\n    }\n  }\n}\n"
            }
            # try:
            response = requests.post(url, headers=headers, json=payload)
            data = json.loads(response.content)
            if response.status_code == 200:
                price = data['data']['plan']['fixedPricing']['price']
                totalamount = totalindex * float(price)
            # except:
            #     totalamount=0

        data = {
            'total_bill': total_bill,
            'per_head_amount': per_head_amount,
            'totalshares': totalshares,
            'soldshares': soldshares,
            'totalamount': totalamount,
            'totalindex': totalindex
            # 'usersubscriptiondata':serializer.data
        }
        return Response(util.success(self, data))


class GetAlocatedSubscriptionPlan(APIView):
    def get(self, request, id):
        gettokendata = GetPayemntGatewayServerToken()
        token = gettokendata['getApiToken']['value']
        obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=id)
        # url = PAYMENT_BASE_URL+'/core/graphql'
        url = PAYMENT_BASE_URL + '/core/v2/graphql'
        headers = {
            'Authorization': 'Bearer ' + token,
            'Content-Type': 'application/json',
            'x-site-id': SITE_ID
        }

        payload = {
            "operationName": "GetCustomer",
            "variables": {
                "siteId": SITE_ID,
                "customerId": obj_payment_gateway_customer.paymentgateway_id
            },
            "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    status\n    subscriptions {\n      id\n      currency\n      quantity\n      status\n      startedOn\n      endedOn\n      currentBillingCycleIndex\n      currentBillingCycleStart\n      currentBillingCycleEnd\n      plan {\n        planCode\n        id\n        name\n        description\n        pricingModel\n        billingType\n        billingModel\n        billingCycle {\n          duration\n          termLimit {\n            actionOnEnd\n            cycles\n          }\n          usageQuery {\n            endpoint\n            codes\n            method\n          }\n          unit\n        }\n        fixedPricing {\n      price\n      displayCurrencyConversion\n      taxes {\n        name\n        type\n        value\n      }\n      extraFees {\n        name\n        type\n        value\n        rule {\n          name\n          operation\n          value\n          valueType\n          operands {\n            name\n            operation\n            value\n            valueType\n            operands {\n              name\n              operation\n              value\n              valueType\n            }\n          }\n        }\n      }\n    }\n    \n        perUnitPricing {\n          pricePerUnit\n          unit\n          freeQuantity\n        }\n        variablePricing {\n          type\n          unit\n          tiers {\n            from\n            to\n            price\n          }\n        }\n        defaultCurrency {\n          code\n          displayText\n          symbol\n        }\n      }\n      addOns {\n        quantity\n        id\n        addOn {\n          name\n          description\n          status\n          code\n          billingCycle {\n            duration\n            unit\n          }\n          billingType\n          billingModel\n          pricingModel\n           perUnitPricing {\n            pricePerUnit\n            unit\n            freeQuantity\n          }\n          variablePricing {\n            type\n            unit\n            tiers {\n              from\n              to\n              price\n            }\n          }\n        }\n      }\n      pausingInfo {\n        timestamp\n        pausingDuration\n        remainingPeriodWhenPaused\n      }\n    }\n  }\n}\n"
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            data = json.loads(response.content)
            AllPaymentGatewayLog.objects.create(data=data)
            if response.status_code == 200:
                usersubscriptions = data['data']['customer']['subscriptions']
                for item in usersubscriptions:
                    try:
                        if NewSubscriptionData.objects.filter(alocationid=item['id']):
                            NewSubscriptionDataobj = NewSubscriptionData.objects.get(alocationid=item['id'])
                            NewSubscriptionDataobj.currentBillingCycleStart = item['currentBillingCycleStart']
                            NewSubscriptionDataobj.currentBillingCycleEnd = item['currentBillingCycleEnd']
                            NewSubscriptionDataobj.currentBillingCycleIndex = item['currentBillingCycleIndex']
                            NewSubscriptionDataobj.currency = item['currency']
                            NewSubscriptionDataobj.status = item['status']
                            NewSubscriptionDataobj.save()

                            if BillinCycle.objects.filter(NewSubscriptionDataobj=NewSubscriptionDataobj,
                                                          currentBillingCycleStart=item['currentBillingCycleStart'],
                                                          currentBillingCycleEnd=item['currentBillingCycleEnd'],
                                                          currentBillingCycleIndex=item['currentBillingCycleIndex']
                                                          ).exists():
                                pass
                            else:
                                if item['currentBillingCycleStart'] != None and item[
                                    'currentBillingCycleEnd'] != None and item['currentBillingCycleIndex'] != None:
                                    BillinCycle.objects.create(NewSubscriptionDataobj=NewSubscriptionDataobj,
                                                               currentBillingCycleStart=item[
                                                                   'currentBillingCycleStart'],
                                                               currentBillingCycleEnd=item['currentBillingCycleEnd'],
                                                               currentBillingCycleIndex=item['currentBillingCycleIndex']
                                                               )

                    except Exception as e:
                        AllPaymentGatewayLog.objects.create(data=str(e))

            NewSubscriptionDataobj = NewSubscriptionData.objects.filter(
                paymentgatewaycustomerobj=obj_payment_gateway_customer)
            Serializer = SubscriptionDataSerializer(NewSubscriptionDataobj, many=True)
            return Response(util.success(self, Serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class GetAllCards(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()

        user_id = data.get('user_id', '')
        obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=user_id)
        customerId = obj_payment_gateway_customer.paymentgateway_id
        AllPaymentGatewayLog.objects.create(data={"user_id": user_id, "customerId": customerId})

        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/core/v2/graphql'
            # url=PAYMENT_BASE_URL+'/core/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "GetCustomer",
                "variables": {
                    "siteId": SITE_ID,
                    "customerId": customerId
                },
                "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    paymentMethods {\n      id\n      billingInfo {\n        name\n        address {\n          countryCode\n          city\n          province\n          postalCode\n          line1\n          line2\n        }\n      }\n      displayText\n      isDefault\n      type\n      sitePaymentMethodId\n    }\n  }\n}\n"
            }

            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                AllPaymentGatewayLog.objects.create(data=data)
                if response.status_code == 200:
                    return Response(util.success(self, data['data']['customer']['paymentMethods']))
                else:
                    return Response(util.error(self, "Something Went Wrong!"))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))


class ReqestFornewPaymentMethod(APIView):
    def post(self, request):
        data = request.data
        gettokendata = GetPayemntGatewayServerToken()
        user_id = data.get('user_id', '')
        obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=user_id)
        customerId = obj_payment_gateway_customer.paymentgateway_id

        AllPaymentGatewayLog.objects.create(data={"user_id": user_id, "customerId": customerId})
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = PAYMENT_BASE_URL + '/checkout/graphql'
            headers = {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json',
                'x-site-id': SITE_ID
            }
            payload = {
                "operationName": "RequestCustomerPaymentMethodMutation",
                "variables": {
                    "siteId": SITE_ID,
                    "customerId": customerId
                },
                "query": "mutation RequestCustomerPaymentMethodMutation($siteId: String!, $customerId: String!) {\n  requestCustomerPaymentMethod(siteId: $siteId, customerId: $customerId) {\n    isSuccess\n    message\n  }\n}\n"
            }
            try:
                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)
                AllPaymentGatewayLog.objects.create(data=data)
                if response.status_code == 200 and data['data']['requestCustomerPaymentMethod']['isSuccess']:
                    return Response(util.success(self, "New Payment method is requested to user!"))
                else:
                    return Response(util.error(self, "Something Went Wrong!"))
            except Exception as e:
                AllPaymentGatewayLog.objects.create(data={'error': str(e)})
                return Response(util.error(self, "Something went Wrong!", str(e)))


# =================================================================

class webhooks(APIView):
    def post(self, request):
        data = request.data
        AllPaymentGatewayLog.objects.create(data=data)
        return Response(util.success(self, "yes"))


class SubscriptionWebhook(APIView):
    def put(self, request):
        try:
            data = request.data

            customerid = data['customer']['id']
            planCode = data['plan']['planCode']
            # billingcycleduration=data['plan']['billingCycle']['duration']
            # billingcycleunit=data['plan']['billingCycle']['unit']
            status = data['plan']['status']
            # billingtype=data['plan']['billingType']
            # pricing=data['plan']['pricing']
            # productName=data['plan']['productName']
            # quantity=data['plan']['quantity']

            obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(paymentgateway_id=customerid)
            NewSubscriptionDataobj = NewSubscriptionData.objects.get(
                paymentgatewaycustomerobj=obj_payment_gateway_customer, planCode=planCode)

            NewSubscriptionDataobj.status = status
            NewSubscriptionDataobj.save()
            return Response({'message': 'Subscription data saved successfully'})
        except Exception as e:
            AllPaymentGatewayLog.objects.create(data={'error': str(e)})

            return Response({'message': 'Subscription data not saved'})


class GetAllInvoiceByUserId(APIView):
    def post(self, request):
        try:
            data = request.data
            gettokendata = GetPayemntGatewayServerToken()
            user_id = data.get('user_id', '')
            userobj = User.objects.get(user_id=user_id)
            obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user=userobj)
            customerId = obj_payment_gateway_customer.paymentgateway_id
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/core/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }
                payload = {
                    "operationName": "GetCustomer",
                    "variables": {
                        "siteId": SITE_ID,
                        "customerId": customerId
                    },
                    "query": "query GetCustomer($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    invoices {\n      id\n      billedOn\n      dueOn\n      details {\n        currency\n      }\n      number\n      status\n      total\n    }\n  }\n}\n"
                }

                try:
                    response = requests.post(url, headers=headers, json=payload)
                    data = json.loads(response.content)
                    if response.status_code == 200:
                        invoice = data['data']['customer']['invoices']
                        for item in invoice:
                            try:
                                AddhocInvoice.objects.get(PaymentGatewayDraftId=item['id'])
                            except:
                                payload2 = {
                                    "operationName": "GetInvoice",
                                    "variables": {
                                        "siteId": SITE_ID,
                                        "invoiceId": item['id']
                                    },
                                    "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    data\n    transactions {\n      id\n      amount\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n    }\n  }\n}\n"
                                }
                                response = requests.post(url, headers=headers, json=payload2)
                                data = json.loads(response.content)
                                adhocobj = AddhocInvoice.objects.create(user_id=userobj,
                                                                        billedOn=data['data']['invoice']['billedOn'],
                                                                        dueOn=data['data']['invoice']['dueOn'],
                                                                        PaymentGatewayDraftId=data['data']['invoice'][
                                                                            'id'],
                                                                        invoicenumber=data['data']['invoice']['number'],
                                                                        comments="Subscription",
                                                                        is_validated=True,
                                                                        subtotal=data['data']['invoice']['subTotal'],
                                                                        total=data['data']['invoice']['total'],
                                                                        status=data['data']['invoice']['status'],
                                                                        currency='egp'
                                                                        )
                                for item1 in data['data']['invoice']['details']['lineItems']:
                                    LineItem.objects.create(addhocInvoice_id=adhocobj, item=item1['item'],
                                                            quantity=item1['quantity'], unitPrice=item1['unitPrice'])

                        return Response(util.success(self, "Invoice Data Is synced!"))
                    else:
                        return Response(util.error(self, "Something Went Wrong!"))
                except:
                    return Response(util.error(self, "Invalid Data"))
            else:

                return Response(util.error(self, "Invalid Data"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get User without paid status

class GetAllAddocInvoiceWithoutPaidStatus(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            addocinvoicobj = AddhocInvoice.objects.exclude(status="Paid").exclude(status="Void").filter(user_id=user_id,
                                                                                                        total__gte=0,
                                                                                                        is_validated=True).order_by(
                "-id")
            serializer = AddhocInvoiceSerializer(addocinvoicobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            # return Response(util.error(self,"Something went Wrong!", str(e)))
            return Response(util.error(self, f"Something went wrong! Exception: {e}"))

        # get earliest subscription plan


class GetEarliestSubscriptionsPlanBasedOnUser(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            obj_payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=user_id)
            subscriptionobj = NewSubscriptionData.objects.exclude(status="Cancelled").filter(
                paymentgatewaycustomerobj=obj_payment_gateway_customer).earliest('currentBillingCycleEnd')

            filtered_invoices = AddhocInvoice.objects.filter(user_id=user_id, plan_status=True).filter(
                Q(status="Open") | Q(status="OverDue"))
            total_sum = filtered_invoices.aggregate(total_sum=Sum('total'))['total_sum']
            total_sum = total_sum if total_sum is not None else 0

            serializer = EndDateOfSubscriptionDataSerializer(subscriptionobj, context={'total_sum': total_sum})
            return Response(util.success(self, serializer.data))
        except Exception as e:
            context = {
                "currency": None,
                "currentBillingCycleEnd": None,
                "plan": None,
                "otherBills": None
            }
            return Response(util.success(self, context))

        # get Over Due User


class GetOverDueUserOfAddocInvoice(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            arrears = AddhocInvoice.objects.filter(user_id=user_id).filter(status="OverDue").aggregate(Sum('total'))
            nagtiveinvoiceobj = AddhocInvoice.objects.filter(user_id=user_id).filter(total__lt=0,
                                                                                     plan_status='0').aggregate(
                Sum('total'))
            data = {
                'arrears': arrears,
                "Balance": nagtiveinvoiceobj
            }
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# ====================================================================================================================================================

# Dashboard APIs
# total amount of ad-hoc and subscription plan
class GetTotalOfAddhocAndSubscriptionPlanInvoice(APIView):
    def get(self, request):
        try:
            addhocinvoicetotal = AddhocInvoice.objects.filter(plan_status='1').filter(status='Paid').aggregate(
                Sum('total'))
            subscriptionplantotal = AddhocInvoice.objects.filter(plan_status='0').filter(status='Paid').aggregate(
                Sum('total'))
            data = {
                'addhocinvoicetotal': addhocinvoicetotal,
                'subscriptionplantotal': subscriptionplantotal
            }
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Dashboard APIs
# Get all subscription invoice
class GetSubscriptionInvoice(APIView):
    def get(self, request):
        try:
            subscriptioninvoiceobj = AddhocInvoice.objects.filter(plan_status='0')
            paginator = Paginator(subscriptioninvoiceobj, 10)  # Show 10 leads per page
            page = request.GET.get('page')
            try:
                subscriptioninvoiceobj = paginator.page(page)
            except:
                subscriptioninvoiceobj = paginator.page(1)
            serializer = GetAddhocInvoiceSerializer(subscriptioninvoiceobj, many=True)
            context = {'records': serializer.data, 'totalrows': paginator.count}
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # Dashboard APIs


# Get all negative invoice
class SearchSubscriptionInvoice(APIView):
    def get(self, request):
        try:
            search = request.GET['search']
            value = request.GET['value']
            if search == 'Invoiceamount':
                subscriptioninvoiceobj = AddhocInvoice.objects.filter(plan_status='0').filter(total=value)
            if search == 'Date':
                date_value = datetime.strptime(value, '%Y-%m-%d').date()
                start_date = datetime.combine(date_value, datetime.min.time())
                end_date = start_date + timedelta(days=1)  # Get records for the whole day
                subscriptioninvoiceobj = AddhocInvoice.objects.filter(plan_status='0').filter(
                    billedOn__range=(start_date, end_date))
            if search == 'Unit':
                subscriptioninvoiceobj = AddhocInvoice.objects.filter(plan_status='0').filter(currency=value)
            if search == 'Co-owner':
                subscriptioninvoiceobj = AddhocInvoice.objects.filter(plan_status='0').filter(user_id__email=value)
            paginator = Paginator(subscriptioninvoiceobj, 10)  # Show 10 leads per page
            page = request.GET.get('page')
            try:
                subscriptioninvoiceobj = paginator.page(page)
            except:
                # If page is not an integer, deliver first page.
                subscriptioninvoiceobj = paginator.page(1)
            serializer = GetAddhocInvoiceSerializer(subscriptioninvoiceobj, many=True)
            context = {'records': serializer.data, 'totalrows': paginator.count}
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # Dashboard APIs


# Get all negative invoice
class GetAdhocInvoice(APIView):
    def get(self, request):
        try:
            adhocinvoiceobj = AddhocInvoice.objects.filter(plan_status='1')
            paginator = Paginator(adhocinvoiceobj, 10)  # Show 10 leads per page
            page = request.GET.get('page')
            try:
                adhocinvoiceobj = paginator.page(page)
            except:
                adhocinvoiceobj = paginator.page(1)
            serializer = GetAddhocInvoiceSerializer(adhocinvoiceobj, many=True)
            context = {'records': serializer.data, 'totalrows': paginator.count}
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # Dashboard APIs


# Get all ad-hoc invoice
class SearchAdhocInvoice(APIView):
    def get(self, request):
        try:
            search = request.GET['search']
            value = request.GET['value']
            if search == 'Amount':
                adhocinvoiceobj = AddhocInvoice.objects.filter(plan_status='1').filter(total=value)
            if search == 'Date':
                date_value = datetime.strptime(value, '%Y-%m-%d').date()
                start_date = datetime.combine(date_value, datetime.min.time())
                end_date = start_date + timedelta(days=1)  # Get records for the whole day

                adhocinvoiceobj = AddhocInvoice.objects.filter(plan_status='1').filter(
                    billedOn__range=(start_date, end_date))
            if search == 'Unit':
                adhocinvoiceobj = AddhocInvoice.objects.filter(plan_status='1').filter(currency=value)
            if search == 'Co-owner':
                adhocinvoiceobj = AddhocInvoice.objects.filter(plan_status='1').filter(user_id__email=value)
            paginator = Paginator(adhocinvoiceobj, 10)  # Show 10 leads per page
            page = request.GET.get('page')
            try:
                adhocinvoiceobj = paginator.page(page)
            except:
                # If page is not an integer, deliver first page.
                adhocinvoiceobj = paginator.page(1)

            serializer = GetAddhocInvoiceSerializer(adhocinvoiceobj, many=True)
            context = {'records': serializer.data, 'totalrows': paginator.count}
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        ###########################################################################


# Coupon Code
# create category for coupon
class DigitalBudgetCategoryCouponView(APIView):
    def post(self, request):
        data = request.data
        category_name = data.get('category_name', '')
        try:
            DigitalBudgetCategory.objects.create(category_name=category_name)

            return Response(util.success(self, "Category created successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def get(self, request):
        try:
            DigitalBudgetCategoryobj = DigitalBudgetCategory.objects.all().order_by('id')
            serializer = DigitalBudgetCategorySerializer(DigitalBudgetCategoryobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # Create Coupon


class CreateCouponView(APIView):
    def post(self, request):
        data = request.data
        coupon_name = data.get('coupon_name', '')
        coupon_code = data.get('coupon_code', '')
        coupon_type = data.get('coupon_type', '')
        coupon_value = data.get('coupon_value', '')
        usages_per_user = data.get('usages', '')
        start_date = data.get('start_date', '')
        end_date = data.get('end_date', '')
        invoice_choices = data.get('invoice_choices', '')
        # Check if coupon with the given coupon_code already exists
        if Coupon.objects.filter(coupon_code__iexact=coupon_code).exists():
            return Response(util.error(self, "Coupon code already exists"))

        try:
            Coupon.objects.create(coupon_name=coupon_name, coupon_code=coupon_code,
                                  coupon_type=coupon_type, coupon_value=coupon_value,
                                  usages_per_user=usages_per_user, start_date=start_date, end_date=end_date,
                                  invoice_choices=invoice_choices, total_usage=0)
            return Response(util.success(self, "Coupon created successfully"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

            # Update Coupon

    def put(self, request, pk=None):
        try:
            data = request.data
            coupon_name = data.get('coupon_name', '')
            coupon_code = data.get('coupon_code', '')
            coupon_type = data.get('coupon_type', '')
            coupon_value = data.get('coupon_value', '')
            usages_per_user = data.get('usages', '')
            start_date = data.get('start_date', '')
            end_date = data.get('end_date', '')
            invoice_choices = data.get('invoice_choices', '')
            if Coupon.objects.filter(id=pk):
                couponobj = Coupon.objects.get(id=pk)
                couponobj.coupon_name = coupon_name
                couponobj.coupon_code = coupon_code
                couponobj.coupon_type = coupon_type
                couponobj.coupon_value = coupon_value
                couponobj.usages_per_user = usages_per_user
                couponobj.start_date = start_date
                couponobj.end_date = end_date
                if invoice_choices != '':
                    couponobj.invoice_choices = invoice_choices
                couponobj.save()
                return Response(util.success(self, 'Coupon updated successfully'))
            else:
                return Response(util.error(self, "Coupon id not valid"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

            # Get all Coupon

    def get(self, request):
        # try:
        couponobj = Coupon.objects.all().order_by('-id')
        serializer = CreateCouponSerializer(couponobj, many=True)
        return Response(util.success(self, serializer.data))
        # except:
    #     return Response(util.error(self, "Invalid data"))


# Get Coupon by id
class GetCouponById(APIView):
    def get(self, request, pk):
        try:
            couponobj = Coupon.objects.get(id=pk)
            serializer = CreateCouponSerializer(couponobj)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            print(e)  # Print the actual exception for debugging purposes
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Coupon suspended by id
class CouponSuspend(APIView):
    def put(self, request, pk=None):
        try:
            data = request.data
            active = data.get('active', True)
            if Coupon.objects.filter(id=pk):
                couponobj = Coupon.objects.get(id=pk)
                couponobj.active = active
                couponobj.save()
                if active == 'True':
                    return Response(util.success(self, "Coupon activated successfully"))
                else:
                    return Response(util.success(self, "Coupon suspended successfully"))
            else:
                return Response(util.error(self, "Invalid data"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Get all active coupons
class GetAllActiveCoupons(APIView):
    def get(self, request):
        try:
            couponobj = Coupon.objects.filter(active=True, end_date__gte=date.today()).order_by('-id')
            serializer = CreateCouponSerializer(couponobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # create Assign coupon to user


from datetime import date


class AssignCouponView(APIView):
    def post(self, request):
        data = request.data
        user_id = data.get('user_id', '')
        if not user_id:
            return Response(util.error(self, "User id not found"))

        try:
            userobj = User.objects.get(user_id=user_id)
        except User.DoesNotExist:
            return Response(util.error(self, "User id not found"))

        coupon_id = data.get('coupon_id', '')
        if not coupon_id:
            return Response(util.error(self, "Coupon id not found"))

        try:
            couponobj = Coupon.objects.get(id=coupon_id)
        except Coupon.DoesNotExist:
            return Response(util.error(self, "Coupon id not found"))

        # Check if the coupon is already expired (end_date has passed)
        if couponobj.end_date and couponobj.end_date < date.today():
            return Response(util.error(self, "Coupon has already expired"))

        property_id = data.get('property_id', '')
        if not property_id:
            return Response(util.error(self, "Property id not found"))

        try:
            propertyobj = Property.objects.get(id=property_id)
        except Property.DoesNotExist:
            return Response(util.error(self, "Property id not found"))

        DigitalBudgetCategory_id = data.get('DigitalBudgetCategory_id', '')
        if not DigitalBudgetCategory_id:
            return Response(util.error(self, "Category id not found"))

        try:
            DigitalBudgetCategoryobj = DigitalBudgetCategory.objects.get(id=DigitalBudgetCategory_id)
        except DigitalBudgetCategory.DoesNotExist:
            return Response(util.error(self, "Category id not found"))

        description = data.get('description', '')

        # Check if the coupon is already assigned to the user
        existing_assign_coupon = AssignCoupon.objects.filter(
            user_id=userobj,
            coupon_id=couponobj
        ).first()
        if existing_assign_coupon:
            return Response(util.error(self, "Coupon already assigned to the user"))

        # Check if the TotalDigitalBudget exists for the DigitalBudgetCategory
        total_digital_budget = TotalDigitalBudget.objects.filter(
            DigitalBudgetCategory_id=DigitalBudgetCategoryobj).first()
        if total_digital_budget is None:
            return Response(
                util.error(self, f"Contact the admin to add amount in '{DigitalBudgetCategoryobj.category_name}'"))

        # Calculate the DigitalBudget amount based on the coupon_type
        if couponobj.coupon_type == 'fixed':
            digital_budget_amount = couponobj.coupon_value * couponobj.usages_per_user

        elif couponobj.coupon_type == 'percentage':
            digital_budget_amount = ((couponobj.coupon_value / 100) * total_digital_budget.Total_Balance) * couponobj.usages_per_user

        # digital_budget_amount = round(digital_budget_amount, 2)
        if digital_budget_amount > total_digital_budget.Total_Balance:
            return Response(
                util.error(self, f"Contact the admin to add amount in '{DigitalBudgetCategoryobj.category_name}'"))

        # Deduct the digital_budget_amount from TotalDigitalBudget.Total_Balance
        total_digital_budget.Total_Balance -= digital_budget_amount
        total_digital_budget.save()

        # Create an instance of AssignCoupon
        assign_coupon = AssignCoupon.objects.create(
            user_id=userobj,
            DigitalBudgetCategory_id=DigitalBudgetCategoryobj,
            coupon_id=couponobj,
            property_id=propertyobj,
            description=description
        )

        # Create an instance of DigitalBudget
        digital_budget = DigitalBudget.objects.create(
            coupon_id=assign_coupon,
            description=description,
            is_creadited=False,
            amount=digital_budget_amount,
            DigitalBudgetCategory_id=DigitalBudgetCategoryobj
        )

        # Create an instance for CustomerUsageHistory for credit
        # custom_useage_history, created = CustomerUsageHistory.objects.get_or_create(user_id=userobj)
        # if not created:
        #     custom_useage_history.description=description
        #     custom_useage_history.couponcode=couponobj.coupon_code
        #     custom_useage_history.is_creadited=True
        #     custom_useage_history.amount=digital_budget_amount
        #     custom_useage_history.save()
        # else:
        #     custom_useage_history.description=description
        #     custom_useage_history.couponcode=couponobj.coupon_code
        #     custom_useage_history.is_creadited=True
        #     custom_useage_history.amount=digital_budget_amount
        #     custom_useage_history.save()

        # if CustomerUsageHistory.objects.filter(user_id=userobj):
        #     custom_useage_created = CustomerUsageHistory.objects.get(user_id=userobj)
        #     custom_useage_created.description=description
        #     custom_useage_created.couponcode = couponobj.coupon_code
        #     custom_useage_created.is_creadited=True
        #     custom_useage_created.amount=digital_budget_amount
        #     custom_useage_created.save()
        # else:
        custom_useage_created = CustomerUsageHistory.objects.create(
            user_id=userobj,
            description=description,
            coupon_id=couponobj,
            is_creadited=True,
            amount=digital_budget_amount
        )

        en = EmailNotification()  # Instantiate the EmailNotification class
        data = {
            'email': userobj.email,
            'coupon_code': couponobj.coupon_code,
            'coupon_value': couponobj.coupon_value,
            'coupon_type': couponobj.coupon_type,
            'start_date': couponobj.start_date,
            'end_date': couponobj.end_date
        }
        en.send_email(userobj.email, 'Coupon Assign Request Approved', '', 'Assign Coupon',
                      data)  # Call the send_email method

        return Response(util.success(self, "Coupon assigned to user"))

    # update assign coupon to user
    def put(self, request, pk=None):
        data = request.data
        user_id = data.get('user_id', '')
        description = data.get('description', '')
        userobj = UserAuth.objects.get(id=user_id)
        newdigitalbudgetcategoryobj = DigitalBudgetCategory.objects.get(id=data.get('DigitalBudgetCategory_id'))
        newcouponobj = Coupon.objects.get(id=data.get('coupon_id'))

        assigncouponobj = AssignCoupon.objects.get(id=pk)
        oldcuponobj = assigncouponobj.coupon_id
        oldadigitalbudgetcategoryobj = assigncouponobj.DigitalBudgetCategory_id

        if newcouponobj.id == oldcuponobj.id and newdigitalbudgetcategoryobj.id == oldadigitalbudgetcategoryobj.id:
            return Response(util.success(self, "Assign Coupon Updated Successfully"))

        elif newcouponobj.id == oldcuponobj.id and newdigitalbudgetcategoryobj.id != oldadigitalbudgetcategoryobj.id:
            newcouponvalue = newcouponobj.coupon_value * newcouponobj.usages_per_user

            if TotalDigitalBudget.objects.filter(DigitalBudgetCategory_id=newdigitalbudgetcategoryobj).exists():
                newtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                    DigitalBudgetCategory_id=newdigitalbudgetcategoryobj)

                if newtotaldigitalbudgetobj.Total_Balance >= newcouponvalue * newcouponobj.usages_per_user:
                    oldtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                        DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj)
                    oldtotaldigitalbudgetobj.Total_Balance = oldtotaldigitalbudgetobj.Total_Balance + newcouponvalue
                    oldtotaldigitalbudgetobj.save()

                    newtotaldigitalbudgetobj.Total_Balance = newtotaldigitalbudgetobj.Total_Balance - newcouponvalue
                    newtotaldigitalbudgetobj.save()

                    assigncouponobj.DigitalBudgetCategory_id = newdigitalbudgetcategoryobj
                    assigncouponobj.save()

                    # Create credit entry in DigitalBudget
                    DigitalBudget.objects.create(
                        coupon_id=assigncouponobj,
                        description=description,
                        is_creadited=True,
                        amount=newcouponvalue,
                        DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj
                    )
                    # Create debit entry in DigitalBudget
                    DigitalBudget.objects.create(
                        coupon_id=assigncouponobj,
                        description=description,
                        is_creadited=False,
                        amount=newcouponvalue,
                        DigitalBudgetCategory_id=newdigitalbudgetcategoryobj
                    )

                    return Response(util.success(self, "Assign Coupon Updated Successfully"))

                else:
                    return Response(util.error(self,
                                               f"Contact the admin to add amount in {newtotaldigitalbudgetobj.DigitalBudgetCategory_id.category_name}"))
            else:
                return Response(
                    util.error(self, f"Contact the admin to add amount in {newdigitalbudgetcategoryobj.category_name}"))

        elif newcouponobj.id != oldcuponobj.id and newdigitalbudgetcategoryobj.id == oldadigitalbudgetcategoryobj.id:
            if TotalDigitalBudget.objects.filter(DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj).exists():
                oldtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                    DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj)

                if AssignCoupon.objects.filter(user_id=userobj, coupon_id=newcouponobj).exists():
                    return Response(util.error(self, f"User is Already Having {newcouponobj.coupon_code} Coupon"))

                else:
                    returnaounttooldtotaldigitalbudget = oldtotaldigitalbudgetobj.Total_Balance + oldcuponobj.coupon_value
                    if returnaounttooldtotaldigitalbudget > newcouponobj.coupon_value:
                        oldtotaldigitalbudgetobj.Total_Balance = returnaounttooldtotaldigitalbudget
                        oldtotaldigitalbudgetobj.save()

                        oldtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                            DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj)

                        oldtotaldigitalbudgetobj.Total_Balance = oldtotaldigitalbudgetobj.Total_Balance - newcouponobj.coupon_value
                        oldtotaldigitalbudgetobj.save()

                        assigncouponobj.coupon_id = newcouponobj
                        assigncouponobj.save()

                        # Create credit entry in DigitalBudget
                        DigitalBudget.objects.create(
                            coupon_id=assigncouponobj,
                            description="Coupon Credit",
                            is_creadited=True,
                            amount=oldcuponobj.coupon_value * oldcuponobj.newcouponobj.usages_per_user,
                            DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj
                        )

                        # Create debit entry in DigitalBudget
                        DigitalBudget.objects.create(
                            coupon_id=assigncouponobj,
                            description="Coupon Debit",
                            is_creadited=False,
                            amount=newcouponobj.coupon_value * newcouponobj.newcouponobj.usages_per_user,
                            DigitalBudgetCategory_id=newdigitalbudgetcategoryobj
                        )

                        return Response(util.success(self, "Assign Coupon Updated Successfully"))
                    else:
                        return Response(util.error(self,
                                                   f"Contact the admin to add amount in {newtotaldigitalbudgetobj.DigitalBudgetCategory_id.category_name}"))

            else:
                return Response(util.error(self,
                                           f"Contact the admin to add amount in {newtotaldigitalbudgetobj.DigitalBudgetCategory_id.category_name}"))

        else:
            if TotalDigitalBudget.objects.filter(DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj).exists():
                oldtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                    DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj)
                returnaounttooldtotaldigitalbudget = oldtotaldigitalbudgetobj.Total_Balance + oldcuponobj.coupon_value

                newtotaldigitalbudgetobj = TotalDigitalBudget.objects.get(
                    DigitalBudgetCategory_id=newdigitalbudgetcategoryobj)

                if AssignCoupon.objects.filter(user_id=userobj).filter(coupon_id=newcouponobj).exists():
                    return Response(util.error(self, f"User is Already Having {newcouponobj.coupon_code} Coupon"))

                else:
                    if newtotaldigitalbudgetobj.Total_Balance >= newcouponobj.coupon_value:
                        oldtotaldigitalbudgetobj.Total_Balance = returnaounttooldtotaldigitalbudget
                        oldtotaldigitalbudgetobj.save()

                        newtotaldigitalbudgetobj.Total_Balance = newtotaldigitalbudgetobj.Total_Balance - newcouponobj.coupon_value
                        newtotaldigitalbudgetobj.save()

                        assigncouponobj.DigitalBudgetCategory_id = newdigitalbudgetcategoryobj
                        assigncouponobj.coupon_id = newcouponobj
                        assigncouponobj.save()

                        # Create credit entry in DigitalBudget
                        DigitalBudget.objects.create(
                            coupon_id=assigncouponobj,
                            description=description,
                            is_creadited=True,
                            amount=oldcuponobj.coupon_value * oldcuponobj.newcouponobj.usages_per_user,
                            DigitalBudgetCategory_id=oldadigitalbudgetcategoryobj
                        )

                        # Create debit entry in DigitalBudget
                        DigitalBudget.objects.create(
                            coupon_id=assigncouponobj,
                            description=description,
                            is_creadited=False,
                            amount=newcouponobj.coupon_value * newcouponobj.newcouponobj.usages_per_user,
                            DigitalBudgetCategory_id=newdigitalbudgetcategoryobj
                        )

                        return Response(util.success(self, "Assign Coupon Updated Successfully"))

                    else:
                        return Response(util.error(self,
                                                   f"Contact the admin to add amount in {newtotaldigitalbudgetobj.DigitalBudgetCategory_id.category_name}"))
            else:
                return Response(
                    util.error(self, f"Contact the admin to add amount in {newdigitalbudgetcategoryobj.category_name}"))

    # get assign coupons and its coupons usage
    def get(self, reuqest):
        # try:
        allassigncouponsobj = AssignCoupon.objects.filter(is_deleted=False).order_by('-id')
        serializer = AssignCouponSerializer(allassigncouponsobj, many=True)
        return Response(util.success(self, serializer.data))

    # except Exception as e:
    #     return Response(util.error(self,"Something went Wrong!", str(e)))

    # delete assign coupons
    def delete(self, request, pk):
        # try:
        assigncouponobj = AssignCoupon.objects.get(id=pk)

        # Check if the AssignCoupon is already deleted
        if assigncouponobj.is_deleted:
            return Response(util.error(self, "Assign coupon has already been deleted"))

        # Set the 'is_deleted' flag to True for soft delete
        assigncouponobj.is_deleted = True
        assigncouponobj.save()

        # Fetch the DigitalBudget objects for the deleted AssignCoupon
        digital_budget_objs = DigitalBudget.objects.filter(
            coupon_id=assigncouponobj,
            DigitalBudgetCategory_id=assigncouponobj.DigitalBudgetCategory_id
        )

        # Calculate the total credited amount
        total_credited_amount = 0
        for digital_budget_obj in digital_budget_objs:
            if digital_budget_obj.is_creadited:
                total_credited_amount += digital_budget_obj.amount

        # Create a new entry in DigitalBudget for the credited coupon_value
        credited_digital_budget_obj = DigitalBudget(
            coupon_id=assigncouponobj,
            description="Assigned coupon has been deleted (amount refund)",
            is_creadited=True,
            amount=assigncouponobj.coupon_id.coupon_value * assigncouponobj.coupon_id.usages_per_user,
            DigitalBudgetCategory_id=assigncouponobj.DigitalBudgetCategory_id,
        )
        credited_digital_budget_obj.save()

        # Fetch the TotalDigitalBudget object for the DigitalBudgetCategory_id
        total_digital_budget_obj = TotalDigitalBudget.objects.filter(
            DigitalBudgetCategory_id=assigncouponobj.DigitalBudgetCategory_id
        ).first()

        if total_digital_budget_obj is not None:
            # Add the credited amount and coupon_value to the Total_Balance
            total_digital_budget_obj.Total_Balance += total_credited_amount + (
                        assigncouponobj.coupon_id.coupon_value * assigncouponobj.coupon_id.usages_per_user)
            total_digital_budget_obj.save()
        else:
            # Create a new TotalDigitalBudget object if it doesn't exist for the DigitalBudgetCategory_id
            total_digital_budget_obj = TotalDigitalBudget.objects.create(
                DigitalBudgetCategory_id=assigncouponobj.DigitalBudgetCategory_id,
                Total_Balance=total_credited_amount + (
                            assigncouponobj.coupon_id.coupon_value * assigncouponobj.coupon_id.usages_per_user)
            )

        # # Finally, delete the AssignCoupon
        # assigncouponobj.delete()

        return Response(util.success(self, "Assign coupon deleted successfully"))
    # except AssignCoupon.DoesNotExist:
    #     return Response(util.error(self, "AssignCoupon object does not exist"))
    # except Exception as e:
    #     return Response(util.error(self,"Something went Wrong!", str(e)))


# get assign coupon by id
class GetAssignCouponById(APIView):
    def get(self, request, pk):
        try:
            assigncouopnobj = AssignCoupon.objects.get(id=pk)
            serializer = AssignCouponSerializer(assigncouopnobj)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

        # add digital budget


class AddDigitalBudgetView(APIView):
    def post(self, request):
        data = request.data

        DigitalBudgetCategory_id = data.get('DigitalBudgetCategory_id', '')
        if not DigitalBudgetCategory_id:
            return Response(util.error(self, "Category id not found"))

        try:
            DigitalBudgetCategoryobj = DigitalBudgetCategory.objects.get(id=DigitalBudgetCategory_id)
        except DigitalBudgetCategory.DoesNotExist:
            return Response(util.error(self, "Category id not found"))

        description = data.get('description', '')
        is_creadited = data.get('is_creadited', '')
        amount = data.get('amount', '')

        budget_entry = DigitalBudget.objects.create(
            description=description,
            is_creadited=is_creadited,
            amount=amount,
            DigitalBudgetCategory_id=DigitalBudgetCategoryobj
        )

        total_budget, _ = TotalDigitalBudget.objects.get_or_create(
            DigitalBudgetCategory_id=DigitalBudgetCategoryobj
        )

        if budget_entry.DigitalBudgetCategory_id == total_budget.DigitalBudgetCategory_id:
            if total_budget.Total_Balance is not None:
                total_budget.Total_Balance += float(amount)
            else:
                total_budget.Total_Balance = float(amount)

        total_budget.save()

        return Response(util.success(self, "Digital budget added successfully"))


# minus digital budget
class RemoveDigitalBudgetView(APIView):
    def post(self, request):
        data = request.data
        digital_budget_category_id = data.get('DigitalBudgetCategory_id', '')
        if not digital_budget_category_id:
            return Response(util.error(self, "Category id not found"))

        try:
            digital_budget_category = DigitalBudgetCategory.objects.get(id=digital_budget_category_id)
        except DigitalBudgetCategory.DoesNotExist:
            return Response(util.error(self, "Category id not found"))

        description = data.get('description', '')
        is_creadited = data.get('is_creadited', '')
        amount = data.get('amount', '')

        try:
            amount = float(amount)  # Convert amount to float
        except ValueError:
            return Response(util.error(self, "Invalid amount. Please provide a valid number."))

        try:
            total_budget = TotalDigitalBudget.objects.get(DigitalBudgetCategory_id=digital_budget_category)
        except TotalDigitalBudget.DoesNotExist:
            # If TotalDigitalBudget object doesn't exist, show an error
            category_name = digital_budget_category.category_name
            return Response(util.error(self, f"Contact the admin to set the balance amount in '{category_name}'"))

        if total_budget.Total_Balance is None:
            # If Total_Balance is None (unset), show an error
            category_name = digital_budget_category.category_name
            return Response(util.error(self, f"Amount should be less than '{category_name}' amount"))

        if total_budget.Total_Balance - amount < 0:
            category_name = digital_budget_category.category_name
            return Response(util.error(self, f"Amount should be less than '{category_name}' amount"))

        total_budget.Total_Balance -= amount
        total_budget.save()

        DigitalBudget.objects.create(
            description=description,
            is_creadited=is_creadited,
            amount=amount,
            DigitalBudgetCategory_id=digital_budget_category,
        )

        return Response(util.success(self, "Digital budget removed successfully"))


# get all digital budget history
class GetAllDigitalBudget(APIView):
    def get(self, request):
        # try:
        alldigitalbudget = DigitalBudget.objects.all().order_by('-id')
        serializer = DigitalBudgetSerializer(alldigitalbudget, many=True)
        return Response(util.success(self, serializer.data))
    # except exception as e:
    #     return Response(util.error(self,"Something went Wrong!", str(e)))


# Filter transation from Type
class FilterDigitalBudgetByType(APIView):
    def get(self, request):
        try:
            DigitalBudgetCategory_id = request.GET.get('DigitalBudgetCategory_id')

            if DigitalBudgetCategory_id is not None and DigitalBudgetCategory_id.lower() != 'all':
                transationobj = DigitalBudget.objects.filter(
                    DigitalBudgetCategory_id=DigitalBudgetCategory_id).order_by('-id')
            else:
                transationobj = DigitalBudget.objects.all().order_by('-id')

            serializer = DigitalBudgetSerializer(transationobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get all credit bedit transation
class GetAllTransation(APIView):
    def get(self, request):
        try:
            transationobj = TotalDigitalBudget.objects.all()
            serializer = TransationSerializer(transationobj, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get user list based on coupon id
class GetUserBasedonCoupon(APIView):
    def get(self, request):
        try:
            coupon_id = request.GET.get('coupon_id')
            couponobj = AssignCoupon.objects.filter(coupon_id=coupon_id)
            serializer = AssignCouponToUserSerializer(couponobj, many=True)
            return Response(util.error(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# appy addoc invoice coupon
class CouponUsagesView(APIView):
    def post(self, request):
        data = request.data
        user_id = data.get('user_id', '')
        assigncoupon_id = data.get('assigncoupon_id', '')
        invoice_id = data.get('invoice_id', '')

        try:
            userobj = UserAuth.objects.get(id=user_id)
            assigncouponobj = CouponAssignment.objects.get(id=assigncoupon_id)
            invoiceobj = AddhocInvoice.objects.get(id=invoice_id)
            couponobj = assigncouponobj.coupon

            # Check if the user has already reached their usages_per_user limit
            user_usage_count = UsagesCount.objects.filter(
                user_id=userobj,
                assigncoupon_id=assigncouponobj,
                apply_coupon_status=True
            ).count()

            if user_usage_count >= couponobj.usages_per_user:
                return Response(util.error(self, "Coupon usages limit reached for this user"))

            # Check if the coupon has already been applied for this invoice
            existing_usage = UsagesCount.objects.filter(
                user_id=userobj,
                assigncoupon_id=assigncouponobj,
                invoice_id=invoiceobj,
                apply_coupon_status=True
            ).exists()

            if existing_usage:
                return Response(util.error(self, "Coupon already applied"))

            # Calculate discount amount based on coupon type and value
            if couponobj.ctype == "Fixed":
                discount_amount = couponobj.value
            elif couponobj.ctype == "Percent":
                discount_amount = (couponobj.value / 100) * invoiceobj.total

            # Check if the discount amount is greater than the invoice total
            if discount_amount > invoiceobj.subtotal:
                return Response(util.error(self, "Coupon value exceeds invoice total"))

            # Check if the discount amount is equal to the invoice total
            if discount_amount == invoiceobj.total:
                return Response(util.error(self, "Coupon and invoice total cannot be the same"))

            if Discount.objects.filter(AddhocInvoice_id=invoiceobj.id):
                discountobj = Discount.objects.get(AddhocInvoice_id=invoiceobj.id)
                if discountobj.is_discount_allocated_by_admin:
                    return Response(util.error(self, "This coupon cannot be applied to this invoice"))

            else:
                discountobj = None

            gettokendata = GetPayemntGatewayServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/core/v2/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }
                payload = {
                    "operationName": "UpdateDiscount",
                    "variables": {
                        "siteId": SITE_ID,
                        "invoiceId": invoiceobj.PaymentGatewayDraftId,
                        "amounts": [
                            discount_amount * -1
                        ]
                    },
                    "query": "mutation UpdateDiscount($siteId: String!, $invoiceId: String!, $amounts: [Decimal]!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    discounts {\n      update(amounts: $amounts) {\n        isSuccess\n        message\n      }\n    }\n  }\n}\n"
                }

                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)

                if response.status_code == 200 and data['data']['invoice']['discounts']['update']['isSuccess']:

                    payload = {
                        "operationName": "GetInvoice",
                        "variables": {
                            "siteId": SITE_ID,
                            "invoiceId": invoiceobj.PaymentGatewayDraftId
                        },
                        "query": "query GetInvoice($siteId: String!, $invoiceId: String!) {\n  invoice(siteId: $siteId, invoiceId: $invoiceId) {\n    id\n    billedOn\n    paidOn\n    createdOn\n    dueOn\n    url\n    relatedEntity\n    data\n    transactions {\n      id\n      amount\n      type\n      currency\n      referenceNumber\n      paymentMethod {\n        displayText\n        type\n      }\n      status\n      timestamp\n    }\n    details {\n      currency\n      comments\n      header\n      footer\n      lineItems {\n        item\n        quantity\n        unitPrice\n        total\n      }\n      discounts {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    paymentInfo {\n      paymentAttempts {\n        succeeded\n        transactionId\n        utcTimestamp\n      }\n    }\n    number\n    status\n    subTotal\n    total\n    customer {\n      customerId\n    }\n  }\n}\n"
                    }

                    response = requests.post(url, headers=headers, json=payload)
                    data = json.loads(response.content)
                    # return Response(util.error(self, (payload,data )))

                    if response.status_code == 200:
                        Discount.objects.filter(AddhocInvoice_id=invoiceobj).delete()
                        invoiceobj.subtotal = data['data']['invoice']['subTotal']
                        invoiceobj.total = data['data']['invoice']['total']
                        invoiceobj.save()

                        discount = data['data']['invoice']['details']['discounts']
                        Discount.objects.bulk_create([
                            Discount(AddhocInvoice_id=invoiceobj, description=item['description'],
                                     amount=item['amount'], amounttype=item['definition']['type'],
                                     value=item['definition']['value'])
                            for item in discount
                        ])

                        # Mark the coupon as applied for the current user and invoice
                        if UsagesCount.objects.filter(user_id=userobj, invoice_id=invoiceobj):
                            # usages_count_delete = UsagesCount.objects.filter(user_id=userobj,invoice_id=invoiceobj).delete()
                            usages_count_delete = UsagesCount.objects.filter(invoice_id=invoiceobj).get(user_id=userobj)
                            assigncounpon_obj_id = AssignCoupon.objects.get(id=usages_count_delete.assigncoupon_id.id)
                            coupon_id = assigncounpon_obj_id.coupon_id
                            coupon_id.total_usage -= 1
                            coupon_id.save()
                            usages_count_delete.delete()

                        usages_count_entry = UsagesCount.objects.create(
                            user_id=userobj,
                            assigncoupon_id=assigncouponobj,
                            invoice_id=invoiceobj,
                            apply_coupon_status=True,
                            coupon_id=couponobj
                        )

                        # Create an instance for CustomerUsageHistory for debit
                        history, created = CustomerUsageHistory.objects.get_or_create(
                            user_id=userobj,
                            Adhocinvoice_id=invoiceobj,
                        )

                        history.coupon_id = couponobj
                        history.description = "Coupon Applied"
                        history.is_creadited = False
                        history.amount = discount_amount
                        history.save()

                        couponobj.total_usage += 1
                        couponobj.save()

                        # Set apply_coupon_status to false for other users with the same coupon
                        UsagesCount.objects.filter(
                            assigncoupon_id=assigncouponobj,
                            invoice_id=invoiceobj,
                            apply_coupon_status=False
                        ).update(apply_coupon_status=False)

                        return Response(util.success(self, "Coupon applied and discount applied"))

                    else:
                        return Response(util.error(self, "Error from payment gateway"))
                else:
                    return Response(util.error(self, "Error from payment gateway"))
            else:
                return Response(util.error(self, "Invalid payment gateway Token"))

        except UserAuth.DoesNotExist:
            return Response(util.error(self, "User id not found"))
        except AssignCoupon.DoesNotExist:
            return Response(util.error(self, "Assigncoupon id not found"))
        except AddhocInvoice.DoesNotExist:
            return Response(util.error(self, "Invoice id not found"))
        except Coupon.DoesNotExist:
            return Response(util.error(self, "Coupon id not found"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get active coupon behalf of userid
class ActiveCouponsForUserId(APIView):
    def get(self, request):
        user_id = request.GET.get('user_id', '')

        try:
            customuserobj = UserAuth.objects.get(id=user_id)
        except UserAuth.DoesNotExist:
            return Response(util.error(self, "Invalid data"))

        today = date.today()

        active_coupons = CouponAssignment.objects.filter(
            user_id=customuserobj,
            coupon_id__end_date__gte=today,
            coupon_id__is_active=True
        )

        valid_coupons = []

        for coupon in active_coupons:
            # Count the usages for the current coupon and user
            usage_count = UsagesCount.objects.filter(
                assigncoupon_id=coupon.id,
                user_id=customuserobj
            ).count()

            if usage_count < coupon.coupon.usages_per_user:
                valid_coupons.append(coupon)

        serializer = AssignCouponSerializer(valid_coupons, many=True)
        return Response(util.success(self, serializer.data))

    # get all addhoc invoice coupons


class GetAddocInvoiceCoupons(APIView):
    def get(self, request):
        # try:
        user_id = request.GET.get('user_id')  # Get user_id from query parameter
        invoice_id = request.GET.get('invoice_id')  # Get invoice_id from query parameter
        today = date.today()

        # Get all AssignCoupon objects with relevant criteria
        add_hoc_invoice_assign_coupons = CouponAssignment.objects.filter(
            coupon_id__invoice_choices=2,
            coupon_id__end_date__gte=today,
            coupon_id__is_active=True,
            coupon_id__usages_per_user__gt=0,
            user_id=user_id
        )

        # Create a list to store serialized coupon data with apply_coupon_status
        coupon_data = []

        for coupon in add_hoc_invoice_assign_coupons:
            # Serialize the coupon data along with apply_coupon_status
            serialized_coupon = AssignCouponWithStatusSerializer(
                coupon, context={'user_id': user_id, 'invoice_id': invoice_id}
            ).data

            coupon_data.append(serialized_coupon)

        return Response(util.success(self, coupon_data))
    # except Exception as e:
    #     return Response(util.error(self,"Something went Wrong!", str(e)))


class GetUserDigitalWallet(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            user = UserAuth.objects.get(pk=user_id)
            customerusagehistory = CustomerUsageHistory.objects.filter(user_id=user_id).order_by('-id')
            serializer = CustomerUsageHistorySerializer(customerusagehistory, many=True)
            return Response(util.success(self, serializer.data))
        except UserAuth.DoesNotExist:
            return Response(util.error(self, "Invalid data"))


class GetAllUserCouponUseage(APIView):
    def get(self, request):
        try:
            coupoun_id = request.GET.get('coupon_id')
            usegaecoutobj = UsagesCount.objects.filter(coupon_id=coupoun_id)
            serializer = UsagesCountSerializer(usegaecoutobj, many=True)
            return Response(util.success(self, serializer.data))
        except UserAuth.DoesNotExist:
            return Response(util.error(self, "Invalid data"))


def GetSubsBaseServerToken():
    try:
        url = PAYMENT_BASE_URL + '/auth'
        headers = {
            'Content-Type': 'application/json',
            'x-site-id': SITE_ID,  # add x-site-id header
        }
        payload = {
            "query": "query GetApiToken($siteId: String!, $apiSecret: String!) { getApiToken(siteId: $siteId, apiSecret: $apiSecret) { isSuccess, value, message}}",
            "operationName": "GetApiToken",
            "variables": {
                "siteId": SITE_ID,
                "apiSecret": API_SECRET
            }
            }
        try:
            response = requests.post(url, headers=headers, json=payload)

            if response.status_code == 200:
                data = json.loads(response.content)
                return data['data']

            else:
                return False
        except:
            return False
    except:
        return False


class GetPaymentGatewayCustomerToken(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            gettokendata = GetPayemntGatewayServerToken()
            user_id = request.GET.get('user_id')
            try:
                userobj = UserAuth.objects.get(id=user_id)
            except:
                return Response(util.error(self, "User Does Not Exist!"))
            try:
                obj_payment_gateway_customer_obj = PaymentGatewayCustomer.objects.get(user_id=userobj)
            except:
                return Response(util.error(self, "User is not connected to payment gateway!"))

            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = PAYMENT_BASE_URL + '/auth/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': SITE_ID
                }
                payload = {
                    "query": "query GetCustomerToken($siteId: String!, $customerId: String!) {getCustomerToken(siteId: $siteId, customerId: $customerId ) { isSuccess, value, message }}",
                    "operationName": "GetCustomerToken",
                    "variables": {
                        "siteId": SITE_ID,
                        "customerId": obj_payment_gateway_customer_obj.paymentgateway_id
                    }
                }

                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)

                if response.status_code == 200 and data['data']['getCustomerToken']['isSuccess']:
                    return Response(util.success(self, data))
                else:
                    return Response(util.error(self, "Invalid data"))
            else:
                return Response(util.error(self, "Invalid data"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class GetActiveFreebiesCoupoun(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data

        user_id = data.get('user_id', '')
        UserHolidayBookingRec_id = data.get('UserHolidayBookingRec_id')

        today = date.today()

        active_coupons = AssignCoupon.objects.filter(
            coupon_id__invoice_choices=3,
            is_deleted=False,
            coupon_id__end_date__gte=today,
            coupon_id__active=True,
            coupon_id__usages_per_user__gt=0,
            user_id=user_id
        )
        valid_coupons = []

        for coupon in active_coupons:
            # Count the usages for the current coupon and user
            usage_count = UsagesCount.objects.filter(
                assigncoupon_id=coupon.id,
                user_id=user_id
            ).count()

            if usage_count < coupon.coupon_id.usages_per_user:
                valid_coupons.append(coupon)

        serializer = AssignCouponWithStatusSerializerNew(valid_coupons, many=True,
                                                         context={'user_id': user_id,
                                                                  'UserHolidayBookingRec_id': UserHolidayBookingRec_id})
        # serializer = CreateCouponSerializer(valid_coupons, many=True)
        return Response(util.success(self, serializer.data))


class ApplyFreeBiesCoupoun(APIView):
    def post(self, request):
        data = request.data
        UserHolidayBookingRec_id = data.get('UserHolidayBookingRec_id')
        Coupon_id = data.get('Coupon_id')

        UserHolidayBookingRecobj = UserHolidayBookingRec.objects.get(id=UserHolidayBookingRec_id)
        Couponobj = Coupon.objects.get(id=Coupon_id)

        UserHolidayBookingRecobj.coupoun_id = Couponobj
        UserHolidayBookingRecobj.coupoun_applied_status = '1'
        UserHolidayBookingRecobj.save()
        return Response(util.success(self, "Coupoun Applied successfully"))

    def put(self, request):
        data = request.data
        UserHolidayBookingRec_id = data.get('UserHolidayBookingRec_id')
        apply_coupoun_status = data.get('apply_coupoun_status')

        UserHolidayBookingRecobj = UserHolidayBookingRec.objects.get(id=UserHolidayBookingRec_id)
        UserHolidayBookingRecobj.coupoun_applied_status = apply_coupoun_status
        UserHolidayBookingRecobj.save()
        return Response(util.success(self, "Coupoun Status Updated"))