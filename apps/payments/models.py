from django.db import models
from apps.master.models import BaseContent
from apps.properties.models import Property
from apps.referral.models import Coupon, CouponAssignment


class PaymentGatewayCustomer(BaseContent):
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    paymentgateway_id = models.CharField(max_length=100, null=True, blank=True)
    paymentgatewaycustomer_id = models.CharField(max_length=100, null=True, blank=True)

    DisplayList = ['id', 'user', 'paymentgateway_id', 'paymentgatewaycustomer_id']
    searchable_fields = ['id', 'user', 'paymentgateway_id', 'paymentgatewaycustomer_id']

    class Meta:
        db_table = 'paymentapp_paymentgatewaycustomer'


class AddhocInvoice(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE, null=True, blank=True)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    billedOn = models.DateTimeField(max_length=100, null=True, blank=True)
    dueOn = models.DateTimeField(max_length=100, null=True, blank=True)
    PaymentGatewayDraftId = models.TextField()
    invoicenumber = models.IntegerField(null=True, blank=True)
    comments = models.TextField(null=True, blank=True)
    is_validated = models.BooleanField(default=False)
    subtotal = models.FloatField(default=0, null=True, blank=True)
    total = models.FloatField(default=0, null=True, blank=True)
    currency = models.CharField(max_length=50, null=True, blank=True)
    status = models.CharField(max_length=50, default="Open", null=True, blank=True)
    plan_status = models.BooleanField(default=False, null=True, blank=True)

    DisplayList = ['id', 'user', 'billedOn', 'dueOn', 'invoicenumber', 'comments', 'status']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_addhocinvoice'


class LineItem(BaseContent):
    addhocInvoice_id = models.ForeignKey(to="AddhocInvoice", on_delete=models.CASCADE)
    quantity = models.IntegerField()
    unitPrice = models.CharField(max_length=20)
    item = models.CharField(max_length=225)

    DisplayList = ['id', 'addhocInvoice_id', 'quantity', 'unitPrice', 'item']
    searchable_fields = ['id', 'quantity__icontains', 'unitPrice__icontains', 'item__icontains']

    class Meta:
        db_table = 'paymentapp_lineitem'

    # def __str__(self):
    #     return self.item


class ExtraCharges(BaseContent):
    AddhocInvoice_id = models.ForeignKey(to="AddhocInvoice", on_delete=models.CASCADE)
    description = models.CharField(max_length=225)
    amount = models.CharField(max_length=50)
    amounttype = models.CharField(max_length=50)
    value = models.CharField(max_length=20)

    DisplayList = ['id', 'AddhocInvoice_id', 'description', 'amount', 'amounttype', 'value']
    searchable_fields = ['id', 'description__icontains', 'amount__icontains', 'amounttype__icontains',
                         'value__icontains']

    class Meta:
        db_table = 'paymentapp_extracharges'


class Discount(BaseContent):
    AddhocInvoice_id = models.ForeignKey(to="AddhocInvoice", on_delete=models.CASCADE)
    description = models.CharField(max_length=225)
    amount = models.CharField(max_length=50)
    amounttype = models.CharField(max_length=50)
    value = models.CharField(max_length=20)
    is_discount_allocated_by_admin = models.BooleanField(default=False)

    DisplayList = ['id', 'AddhocInvoice_id', 'description', 'amount', 'amounttype', 'value',
                   'is_discount_allocated_by_admin']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_discount'


class NewSubscriptionData(BaseContent):
    paymentgatewaycustomerobj = models.ForeignKey(to=PaymentGatewayCustomer, on_delete=models.CASCADE)
    propertyobj = models.ForeignKey(to=Property, on_delete=models.CASCADE, null=True, blank=True)
    planCode = models.CharField(max_length=50)
    alocationid = models.CharField(max_length=100)
    currentBillingCycleStart = models.DateTimeField(max_length=100, null=True, blank=True)
    currentBillingCycleEnd = models.DateTimeField(max_length=100, null=True, blank=True)
    currentBillingCycleIndex = models.CharField(max_length=100, null=True, blank=True)
    plan = models.JSONField(max_length=100, null=True, blank=True)
    quantity = models.IntegerField(null=True, blank=True)
    startedOn = models.DateTimeField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=100, null=True, blank=True)
    currency = models.CharField(max_length=100, null=True, blank=True)

    DisplayList = ['id', 'paymentgatewaycustomerobj', 'propertyobj', 'planCode', 'alocationid',
                   'currentBillingCycleStart', 'currentBillingCycleEnd', 'plan', 'quantity', 'startedOn', 'status',
                   'currency']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_newsubscriptiondata'


