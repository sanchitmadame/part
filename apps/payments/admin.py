from django.contrib import admin

from apps.payments.models import (
    PaymentGatewayCustomer, AddhocInvoice, LineItem, ExtraCharges, Discount, NewSubscriptionData, BillinCycle,
    uploadbill, DigitalBudgetCategory, AssignCoupon, DigitalBudget, TotalDigitalBudget, CouponDummy, UsagesCount,
    CustomerUsageHistory
)


@admin.register(PaymentGatewayCustomer)
class PaymentGatewayCustomerAdmin(admin.ModelAdmin):
    list_display = PaymentGatewayCustomer.DisplayList
    search_fields = PaymentGatewayCustomer.searchable_fields


@admin.register(AddhocInvoice)
class AddhocInvoiceAdmin(admin.ModelAdmin):
    list_display = AddhocInvoice.DisplayList
    search_fields = AddhocInvoice.searchable_fields


@admin.register(LineItem)
class LineItemAdmin(admin.ModelAdmin):
    list_display = LineItem.DisplayList
    search_fields = LineItem.searchable_fields


@admin.register(ExtraCharges)
class ExtraChargesAdmin(admin.ModelAdmin):
    list_display = ExtraCharges.DisplayList
    search_fields = ExtraCharges.searchable_fields


@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = Discount.DisplayList
    search_fields = Discount.searchable_fields

@admin.register(NewSubscriptionData)
class DiscountAdmin(admin.ModelAdmin):
    list_display = NewSubscriptionData.DisplayList
    search_fields = NewSubscriptionData.searchable_fields

@admin.register(BillinCycle)
class DiscountAdmin(admin.ModelAdmin):
    list_display = BillinCycle.DisplayList
    search_fields = BillinCycle.searchable_fields


@admin.register(uploadbill)
class DiscountAdmin(admin.ModelAdmin):
    list_display = uploadbill.DisplayList
    search_fields = uploadbill.searchable_fields

@admin.register(DigitalBudgetCategory)
class DiscountAdmin(admin.ModelAdmin):
    list_display = DigitalBudgetCategory.DisplayList
    search_fields = DigitalBudgetCategory.searchable_fields


@admin.register(AssignCoupon)
class DiscountAdmin(admin.ModelAdmin):
    list_display = AssignCoupon.DisplayList
    search_fields = AssignCoupon.searchable_fields


@admin.register(DigitalBudget)
class DiscountAdmin(admin.ModelAdmin):
    list_display = DigitalBudget.DisplayList
    search_fields = DigitalBudget.searchable_fields


@admin.register(TotalDigitalBudget)
class DiscountAdmin(admin.ModelAdmin):
    list_display = TotalDigitalBudget.DisplayList
    search_fields = TotalDigitalBudget.searchable_fields


@admin.register(CouponDummy)
class DiscountAdmin(admin.ModelAdmin):
    list_display = CouponDummy.DisplayList
    search_fields = CouponDummy.searchable_fields


@admin.register(UsagesCount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = UsagesCount.DisplayList
    search_fields = UsagesCount.searchable_fields

    
@admin.register(CustomerUsageHistory)
class DiscountAdmin(admin.ModelAdmin):
    list_display = CustomerUsageHistory.DisplayList
    search_fields = CustomerUsageHistory.searchable_fields
