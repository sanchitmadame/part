import json
from decimal import Decimal

import requests
from django.conf import settings
from django.db import models
from django.db.models import OuterRef, Subquery, Sum, IntegerField, F, Case, When, Value
from django.db.models.functions import Coalesce
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.models import Invoice, InvoiceForecast, Income, ReconciliationPropertyAmountStatus, IncomeForecast
from apps.billing.serializers import (
    InvoiceViewSerializer, InvoiceForecastViewSerializer, IncomeSerializer, IncomeForecastViewSerializer
)
from apps.master import util
from apps.master.models import Country, UtilityCategory
from apps.payments.models import PaymentGatewayCustomer, AddhocInvoice, LineItem, ExtraCharges, Discount
from apps.payments.views.payment_view import GetPayemntGatewayServerToken
from apps.properties.models import Property, PropertyPricing, PropertyPurchaseLead, PropertyShare
from apps.properties.serializers import PropertyGetSerializers
from apps.profiles.models import UserProfileDetail
from django.contrib.auth import get_user_model

User = get_user_model()


class InvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            property_id = request.POST.get('property_id')
            i_utilitycategory_id = request.POST.get('utilitycategory_id')
            i_billing_amount = request.POST.get('billing_amount')
            i_billing_month = request.POST.get('billing_month')
            file_invoice_file = request.FILES.get('invoice_file')
            i_country_id = request.POST.get('country_id')

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found."))

            try:
                obj_country = Country.objects.get(id=i_country_id)
            except Country.DoesNotExist:
                return Response(util.error(self, "Country not found."))

            try:
                obj_utilitycategory = UtilityCategory.objects.get(id=i_utilitycategory_id)
            except UtilityCategory.DoesNotExist:
                return Response(util.error(self, "Utility category not found."))

            if file_invoice_file is None:
                return Response(util.error(self, "Invoice file not found."))

            Invoice.objects.create(
                utilitycategory_id=obj_utilitycategory,
                property_id=obj_property,
                billing_amount=i_billing_amount,
                billing_month=i_billing_month,
                invoice_file=file_invoice_file,
                country_id=obj_country,
                # name = name,
                # category_name = category_name
            )
            return Response(util.success(self, "Invoice created successfully."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                obj_invoice = Invoice.objects.filter(property_id=obj_property)
                invoice_count = obj_invoice.count()
                items_per_page = 4
                mypagination = PageNumberPagination()
                mypagination.page_size = items_per_page
                paginated_queryset = mypagination.paginate_queryset(obj_invoice, request)
                serializer_invoice = InvoiceViewSerializer(paginated_queryset, many=True).data
                all_data = {
                    "invoice": serializer_invoice,
                    "invoice_count": invoice_count,
                }
                return Response(util.success(self, all_data))
            else:
                return Response(util.error(self, "Enter property id."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def delete(self, request):
        try:
            invoice_id = request.GET.get('invoice_id')
            if invoice_id is not None:
                obj_invoice = Invoice.objects.get(id=invoice_id).delete()
                return Response(util.success(self, "Invoice Deleted Successfully."))
            else:
                return Response(util.error(self, "Invalid data."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)))


class GetAllInvoiceView(APIView):

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                try:
                    obj_property = Property.objects.get(id=property_id)
                except Property.DoesNotExist:
                    return Response(util.error(self, "Property not found."))

                obj_invoice = Invoice.objects.filter(property_id=obj_property)
                serializer_invoice = InvoiceViewSerializer(obj_invoice, many=True).data
                return Response(util.success(self, serializer_invoice))
            else:
                return Response(util.error(self, "Enter property id."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class InvoiceForecastView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                i_utilitycategory_id = int(
                    request.POST.get('utilitycategory_id') if request.POST.get('utilitycategory_id') is not None else 0)
                i_forcast_amount = float(
                    request.POST.get('forcast_amount') if request.POST.get('forcast_amount') else 0)
                i_forcast_year = request.POST.get('forcast_year')
                i_country_id = int(request.POST.get('country_id') if request.POST.get('country_id') else 0)

                obj_country = Country.objects.get(id=i_country_id)
                obj_utilitycategory = UtilityCategory.objects.get(id=i_utilitycategory_id)

                InvoiceForecast.objects.create(
                    utilitycategory_id=obj_utilitycategory,
                    property_id=obj_property,
                    country_id=obj_country,
                    forcast_amount=i_forcast_amount,
                    year_forcast=i_forcast_year,
                )
                return Response(util.success(self, "Invoice Forecast created successfully."))
            else:
                return Response(util.error(self, "Enter property id."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                obj_invoice = InvoiceForecast.objects.filter(property_id=obj_property)
                serializer_invoiceforecast = InvoiceForecastViewSerializer(obj_invoice, many=True).data
                return Response(util.success(self, serializer_invoiceforecast))
            else:
                return Response(util.error(self, "Enter property id."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def delete(self, request):
        try:
            invoiceforcasted_id = request.data.get('invoiceforcasted_id', [])
            for invoiceforcasted in invoiceforcasted_id:
                obj_invoice = InvoiceForecast.objects.get(id=invoiceforcasted)
                obj_invoice.delete()
            return Response(util.success(self, "Invoice Forecast deleted successfully."))

        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)))


class UserPropertyInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                obj_invoices = Invoice.objects.filter(property_id=property_id)
                serializer_invoice = InvoiceViewSerializer(obj_invoices, many=True).data
                return Response(util.success(self, serializer_invoice))
            else:
                return Response(util.error(self, "Please enter property id."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ExpenseCategoryDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            utilitycategory_id = request.GET.get('utilitycategory_id')
            if property_id and utilitycategory_id:
                year = request.GET.get('year')
                total_expenses = Invoice.objects.filter(
                    property_id=property_id, utilitycategory_id=utilitycategory_id
                ).aggregate(total_amount=Sum('billing_amount'))['total_amount']
                forecated_expenses = InvoiceForecast.objects.filter(
                    property_id=property_id, utilitycategory_id=utilitycategory_id
                ).aggregate(total_amount=Sum('forcast_amount'))['total_amount']

                if year:
                    total_expenses = Invoice.objects.filter(
                        property_id=property_id, utilitycategory_id=utilitycategory_id, billing_month__year=year
                    ).aggregate(total_amount=Sum('billing_amount'))[
                        'total_amount']
                    forecated_expenses = InvoiceForecast.objects.filter(
                        property_id=property_id, utilitycategory_id=utilitycategory_id, forcast_year__year=year
                    ).aggregate(total_amount=Sum('forcast_amount'))['total_amount']
                total_expenses = total_expenses if total_expenses != None else 0
                forecated_expenses = forecated_expenses if forecated_expenses is not None else 0
                data = {'total_expenses': total_expenses, 'forecated_expenses': forecated_expenses}
                return Response(util.success(self, data))
            else:
                return Response(util.error(self, "Please enter property id and utilitycategory id."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class CountryPropertyUnitView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                units = Property.objects.get(id=property_id).unit_number
                return Response(util.success(self, units))
            else:
                return Response(util.error(self, "Please enter property id."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# actual and forcasted invoice based on property and year     or      Property Expense
class PropertyExpenseView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            year = request.GET.get('year')

            if property_id:
                obj_property = Property.objects.get(id=property_id)
                currency = obj_property.city_id.country_id.currency
                total_expenses = Invoice.objects.filter(property_id=property_id).aggregate(total_amount=Sum('billing_amount'))[
                    'total_amount']
                forecated_expenses = InvoiceForecast.objects.filter(property_id=property_id).aggregate(total_amount=Sum('forcast_amount'))[
                    'total_amount']
                # total_difference = forecated_expenses - total_expenses
                if year:
                    total_expenses = Invoice.objects.filter(
                        property_id=property_id, billing_month__year=year
                    ).aggregate(total_amount=Sum('billing_amount'))['total_amount']
                    forecated_expenses = InvoiceForecast.objects.filter(
                        property_id=property_id, year_forcast=year
                    ).aggregate(total_amount=Sum('forcast_amount'))['total_amount']
                    # total_difference = forecated_expenses - total_expenses
                total_expenses = total_expenses if total_expenses else 0
                forecated_expenses = forecated_expenses if forecated_expenses else 0
                total_difference = forecated_expenses - total_expenses
                subquery_one = (
                    Invoice.objects
                    .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'))
                    .values('utilitycategory_id')
                    .annotate(expenses=Sum('billing_amount'))
                    .values('expenses')
                )

                subquery_two = (
                    InvoiceForecast.objects
                    .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'))
                    .values('utilitycategory_id')
                    .annotate(forecast_expenses=Sum('forcast_amount'))
                    .values('forecast_expenses')
                )

                result_queryset = (
                    Invoice.objects
                    .values('utilitycategory_id')
                    .annotate(
                        utilitycategory_name=Subquery(
                            UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values('category_name')[
                            :1]),
                        expenses=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                        forecast_expenses=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                        difference=Case(
                            When(expenses__isnull=True, then=F('forecast_expenses')),
                            default=F('forecast_expenses') - F('expenses'),
                            output_field=IntegerField(),
                        ),
                        currency=Value(currency, output_field=models.CharField())
                    )
                )
                result_queryset1 = (
                    InvoiceForecast.objects
                    .values('utilitycategory_id')
                    .annotate(
                        utilitycategory_name=Subquery(
                            UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values('category_name')[
                            :1]),
                        expenses=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                        forecast_expenses=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                        difference=Case(
                            When(expenses__isnull=True, then=F('forecast_expenses')),
                            default=F('forecast_expenses') - F('expenses'),
                            output_field=IntegerField(),
                        ),
                        currency=Value(currency, output_field=models.CharField())
                    )
                )
                if year:
                    subquery_one = (
                        Invoice.objects.filter(
                            property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'), billing_month__year=year
                        )
                        .values('utilitycategory_id')
                        .annotate(expenses=Sum('billing_amount'))
                        .values('expenses')
                    )

                    subquery_two = (
                        InvoiceForecast.objects.filter(
                            property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'), year_forcast=year
                        )
                        .values('utilitycategory_id')
                        .annotate(forecast_expenses=Sum('forcast_amount'))
                        .values('forecast_expenses')
                    )

                    result_queryset = (
                        Invoice.objects.values('utilitycategory_id')
                        .annotate(
                            # currency = obj_property.country_id.currency ,
                            utilitycategory_name=Subquery(
                                UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values(
                                    'category_name')[:1]),
                            expenses=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                            forecast_expenses=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                            difference=Case(
                                When(expenses__isnull=True, then=F('forecast_expenses')),
                                default=F('forecast_expenses') - F('expenses'),
                                output_field=IntegerField(),
                            ),
                            currency=Value(currency, output_field=models.CharField())
                        )
                    )
                    result_queryset1 = (
                        InvoiceForecast.objects.values('utilitycategory_id')
                        .annotate(
                            # currency = obj_property.country_id.currency ,
                            utilitycategory_name=Subquery(
                                UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values(
                                    'category_name')[:1]),
                            expenses=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                            forecast_expenses=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                            difference=Case(
                                When(expenses__isnull=True, then=F('forecast_expenses')),
                                default=F('forecast_expenses') - F('expenses'),
                                output_field=IntegerField(),
                            ),
                            currency=Value(currency, output_field=models.CharField())
                        )
                    )
                result_queryset1 = result_queryset1.exclude(utilitycategory_id__isnull=True)
                result_queryset = result_queryset.exclude(utilitycategory_id__isnull=True)
                utilitycategory_expense = result_queryset1.union(result_queryset)

                # Retrieve all distinct invoice_files
                # subquery_one = (
                #     Invoice.objects
                #     .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'))
                #     .values('utilitycategory_id')
                #     .annotate(expenses=Sum('billing_amount'))
                #     .values('invoice_file')
                # )

                # invoice_files_queryset = Invoice.objects.filter(
                #     # utilitycategory_id__isnull=False,
                #     billing_month__year=year,
                #     utilitycategory_id=utilitycategory_expense.utilitycategory_id
                # ).values('invoice_file')

                # all_invoice_files = list(invoice_files_queryset)

                # utilitycategory_expense = utilitycategory_expense.union(all_invoice_files) 

                data = {'total_expense': total_expenses, 'forecated_expenses': forecated_expenses,
                        'total_difference': total_difference, 'utilitycategory_expense': utilitycategory_expense}
                return Response(util.success(self, data))
            else:
                return Response(util.error(self, "Property not found!."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class IncomeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            for i in data['income_data']:
                if Income.objects.filter(
                        property_id=Property.objects.get(
                            id=data['property_id']), user=User.objects.get(user_id=data['user_id']), month=i['month'], year=data['year']
                ).exists():
                    income_obj = Income.objects.get(
                        property_id=Property.objects.get(id=data['property_id']), user=User.objects.get(user_id=data['user_id']), month=i['month'], year=data['year']
                    )
                    income_obj.income = i['income']
                    income_obj.save()
                else:
                    Income.objects.create(
                        property_id=Property.objects.get(id=data['property_id']),
                        user=User.objects.get(user_id=data['user_id']),
                        income=i['income'], month=i['month'], year=data['year']
                    )
            return Response(util.success(self, "Data Created."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request):
        try:
            property_id = request.GET.get("property_id")
            user_id = request.GET.get("user_id")
            year = request.GET.get("year")

            obj_property = Property.objects.get(id=property_id)
            property_name = obj_property.title
            obj_user = User.objects.get(user_id=user_id)

            obj_propertypricing = PropertyPricing.objects.get(property_id=obj_property, base_currency=True)
            subscription_fee = obj_propertypricing.monthly_subscription_fee
            obj_propertypurchaselead = PropertyPurchaseLead.objects.get(
                property_id=obj_property, user=user_id, purchase_status=2
            )
            closing_year = obj_propertypurchaselead.closing_date.year
            closing_month = obj_propertypurchaselead.closing_date.month

            if Income.objects.filter(property_id=obj_property, year=year, user=obj_user).exists():
                if int(year) >= int(closing_year):
                    income_obj = Income.objects.filter(property_id=obj_property, user=obj_user, year=year)
                    seralizer_data = IncomeSerializer(income_obj, many=True).data
                else:
                    seralizer_data = []
            else:
                income_data = []

                if closing_year == int(year):
                    for i in range(1, 13):
                        if closing_month >= i:
                            maindict = {
                                "property_id": property_id,
                                "property_name": property_name,
                                "month": i,
                                "year": year,
                                "user_id": user_id,
                                "income": subscription_fee
                            }
                        else:
                            maindict = {
                                "property_id": property_id,
                                "property_name": property_name,
                                "month": i,
                                "year": year,
                                "user_id": user_id,
                                "income": 0
                            }

                        income_data.append(maindict)
                elif closing_year < int(year):
                    for i in range(1, 13):
                        maindict = {
                            "property_id": property_id,
                            "property_name": property_name,
                            "month": i,
                            "year": year,
                            "user_id": user_id,
                            "income": subscription_fee
                        }
                        income_data.append(maindict)
                else:
                    for i in range(1, 13):
                        maindict = {
                            "property_id": property_id,
                            "property_name": property_name,
                            "month": i,
                            "year": year,
                            "user_id": user_id,
                            "income": 0
                        }
                        income_data.append(maindict)

                seralizer_data = income_data
            return Response(util.success(self, seralizer_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request):
        try:
            income_id = request.GET.get("income_id")
            income = request.data.get("income")
            if income_id and income:
                income_obj = Income.objects.get(id=income_id)
                income_obj.income = income
                income_obj.save()
                return Response(util.success(self, "Income updated."))
            else:
                return Response(util.error(self, "Income id not found."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class GetIncome(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            user_id = data.get("user_id")
            utilitycategory_id = data.get("utilitycategory_id")
            property_id = data.get('property_id')
            year = data.get('year')

            income = Income.objects.filter(property_id=property_id, user=User.objects.get(user_id=user_id),
                                           utilitycategory_id=utilitycategory_id, year=year)
            seralizer_data = IncomeSerializer(income, many=True)
            return Response(util.success(self, {"income": seralizer_data.data}))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# User Property Income based on property and year
class PropertyUserIncomeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            year = request.GET.get("year")
            property_id = request.GET.get("property_id")
            leads_id = set(
                PropertyPurchaseLead.objects.filter(property_id=property_id, purchase_status=2).values_list('user')
            )

            income_queryset = Income.objects.filter(
                property_id=property_id, user_id__in=leads_id, year=year
            ).values('user_id').annotate(
                total_sum=Sum('income')
            ).values(
                'total_sum', 'user_id__email', username=F('user_id__profiletable__first_name'),
                joining_date=F('user_id__propertypurchaselead__created_date')
            ).distinct()
            invoice_queryset = Invoice.objects.filter(property_id=property_id, billing_month__year=year)
            invoice_queryset = invoice_queryset.values('property_id').annotate(total_invoice=Sum('billing_amount'))
            try:
                property_share = PropertyShare.objects.get(property_id=property_id).original_sold_share
            except Exception as e:
                return Response(util.error(self, "Something went wrong!", str(e)))

            if property_share > 0:
                if len(invoice_queryset) > 0:
                    total_invoice = invoice_queryset[0]['total_invoice'] / property_share
                else:
                    total_invoice = 0
            else:
                return Response(util.error(self, "No share holder's for this property."))
            income_data = []
            emails = []
            for entry in income_queryset:
                email = entry['user_id__email']
                if email not in emails:
                    entry['total_invoice'] = total_invoice
                    entry['joining_date'] = entry['joining_date'].strftime("%Y-%m-%d")
                    entry['difference'] = entry['total_sum'] - total_invoice
                    try:
                        amount_status = ReconciliationPropertyAmountStatus.objects.get(
                            user_id__email=entry['user_id__email'], year=year).refund_invoice_status
                    except ReconciliationPropertyAmountStatus.DoesNotExist:
                        amount_status = 0
                    entry['amount_status'] = amount_status
                    emails.append(email)
                    income_data.append(entry)
            leads_id_set = {item[0] for item in leads_id}
            income_ids = Income.objects.filter(property_id=property_id, user_id__in=leads_id, year=year).values_list(
                'user_id', flat=True)
            exclude_ids = leads_id_set.difference(income_ids)
            dct = {}
            for id in exclude_ids:
                try:
                    user = User.objects.get(user_id=id)
                except User.DoesNotExist:
                    continue
                try:
                    username = user.userprofiledetail.first_name
                except UserProfileDetail.DoesNotExist:
                    username = None
                dct['user_id__email'] = user.primary_email
                dct['username'] = username
                dct['total_sum'] = 0
                dct['total_invoice'] = total_invoice
                dct['joining_date'] = PropertyPurchaseLead.objects.get(
                    property_id=property_id, user=user, purchase_status=2
                ).created_date.strftime("%Y-%m-%d")
                dct['difference'] = dct['total_sum'] - total_invoice
                dct['amount_status'] = 0
                income_data.append(dct)
                dct = {}
            return Response(util.success(self, {"income": income_data}))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request):
        try:
            reconciliationpropertyamountstatus_id = request.GET.get("reconciliationpropertyamountstatus_id")
            data = request.data
            refund_invoice_status = data.get('refund_invoice_status')
            property_id = data.get('property_id')
            user_id = data.get('user_id')
            amount = data.get('amount')
            year = data.get('year')
            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found"))

            try:
                obj_user = User.objects.get(user_id=user_id)
            except User.DoesNotExist:
                return Response(util.error(self, "User not found."))

            if int(refund_invoice_status) == 1:
                ReconciliationPropertyAmountStatus.objects.create(
                    user=obj_user, property_id=obj_property, amount=amount, refund_invoice_status=1, year=year
                )

                return Response(util.success(self, "Reconciliation property amount status updated."))
            elif int(refund_invoice_status) == 2:
                ReconciliationPropertyAmountStatus.objects.create(
                    user=obj_user, property_id=obj_property, amount=amount, refund_invoice_status=2, year=year
                )

                data = request.data
                email = data.get('email', '')
                userobj = User.objects.get(primary_email=email)
                userprofileobj = UserProfileDetail.objects.get(user_auth=userobj)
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
                    url = settings.PAYMENTBASEURL + '/core/graphql'
                    headers = {
                        'Authorization': 'Bearer ' + token,
                        'Content-Type': 'application/json',
                        'x-site-id': settings.SITEID
                    }
                    payload = {
                        "operationName": "CreateDraftInvoiceMutation",
                        "variables": {
                            "siteId": settings.SITEID,
                            "draftInvoice": {
                                "siteId": settings.SITEID,
                                "customerId": customerId,
                                "billedOn": billedOn,
                                "dueOn": dueOn,
                                "details": {
                                    "terms": "",
                                    "comments": comments,  # <-- Changed this key
                                    "currency": currency,
                                    "lineItems": lineItems,
                                    "discounts": discounts,
                                    "taxes": taxes,
                                    "extraFees": extraFees,
                                    "billingInfo": billingInfo
                                }
                            }
                        },
                        "query": "mutation CreateDraftInvoiceMutation($siteId: String!, $draftInvoice: DraftInvoiceGQLInputType!) {\n  createDraftInvoice(siteId: $siteId, draftInvoice: $draftInvoice) {\n    isSuccess\n    message\n    value {\n      id\n    }\n  }\n}\n"
                    }

                    try:
                        response = requests.post(url, headers=headers, json=payload)
                        data = json.loads(response.content)
                        if response.status_code == 200:
                            adhocinvoiceobj = AddhocInvoice.objects.create(
                                user=User.objects.get(user_id=userobj.user_id), billedOn=billedOn, dueOn=dueOn, comments=comments,
                                currency=currency.upper(),
                                PaymentGatewayDraftId=data['data']['createDraftInvoice']['value']['id'],
                            )

                            for item in lineItems:
                                LineItem.objects.create(
                                    addhocInvoice_id=adhocinvoiceobj, quantity=item['quantity'],
                                    unitPrice=item['unitPrice'], item=item['item']
                                )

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
                                    "siteId": settings.SITEID,
                                    "draftInvoiceId": data['data']['createDraftInvoice']['value']['id']
                                },
                                "query": "query DraftInvoice($siteId: String!, $draftInvoiceId: String!) {\n  draftInvoice(siteId: $siteId, draftInvoiceId: $draftInvoiceId) {\n    id\n    billedOn\n    createdOn\n    dueOn\n    details {\n      currency\n      billingInfo {\n        additionalInfo\n        address {\n          countryCode\n          city\n          province\n          postalCode\n          line1\n          line2\n        }\n        name\n      }\n      comments\n      lineItems {\n        item\n        order\n        quantity\n        unitPrice\n        total\n        start\n        end\n      }\n      discounts {\n        amount\n        description\n        order\n      }\n      taxes {\n        amount\n        description\n        order\n      }\n      extraFees {\n        amount\n        description\n        order\n      }\n      paymentDetails\n      terms\n    }\n    siteId\n    subTotal\n    total\n    customer {\n      customerId\n      fullName\n      emailAddress\n    }\n  }\n}\n"
                            }
                            response2 = requests.post(url, headers=headers, json=payload2)
                            data2 = json.loads(response2.content)

                            if response2.status_code == 200:
                                adhocinvoiceobj.subtotal = data2['data']['draftInvoice']['subTotal']
                                adhocinvoiceobj.total = data2['data']['draftInvoice']['total']

                                adhocinvoiceobj.save()

                            return Response(util.success(self, "Reconciliation property amount status updated."))

                            # return Response(util.success(self,"Adhoc Invoice created Successfully"))
                        else:
                            return Response(util.error(self, f"invalid data {response.content}"))
                    except:
                        return Response(util.error(self, "Inavlid Data"))
                        # return Response(util.success(self, "Reconciliation property amount status updated"))

            else:
                return Response(util.error(self, "Invalid Status"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class IncomeForecastView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            property_id = request.GET.get('property_id')
            data = request.data
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                i_utilitycategory_id = data.get('utilitycategory_id')
                i_forcast_amount = data.get('forcast_amount')
                i_forcast_year = data.get('forcast_year')
                i_country_id = data.get('country_id')

                obj_country = Country.objects.get(id=i_country_id)
                obj_utilitycategory = UtilityCategory.objects.get(id=i_utilitycategory_id)

                IncomeForecast.objects.create(
                    utilitycategory_id=obj_utilitycategory,
                    property_id=obj_property,
                    country_id=obj_country,
                    forcast_amount=i_forcast_amount,
                    year_forcast=i_forcast_year,
                )
                return Response(util.success(self, "Income Forecast created successfully."))
            else:
                return Response(util.error(self, "Enter property id"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                obj_invoice = IncomeForecast.objects.filter(property_id=obj_property)
                serializer_incomeforecast = IncomeForecastViewSerializer(obj_invoice, many=True).data
                return Response(util.success(self, serializer_incomeforecast))
            else:
                return Response(util.error(self, "Enter property id"))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# Property Income Based on property and year
class PropertyIncomeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            property_id = request.GET.get('property_id')
            year = request.GET.get('year')

            if property_id:
                obj_property = Property.objects.get(id=property_id)
                total_income = Income.objects.filter(property_id=property_id).aggregate(total_amount=Sum('income'))[
                    'total_amount']
                forecated_income = IncomeForecast.objects.filter(
                    property_id=property_id).aggregate(total_amount=Sum('forcast_amount'))['total_amount']
                if year:
                    total_income = Income.objects.filter(
                        property_id=property_id, year=year).aggregate(total_amount=Sum('income'))['total_amount']
                    forecated_income = IncomeForecast.objects.filter(
                        property_id=property_id, year_forcast=year
                    ).aggregate(total_amount=Sum('forcast_amount'))['total_amount']
                total_income = total_income if total_income else 0
                forecated_income = forecated_income if forecated_income else 0

                total_difference = forecated_income - total_income
                subquery_one = (
                    Income.objects
                    .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'))
                    .values('utilitycategory_id')
                    .annotate(income=Sum('income'))
                    .values('income')
                )
                subquery_two = (
                    IncomeForecast.objects
                    .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'))
                    .values('utilitycategory_id')
                    .annotate(forecast_income=Sum('forcast_amount'))
                    .values('forecast_income')
                )

                result_queryset = (
                    Income.objects
                    .values('utilitycategory_id')
                    .annotate(
                        utilitycategory_name=Subquery(
                            UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values('category_name')[:1]
                        ),
                        income=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                        forecast_income=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                        difference=Case(
                            When(income__isnull=True, then=F('forecast_income')),
                            default=F('forecast_income') - F('income'),
                            output_field=IntegerField(),
                        )
                    )
                )
                result_queryset1 = (
                    IncomeForecast.objects
                    .values('utilitycategory_id')
                    .annotate(
                        utilitycategory_name=Subquery(
                            UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values('category_name')[:1]
                        ),
                        income=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                        forecast_income=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                        difference=Case(
                            When(income__isnull=True, then=F('forecast_income')),
                            default=F('forecast_income') - F('income'),
                            output_field=IntegerField(),
                        )
                    )
                )
                if year:
                    subquery_one = (
                        Income.objects
                        .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'), year=year)
                        .values('utilitycategory_id')
                        .annotate(income=Sum('income'))
                        .values('income')
                    )
                    subquery_two = (
                        IncomeForecast.objects
                        .filter(property_id=property_id, utilitycategory_id=OuterRef('utilitycategory_id'),
                                year_forcast=year)
                        .values('utilitycategory_id')
                        .annotate(forecast_income=Sum('forcast_amount'))
                        .values('forecast_income')
                    )

                    result_queryset = (
                        Income.objects
                        .values('utilitycategory_id')
                        .annotate(
                            utilitycategory_name=Subquery(
                                UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values(
                                    'category_name')[:1]),
                            income=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                            forecast_income=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                            difference=Case(
                                When(income__isnull=True, then=F('forecast_income')),
                                default=F('forecast_income') - F('income'),
                                output_field=IntegerField(),
                            )
                        )
                    )
                    result_queryset1 = (
                        IncomeForecast.objects
                        .values('utilitycategory_id')
                        .annotate(
                            utilitycategory_name=Subquery(
                                UtilityCategory.objects.filter(id=OuterRef('utilitycategory_id')).values(
                                    'category_name')[:1]),
                            income=Coalesce(Subquery(subquery_one, output_field=IntegerField()), Value(0)),
                            forecast_income=Coalesce(Subquery(subquery_two, output_field=IntegerField()), Value(0)),
                            difference=Case(
                                When(income__isnull=True, then=F('forecast_income')),
                                default=F('forecast_income') - F('income'),
                                output_field=IntegerField(),
                            )
                        )
                    )
                result_queryset1 = result_queryset1.exclude(utilitycategory_id__isnull=True)
                result_queryset = result_queryset.exclude(utilitycategory_id__isnull=True)
                utilitycategory_income = result_queryset1.union(result_queryset)
                data = {'total_income': total_income, 'forecated_income': forecated_income,
                        'total_difference': total_difference, 'utilitycategory_income': utilitycategory_income}
                return Response(util.success(self, data))
            else:
                return Response(util.error(self, "Property not found!."))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class PropertyIncomeForcastIncomeView(APIView):
    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            year = request.GET.get('year')
            total_expenses = Income.objects.filter(
                property_id=property_id, year=year
            ).aggregate(total_amount=Sum('income'))['total_amount']

            forecated_expenses = IncomeForecast.objects.filter(
                property_id=property_id, year_forcast=year
            ).aggregate(total_amount=Sum('forcast_amount'))['total_amount']

            total_difference = 0
            if total_expenses is None and forecated_expenses is None:
                total_expenses = 0
                forecated_expenses = 0
            elif total_expenses is not None and forecated_expenses is None:
                total_difference = total_expenses
            elif total_expenses is None and forecated_expenses is not None:
                total_difference = forecated_expenses
            else:
                total_difference = total_expenses - forecated_expenses
            data = {'total_income': total_expenses, 'forecated_income': forecated_expenses,
                    'total_difference': total_difference}
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class UserReconciliationGraphView(APIView):
    def post(self, request):
        try:
            data = request.data
            property_id = data.get('property_id')
            year = data.get('year')
            auth_user_id = data.get('auth_user_id')
            property_obj = Property.objects.get(id=property_id)
            property_share_obj = PropertyShare.objects.get(property_id=property_obj)

            graph_data = []
            utility_category_obj = UtilityCategory.objects.all().order_by('id')
            for item in utility_category_obj:
                Invoiceobj = Invoice.objects.filter(
                    utilitycategory_id=item, property_id=property_id, billing_month__year=year
                )
                user_expence_amount = Invoiceobj.aggregate(Sum('billing_amount'))['billing_amount__sum']
                original_sold_share = property_share_obj.original_sold_share

                if user_expence_amount and original_sold_share > 0:
                    user_expence_amount = user_expence_amount / original_sold_share
                else:
                    user_expence_amount = 0
                user_paid_amount = Income.objects.filter(
                    utilitycategory_id=item, property_id=property_id, year=year, user_id=auth_user_id
                ).aggregate(Sum('income'))['income__sum']
                if user_paid_amount:
                    pass
                else:
                    user_paid_amount = 0

                user_category_graph_data = {
                    'category_name': item.category_name,
                    'user_expense_amount': user_expence_amount,
                    'original_sold_share': original_sold_share,
                    'user_paid_amount': user_paid_amount
                }
                graph_data.append(user_category_graph_data)

            return Response(util.success(self, graph_data))
        except:
            return Response(util.success(self, []))


class UserReconciliationView(APIView):
    def post(self, request):
        try:
            data = request.data
            property_id = data.get('property_id')
            year = data.get('year')
            auth_user_id = data.get('auth_user_id')
            property_obj = Property.objects.get(id=property_id)
            property_share_obj = PropertyShare.objects.get(property_id=property_obj)

            property_annual_expence = IncomeForecast.objects.filter(property_id=property_id, year_forcast=year)
            property_annual_expence = property_annual_expence.aggregate(Sum('forcast_amount'))['forcast_amount__sum']

            property_projected_expence = IncomeForecast.objects.filter(property_id=property_id, year_forcast=year)
            # property_projected_expence = property_annual_expence.aggregate(Sum('forcast_amount'))['forcast_amount__sum']
            total_amout = 0
            for item in property_projected_expence:
                total_amout = total_amout + float(item.forcast_amount)

            if total_amout and property_share_obj.original_sold_share > 0:
                total_amout = total_amout / property_share_obj.original_sold_share
            else:
                total_amout = 0

            if property_annual_expence:
                property_monthly_expenses = property_annual_expence / 12
            else:
                property_monthly_expenses = 0
                property_annual_expence = 0
            purchaseledobj = PropertyPurchaseLead.objects.filter(property_id=property_obj, purchase_status=2).last()
            user_total_paid_amount_current_year = Income.objects.filter(
                property_id=property_id, year=year, user_id=auth_user_id
            ).aggregate(Sum('income'))['income__sum']
            if user_total_paid_amount_current_year:
                pass
            else:
                user_total_paid_amount_current_year = 0

            purchase_closedate = purchaseledobj.closing_date

            if purchaseledobj.closing_date.year == year:
                remaining_month_of_current_year = 12 - purchase_closedate.month
            else:
                remaining_month_of_current_year = 12

            user_annual_expence = property_monthly_expenses / property_share_obj.original_sold_share

            subscription_fees = PropertyPricing.objects.filter(property_id=property_obj).first()

            context = {
                "projected_expence": total_amout,
                "annual_expenses": property_annual_expence,
                "monthly_expenses": property_monthly_expenses,
                "share_purchase_month": f"{purchaseledobj.closing_date.month}" + "-" + f"{purchaseledobj.closing_date.year}",
                "subscription_fees": subscription_fees.monthly_subscription_fee,
                "total_expense": user_annual_expence * remaining_month_of_current_year,
                "total_collected": user_total_paid_amount_current_year,
                "balance": (user_annual_expence * remaining_month_of_current_year) - user_total_paid_amount_current_year,
                "closedateyear": purchaseledobj.closing_date.year,
                "year": year,
                "curreny": property_obj.country_id.currency_symbol
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class ReconciliationPropertyAmountStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = request.data
            user_id = data.get('user_id')
            property_id = data.get('property_id')
            amount = data.get('amount')
            status = data.get('status')
            year = data.get('year')

            if user_id and property_id and amount and status and year:
                try:
                    obj_user = User.objects.get(user_id=user_id)
                    obj_property = Property.objects.get(id=property_id)
                except Exception as e:
                    return Response(util.error(self, "Something went wrong!", str(e)))
                if ReconciliationPropertyAmountStatus.objects.filter(
                        user_id=user_id, property_id=property_id, year=year
                ).exists():
                    return Response(util.success(self, "You have already done this action."))

                ReconciliationPropertyAmountStatus.objects.create(
                    user=obj_user, property_id=obj_property, amount=amount, refund_invoice_status=status, year=year
                )
                return Response(util.success(self, "Record Created."))
            else:
                return Response(util.error(self, "Something went wrong!"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# user side investment portfolio
class ReConciliationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get("property_id")
            year = request.GET.get("year")

            obj_property = Property.objects.get(id=property_id)
            currency = obj_property.country_id.currency
            property_name = obj_property.title
            obj_propertyshare = PropertyShare.objects.get(property_id=obj_property)
            sold_share = obj_propertyshare.original_sold_share

            if sold_share == 0:
                return Response(util.error(self, "Sold share is zero."))

            # calculate forecasted expense and per share forecasted expense
            obj_forecast_invoice = InvoiceForecast.objects.filter(property_id=obj_property, year_forcast=year)
            # forecasted_expense = sum(i.forcast_amount for i in obj_forecast_invoice)
            forecasted_expense = obj_forecast_invoice.aggregate(
                Sum('forcast_amount')
            )['forcast_amount__sum'] or Decimal('0')

            if sold_share != 0:
                per_share_forecasted_expense = round(forecasted_expense / Decimal(sold_share), 2)
            elif sold_share == 0:
                per_share_forecasted_expense = 0

            # calculate actual expense and per share actual expense
            obj_actual_invoice = Invoice.objects.filter(
                property_id=obj_property,
                billing_month__year=year
            )

            actual_expense = sum(i.billing_amount for i in obj_actual_invoice)
            if sold_share != 0:
                per_share_actual_expense = round(actual_expense / Decimal(sold_share), 2)
            elif sold_share == 0:
                per_share_actual_expense = 0

            # calculate actual expense difference and actual expense percentage
            actual_expense_difference = per_share_forecasted_expense - per_share_actual_expense

            # if forecasted_expense == 0 :
            #     actual_difference_percent = 0
            # else :
            #     actual_difference_percent = (actual_expense_difference / forecasted_expense) * 100

            all_data = {
                "property_name": property_name,
                "currency": currency,
                "forecast_invoice": forecasted_expense,
                "per_share_forecast_invoice": per_share_forecasted_expense,
                "actual_invoice": actual_expense,
                "per_share_actual_invoice": per_share_actual_expense,
                "actual_expense_difference": actual_expense_difference,
                # "actual_difference_percent": round(actual_difference_percent, 2),

            }

            return Response(util.success(self, all_data))

        except Exception as e:
            return Response(util.error(self, str(e)))

    def post(self, request):
        try:
            data = request.data
            user_id = data.get('user_id')

            obj_purchaselead = PropertyPurchaseLead.objects.filter(user=user_id, purchase_status=2)
            obj_purchaselead = obj_purchaselead.values_list('property_id', flat=True).distinct()
            obj_property = Property.objects.filter(id__in=obj_purchaselead)
            serializer_property = PropertyGetSerializers(obj_property, many=True).data
            return Response(util.success(self, serializer_property))
        except Exception as e:
            return Response(util.error(self, str(e)))


class InvoicePDFView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get("property_id")
            utilitycategory_id = request.GET.get("utilitycategory_id")
            year = request.GET.get("year")
            try:
                obj_utilitycategory = UtilityCategory.objects.get(id=utilitycategory_id)
            except UtilityCategory.DoesNotExist:
                return Response(util.error(self, "Utility category not found."))

            try:
                obj_property = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property not found."))

            obj_invoice = Invoice.objects.filter(utilitycategory_id=obj_utilitycategory, billing_month__year=year,
                                                 property_id=obj_property)
            serializers_invoice = InvoiceViewSerializer(obj_invoice, many=True).data
            return Response(util.success(self, serializers_invoice))
        except Exception as e:
            return Response(util.error(self, str(e)))