class BillinCycle(BaseContent):
    NewSubscriptionDataobj = models.ForeignKey(to=NewSubscriptionData, on_delete=models.CASCADE)
    currentBillingCycleStart = models.DateTimeField(max_length=100, null=True, blank=True)
    currentBillingCycleEnd = models.DateTimeField(max_length=100, null=True, blank=True)
    currentBillingCycleIndex = models.CharField(max_length=100, null=True, blank=True)

    DisplayList = ['id', 'NewSubscriptionDataobj', 'currentBillingCycleStart', 'currentBillingCycleEnd']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_billingcycle'


class uploadbill(BaseContent):
    app_doc = models.FileField(upload_to="aggrement", blank=True, null=True)

    DisplayList = ['id', 'app_doc']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_uploadbill'


# Coupon Model

class DigitalBudgetCategory(BaseContent):
    category_name = models.CharField(max_length=100, null=True, blank=True)

    DisplayList = ['id', 'category_name']
    searchable_fields = ['id', 'category_name__icontains']

    class Meta:
        db_table = 'paymentapp_digitalbudgetcategory'

    def __str__(self):
        return self.category_name


# class Coupon(BaseContent):
#     campaign = models.ForeignKey(to=Campaign, on_delete=models.CASCADE, null=True, blank=True)
#     is_standard_referral_flow_coupon = models.BooleanField(default=False, null=True, blank=True)
#     reffralMaster = models.ForeignKey(to=ReffralMaster, on_delete=models.CASCADE, null=True, blank=True)
#     reffralusertype = models.ForeignKey(to=ReffralUserType, on_delete=models.CASCADE, null=True, blank=True)
#     reffralcoupontype = models.ForeignKey(to=ReffralCouponType, on_delete=models.CASCADE,null=True,blank=True)
#     coupon_name=models.CharField(max_length=100, null=True, blank=True)
#     coupon_code=models.CharField(unique=True,max_length=100, null=True, blank=True)
#     coupon_type=models.CharField(max_length=100, null=True, blank=True)  #Fixed, Percentage
#     coupon_value=models.IntegerField(null=True, blank=True)
#     usages_per_user=models.IntegerField(null=True, blank=True)
#     start_date=models.DateField(null=True, blank=True)
#     end_date=models.DateField(null=True, blank=True)
#     invoice_choices=models.IntegerField(null=True, blank=True)  #1= Subscription, 2= Add-hoc invoice
#     coupon_total_usage = models.IntegerField(default=0,null=True, blank=True)

#     DisplayList = ['id','coupon_name','coupon_code','coupon_type','usages_per_user','start_date','end_date']
#     searchable_fields = ['id','coupon_name__icontains','coupon_type__icontains','coupon_value__icontains']
#     class Meta:
#         db_table = 'paymentapp_coupon'
#     def __str__(self):
#         return self.coupon_name

