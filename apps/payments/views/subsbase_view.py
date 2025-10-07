import json

import requests

from django.conf import settings

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.payments.models import PaymentGatewayCustomer
from apps.properties.models import PropertyPurchaseLead
from apps.users.models import UserAuth


def GetSubsBaseServerToken():
    try:
        url = settings.PAYMENT_BASE_URL + '/auth'
        headers = {
            'Content-Type': 'application/json',
            'x-site-id': settings.SITE_ID,  # add x-site-id header
        }
        payload = {
            "query": "query GetApiToken($siteId: String!, $apiSecret: String!) { getApiToken(siteId: $siteId, apiSecret: $apiSecret) { isSuccess, value, message}}",
            "operationName": "GetApiToken",
            "variables": {
                "siteId": settings.SITE_ID,
                "apiSecret": settings.API_SECRET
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


class GetSubsbaseCustomerToken(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            user_id = data.get('user_id')
            try:
                user = UserAuth.objects.get(id=user_id)
            except UserAuth.DoesNotExist:
                return Response(util.error(self, "Invalid data"))

            try:
                obj_payment_gateway_customer_obj = PaymentGatewayCustomer.objects.get(user_id=user_id)
            except PaymentGatewayCustomer.DoesNotExist:
                return Response(util.error(self, "Invalid data"))

            gettokendata = GetSubsBaseServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = settings.PAYMENT_BASE_URL + '/auth/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': settings.SITE_ID
                }
                payload = {
                    "query": "query GetCustomerToken($siteId: String!, $customerId: String!) {getCustomerToken(siteId: $siteId, customerId: $customerId ) { isSuccess, value, message }}",
                    "operationName": "GetCustomerToken",
                    "variables": {
                        "siteId": settings.SITE_ID,
                        "customerId": obj_payment_gateway_customer_obj.paymentgateway_id
                    }
                }
                try:
                    response = requests.post(url, headers=headers, json=payload)
                    if response.status_code == 200:
                        data = json.loads(response.content)
                        if data['data']['getCustomerToken']['isSuccess']:
                            return Response(util.success(self, data['data']['getCustomerToken']['value'], "Customer token"))
                        else:
                            return Response(util.error(self, "Invalid data"))
                    else:
                        return Response(util.error(self, "Invalid data"))
                except Exception as e:
                    return Response(util.error(self, str(e)))
            else:
                return Response(util.error(self, "Invalid data"))
        except Exception as e:
            return Response(util.error(self, str(e)))


class CretaeSubsbaseCustomer(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        gettokendata = GetSubsBaseServerToken()
        if gettokendata:
            token = gettokendata['getApiToken']['value']
            url = settings.PAYMENTBASEURL + '/core/graphql'
            headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json', 'x-site-id': settings.SITEID}

            try:
                user = UserAuth.objects.get(id=data.get("user_id"))

                # Check if the user has an approved purchase
                property_lead = PropertyPurchaseLead.objects.filter(
                    user_auth_id=user,
                    purchase_status=2  # Assuming 2 represents "Approved" in your model
                ).first()

                if not property_lead:
                    return Response(util.error(self, "User does not have an approved purchase"))

                # Continue with creating Subsbase customer
                payload = {
                    "query": "mutation CreateCustomer($siteId: String!, $customer: CustomerGQLInputType!) { createCustomer(siteId: $siteId, customer: $customer) { isSuccess, message, value{customerId, firstName, lastName, emailAddress, id}}}",
                    "operationName": "CreateCustomer",
                    "variables": {
                        "customer": {
                            "customerId": None,
                            "emailAddress": data.get('email'),
                            "firstName": data.get('first_name'),
                            "lastName": data.get('last_name')
                        },
                        "siteId": settings.SITEID
                    }
                }

                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)

                if response.status_code == 200 and data['data']['createCustomer']['isSuccess']:
                    if PaymentGatewayCustomer.objects.filter(user_id=user.id).exists():
                        return Response(util.error(self, "Subsbase Account Already Connected."))
                    else:
                        subsbase_customer = PaymentGatewayCustomer.objects.create(
                            user_id=user,
                            paymentgateway_id=data['data']['createCustomer']['value']['customerId'],
                            paymentgatewaycustomer_id=data['data']['createCustomer']['value']['id']
                        )
                        user.subsbase_connected = True  # set the subsbase_connected field to True
                        user.save()  # save the updated user object
                        return Response(util.success(self, "Subsbase Account Created"))
                else:
                    return Response(util.error(self, data['data']['createCustomer']['message']))

            except UserAuth.DoesNotExist:
                return Response(util.error(self, "Invalid User Data"))
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))
        else:
            return Response(util.error(self, "Invalid Data"))
