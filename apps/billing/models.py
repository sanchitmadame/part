from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.properties.models import Property
from apps.master.basecontent import BaseContent
from apps.master.models import UtilityCategory, Country


class Invoice(BaseContent):
    utilitycategory_id = models.ForeignKey(to=UtilityCategory, on_delete=models.SET_NULL, null=True, blank=True)
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    billing_amount = models.DecimalField(max_digits=10, decimal_places=2)
    billing_month = models.DateField()
    invoice_file = models.FileField(upload_to='Invoice/')

    DisplayList = ['id', 'utilitycategory_id', 'country_id', 'property_id', 'billing_amount', 'billing_month',
                   'invoice_file']
    searchable_fields = ['id', 'property_id__title__icontains']

    class Meta:
        db_table = 'billingapp_invoice'


class InvoiceForecast(BaseContent):
    utilitycategory_id = models.ForeignKey(to=UtilityCategory, on_delete=models.SET_NULL, null=True, blank=True)
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    forcast_amount = models.DecimalField(max_digits=10, decimal_places=2)
    year_forcast = models.IntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])

    DisplayList = ['id', 'utilitycategory_id', 'property_id', 'country_id', 'forcast_amount', 'year_forcast']
    searchable_fields = ['id']

    class Meta:
        db_table = 'billingapp_invoiceforecast'


class Income(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    year = models.IntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    month = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    income = models.DecimalField(max_digits=10, decimal_places=2)

    DisplayList = ['id', 'property_id', 'user', 'year', 'month', 'income']
    searchable_fields = ['id', 'property_id', 'user', 'year', 'month', 'income']

    class Meta:
        db_table = 'billingapp_income'


class IncomeForecast(BaseContent):
    utilitycategory_id = models.ForeignKey(to=UtilityCategory, on_delete=models.SET_NULL, null=True, blank=True)
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    forcast_amount = models.DecimalField(max_digits=10, decimal_places=2)
    year_forcast = models.IntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])

    DisplayList = ['id', 'utilitycategory_id', 'property_id', 'country_id', 'forcast_amount', 'year_forcast']
    searchable_fields = ['id']

    class Meta:
        db_table = 'billingapp_incomeforecast'


class ReconciliationPropertyAmountStatus(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    amount = models.FloatField()
    year = models.IntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    refund_invoice_CHOISES = (
        (0, 'Pending'),
        (1, 'Refund'),
        (2, 'Invoice generated'),
    )
    refund_invoice_status = models.IntegerField(choices=refund_invoice_CHOISES, default=0)

    DisplayList = ['id', 'property_id', 'user', 'amount', 'year', 'refund_invoice_status']
    searchable_fields = ['id']

    class Meta:
        db_table = 'billingapp_reconciliationpropertyamountstatus'
