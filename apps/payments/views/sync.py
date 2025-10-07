import json

import requests

from django.conf import settings

from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.users.models import UserAuth
from apps.payments.views.payment_view import GetSubsBaseServerToken
from apps.payments.models import (
    PaymentGatewayCustomer, LineItem, AddhocInvoice, ExtraCharges, Discount, NewSubscriptionData
)


class GetAllDataOfUserFromSubsbase(APIView):
    def get(self, request):
        try:
            gettokendata = GetSubsBaseServerToken()
            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = settings.PAYMENTBASEURL + '/core/v2/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': settings.SITEID
                }

                payload = {
                    "operationName": "Customers",
                    "variables": {
                        "siteId": "partment-test"
                    },
                    "query": "query Customers($siteId: String!, $pagination: PaginationGQLInputType, $sorting: [SortingGQLInputType], $filter: FilterGQLInputType) {\n  customers(\n    siteId: $siteId\n    pagination: $pagination\n    sorting: $sorting\n    filter: $filter\n  ) {\n    isSuccess\n    message\n    pagination {\n      page\n      perPage\n      totalRecords\n    }\n    data {\n   id\n   customerId\n      fullName\n      status\n      emailAddress\n      activePlan\n      firstJoined\n      subscriptions {\n        status\n        plan {\n          name\n        }\n      }\n    }\n  }\n}\n"
                }

                response = requests.post(url, headers=headers, json=payload)
                data = json.loads(response.content)

                if response.status_code == 200:
                    customers_data = data.get('data', {}).get('customers', {}).get('data', [])

                    if customers_data:
                        # Create an empty list to store customer info and invoices
                        response_data = []
                        for customer in customers_data:
                            customer_info = {
                                "customerId": customer.get('customerId', None),
                                "id": customer.get('id', None),
                                "fullName": customer.get('fullName', None),
                                "status": customer.get('status', None),
                                "emailAddress": customer.get('emailAddress', None),
                                "activePlan": customer.get('activePlan', None),
                                "firstJoined": customer.get('firstJoined', None),
                            }
                            response_data.append(customer_info)
                        for customers in response_data:
                            try:
                                obj_user = UserAuth.objects.get(email=customers["emailAddress"])

                                if PaymentGatewayCustomer.objects.filter(user_id=obj_user).exists():
                                    payment_gateway_customer = PaymentGatewayCustomer.objects.get(user_id=obj_user)
                                else:
                                    payment_gateway_customer = PaymentGatewayCustomer.objects.create(
                                        user_id=obj_user,
                                        paymentgateway_id=customers["customerId"],
                                        paymentgatewaycustomer_id=customers["id"]
                                    )
                                    obj_user.subsbase_connected = True
                                    obj_user.save()
                            except UserAuth.DoesNotExist:
                                pass
                        return Response(util.success(self, response_data))
                    else:
                        return Response(util.error(self, "No customer data found"))
                else:
                    return Response(util.error(self, "Failed to retrieve customer data", data))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request):
        try:
            data = request.data
            gettokendata = GetSubsBaseServerToken()
            email = data.get('email', None)

            try:
                obj_user = UserAuth.objects.get(email=email)
            except UserAuth.DoesNotExist:
                return Response(util.error(self, "User Does Not Exist."))

            try:
                paymentgetwaycoustomer = PaymentGatewayCustomer.objects.get(user_id=obj_user)
            except PaymentGatewayCustomer.DoesNotExist:
                return Response(util.error(self, "Payment Gateway Customer Does Not Exist."))

            customer_info = {}

            if gettokendata:
                token = gettokendata['getApiToken']['value']
                url = settings.PAYMENTBASEURL + '/core/v2/graphql'
                headers = {
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json',
                    'x-site-id': settings.SITEID
                }

                invoice_payload = {
                    "operationName": "GetInvoices",
                    "variables": {
                        "siteId": "partment-test",
                        "customerId": paymentgetwaycoustomer.paymentgateway_id
                    },
                    "query": "query GetInvoices($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    invoices {\n      id\n       number\n    billedOn\n      dueOn\n      details {\n      currency\n      comments\n      header\n      footer\n      lineItems {\n        item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n        data\n      }\n      discounts {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      extraFees {\n        amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      paymentDetails\n      terms\n    }\n      number\n      status\n      total\n		subTotal\n   }\n  }\n}\n"
                    # "query": "query GetInvoices($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    invoices {\n      id\n      billedOn\n      dueOn\n      details {\n      currency\n      comments\n      header\n      footer\n      lineItems {\n      id\n      item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n        data\n      }\n      discounts {\n      id\n      amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      taxes {\n      id\n      amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      extraFees {\n      id\n      amount\n        description\n        order\n        definition {\n          type\n          value\n        }\n      }\n      paymentDetails\n      terms\n    }\n      number\n      status\n      total\n		subTotal\n   }\n  }\n}\n"
                }

                invoice_response = requests.post(url, headers=headers, json=invoice_payload)
                invoice_data = json.loads(invoice_response.content)
                if invoice_response.status_code == 200:
                    customer_info['invoices'] = invoice_data.get('data', {}).get('customer', {}).get('invoices', [])
                else:
                    customer_info['invoices'] = []

                subscriptions_payload = {
                    "operationName": "GetSubscriptions",
                    "variables": {
                        "siteId": "partment-test",
                        "customerId": paymentgetwaycoustomer.paymentgateway_id
                    },
                    "query": "query GetSubscriptions($siteId: String!, $customerId: String!) {\n  customer(siteId: $siteId, customerId: $customerId) {\n    status\n    subscriptions {\n      id\n      currency\n      quantity\n      status\n      startedOn\n      endedOn\n      futureStart\n      activeCoupon {\n        status\n        data {\n          billingCycleStartIndex\n          usageCount\n        }\n        couponCode {\n          code\n          coupon {\n            usageLimit\n            name\n            id\n          }\n        }\n      }\n      currentBillingCycleIndex\n      currentBillingCycleStart\n      currentBillingCycleEnd\n      currentBillingCycleId\n      plan {\n        planCode\n        id\n        name\n        data\n        description\n        pricingModel\n        billingType\n        billingModel\n        billingCycle {\n          duration\n          termLimit {\n            actionOnEnd\n            cycles\n          }\n          usageQuery {\n            endpoint\n            codes\n            method\n          }\n          unit\n        }\n        fixedPricing {\n          price\n        }\n        perUnitPricing {\n          pricePerUnit\n          unit\n          freeQuantity\n        }\n        variablePricing {\n          type\n          unit\n          tiers {\n            from\n            to\n            price\n          }\n        }\n        defaultCurrency {\n          code\n          displayText\n          symbol\n        }\n      }\n      addOns {\n        quantity\n        id\n        addOn {\n          name\n          description\n          status\n          code\n          billingCycle {\n            duration\n            unit\n          }\n          billingType\n          billingModel\n          pricingModel\n          fixedPricing {\n            price\n          }\n          perUnitPricing {\n            pricePerUnit\n            unit\n            freeQuantity\n          }\n          variablePricing {\n            type\n            unit\n            tiers {\n              from\n              to\n              price\n            }\n          }\n        }\n      }\n      pausingInfo {\n        timestamp\n        pausingDuration\n        remainingPeriodWhenPaused\n      }\n    }\n    subscriptionsSummary(to: \"2024-04-18T18:29:59.999Z\") {\n      nextPaymentDate\n      totalDuePayments\n      totalOverDuePayments\n      currency\n    }\n  }\n}\n"
                }

                subscriptions_response = requests.post(url, headers=headers, json=subscriptions_payload)
                subscriptions_data = json.loads(subscriptions_response.content)
                if subscriptions_response.status_code == 200:
                    customer_info['subscriptions'] = subscriptions_data.get('data', {}).get('customer', {}).get(
                        'subscriptions', {})
                else:
                    customer_info['subscriptions'] = []

                if 'invoices' in customer_info and customer_info['invoices'] is not None:

                    for invoice_info in customer_info['invoices']:
                        if AddhocInvoice.objects.filter(PaymentGatewayDraftId=invoice_info['id']).exists():
                            pass
                        else:
                            obj_invoice = AddhocInvoice.objects.create(
                                user_id=obj_user,
                                billedOn=invoice_info['billedOn'],
                                dueOn=invoice_info['dueOn'],
                                PaymentGatewayDraftId=invoice_info['id'],
                                invoicenumber=int(invoice_info['number']),
                                comments=invoice_info['details']['comments'],
                                is_validated=True,
                                subtotal=float(invoice_info['subTotal']),
                                total=float(invoice_info['total']),
                                currency=invoice_info['details']['currency'],
                                status=invoice_info['status']

                            )
                            if invoice_info['details']['lineItems'] is not None:
                                for line_item_info in invoice_info['details']['lineItems']:
                                    LineItem.objects.create(
                                        addhocInvoice_id=obj_invoice,
                                        quantity=int(line_item_info['quantity']),
                                        unitPrice=float(line_item_info['unitPrice']),
                                        item=line_item_info['item']
                                    )

                                # # Create ExtraCharges objects
                                # for extra_charge_info in invoice_info['details']['extraFees']:
                                #     ExtraCharges.objects.create(
                                #         AddhocInvoice_id=obj_invoice,
                                #         description=extra_charge_info['description'],
                                #         amount=extra_charge_info['amount'],
                                #         amounttype=extra_charge_info['definition']['type'],
                                #         value=extra_charge_info['definition']['value']
                                #     )

                            # Create tax objects
                            if invoice_info['details']['taxes'] is not None:
                                for taxes_info in invoice_info['details']['taxes']:
                                    ExtraCharges.objects.create(
                                        AddhocInvoice_id=obj_invoice,
                                        description=taxes_info['description'],
                                        amount=taxes_info['amount'],
                                        amounttype=taxes_info['definition']['type'],
                                        value=taxes_info['definition']['value']
                                    )

                            # Create Discount objects
                            if invoice_info['details']['discounts'] is not None:
                                for discount_info in invoice_info['details']['discounts']:
                                    Discount.objects.create(
                                        AddhocInvoice_id=obj_invoice,
                                        description=discount_info['description'],
                                        amount=discount_info['amount'],
                                        amounttype=discount_info['definition']['type'],
                                        value=discount_info['definition']['value']
                                    )

                if 'subscriptions' in customer_info and customer_info['subscriptions'] is not None:

                    # Create Subscriptions objects
                    for subscriptions_info in customer_info['subscriptions']:

                        if NewSubscriptionData.objects.filter(alocationid=subscriptions_info['id']):
                            pass
                        else:
                            obj_subscriptions = NewSubscriptionData.objects.create(
                                paymentgatewaycustomerobj=paymentgetwaycoustomer,
                                planCode=subscriptions_info['plan']['planCode'],
                                alocationid=subscriptions_info['id'],
                                currentBillingCycleStart=subscriptions_info['currentBillingCycleStart'],
                                currentBillingCycleEnd=subscriptions_info['currentBillingCycleEnd'],
                                currentBillingCycleIndex=subscriptions_info['currentBillingCycleIndex'],
                                plan=subscriptions_info['plan'],
                                quantity=subscriptions_info['quantity'],
                                startedOn=subscriptions_info['startedOn'],
                                status=subscriptions_info['status'],
                                currency=subscriptions_info['currency'],

                            )

                # return Response(util.success(self,customer_info['invoices']))
                return Response(util.success(self, "Successfully Created."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))