class AssignCoupon(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    DigitalBudgetCategory_id = models.ForeignKey("DigitalBudgetCategory", on_delete=models.CASCADE, null=True,
                                                 blank=True)
    coupon_id = models.ForeignKey(Coupon, on_delete=models.CASCADE, null=True, blank=True)
    property_id = models.ForeignKey(Property, on_delete=models.CASCADE, null=True, blank=True)
    description = models.TextField(max_length=250, null=True, blank=True)
    is_deleted = models.BooleanField(default=False, null=True, blank=True)  # New field for soft delete

    DisplayList = ['id', 'user', 'DigitalBudgetCategory_id', 'coupon_id', 'property_id', 'description', 'is_deleted']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_assigncoupon'
    # def __str__(self):
    #     return self.description


class DigitalBudget(BaseContent):
    coupon_id = models.ForeignKey(AssignCoupon, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(max_length=250, null=True, blank=True)
    is_creadited = models.BooleanField(null=True, blank=True)  # True=creadited, False=debited
    amount = models.FloatField(null=True, blank=True)
    DigitalBudgetCategory_id = models.ForeignKey("DigitalBudgetCategory", on_delete=models.CASCADE, null=True,
                                                 blank=True)

    DisplayList = ['id', 'coupon_id', 'description', 'is_creadited', 'amount', 'DigitalBudgetCategory_id']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_digitalbudget'

    # def __str__(self):
    #     return self.description


class TotalDigitalBudget(BaseContent):  # transations
    DigitalBudgetCategory_id = models.OneToOneField(to=DigitalBudgetCategory, on_delete=models.CASCADE, null=True,
                                                    blank=True)
    Total_Balance = models.FloatField(null=True, blank=True)

    DisplayList = ['id', 'DigitalBudgetCategory_id', 'Total_Balance']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_totaldigitalbudget'


class CouponDummy(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)

    DisplayList = ['id', 'name']
    searchable_fields = ['id', 'name__icontains']

    class Meta:
        db_table = 'paymentapp_coupondummy'

    def __str__(self):
        return self.name


class UsagesCount(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    assigncoupon_id = models.ForeignKey(CouponAssignment, on_delete=models.CASCADE, null=True, blank=True)
    invoice_id = models.ForeignKey(AddhocInvoice, on_delete=models.CASCADE, null=True, blank=True)
    apply_coupon_status = models.BooleanField(default=False, null=True, blank=True)  # False=apply, True=applied
    coupon_id = models.ForeignKey(Coupon, on_delete=models.CASCADE, null=True, blank=True)

    DisplayList = ['id', 'user', 'assigncoupon_id', 'invoice_id', 'apply_coupon_status', 'coupon_id']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_usagescount'


class CustomerUsageHistory(BaseContent):
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    Adhocinvoice_id = models.OneToOneField(to=AddhocInvoice, on_delete=models.CASCADE, null=True, blank=True)
    # couponcode = models.CharField(max_length = 200)
    coupon_id = models.ForeignKey(Coupon, on_delete=models.CASCADE, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    is_creadited = models.BooleanField(max_length=200, null=True, blank=True)
    amount = models.FloatField(null=True, blank=True)

    DisplayList = ['id', 'user', 'Adhocinvoice_id', 'coupon_id', 'description', 'is_creadited', 'amount']
    searchable_fields = ['id']

    class Meta:
        db_table = 'paymentapp_customerusaagehistory'


class AllPaymentGatewayLog(BaseContent):
    data = models.JSONField()

    DisplayList = ['id', 'data']
    searchable_fields = ['id', 'data']

    class Meta:
        db_table = 'paymentapp_allpaymentgatewaylog'

    def __str__(self):
        return self.data


class PaymentGateways(BaseContent):
    name = models.CharField(max_length=1000,null=True,blank=True)
    description = models.TextField()

class PaymentServiceArea(BaseContent):
    payment_gateway_id = models.IntegerField(null=True,blank=True)
    country = models.CharField(max_length=1000,null=True,blank=True)

class PaymentGatewayConfigurations(BaseContent):
    payment_gateway_id = models.IntegerField(null=True,blank=True)
    market = models.CharField(max_length=1000,null=True,blank=True)
    api_key = models.CharField(max_length=1000,null=True,blank=True)
    secret_key = models.CharField(max_length=1000,null=True,blank=True)
    published_key = models.CharField(max_length=1000,null=True,blank=True)
    is_default = models.BooleanField(default=False)

class PaymentTransactions(BaseContent):
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    partment_product_id = models.IntegerField(null=True,blank=True)
    booking_attempt_id = models.IntegerField(null=True,blank=True)
    payment_gateway_id = models.IntegerField(null=True,blank=True)
    transaction_id = models.CharField(max_length=1000,null=True,blank=True)
    amount = models.FloatField(null=True,blank=True)
    currency =  models.CharField(max_length=1000,null=True,blank=True)
    status =  models.CharField(max_length=1000,null=True,blank=True)
    payment_method =  models.CharField(max_length=1000,null=True,blank=True)
    payment_gateway_response = models.JSONField(blank=True, null=True)
