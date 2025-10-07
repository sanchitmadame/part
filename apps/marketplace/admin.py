from django.contrib import admin

from apps.marketplace.models import (
    ResaleProperty, InterestedUserForProperty, PropertyResalePurchaseLead, ShareTransferOTPVerifyStatus
)


@admin.register(ResaleProperty)
class ResalePropertyAdmin(admin.ModelAdmin):
    list_display = ResaleProperty.DisplayList
    search_fields = ResaleProperty.searchable_fields


@admin.register(InterestedUserForProperty)
class InterestedUserForPropertyAdmin(admin.ModelAdmin):
    list_display = InterestedUserForProperty.DisplayList
    search_fields = InterestedUserForProperty.searchable_fields


@admin.register(PropertyResalePurchaseLead)
class PropertyResalePurchaseLeadAdmin(admin.ModelAdmin):
    list_display = PropertyResalePurchaseLead.DisplayList
    search_fields = PropertyResalePurchaseLead.searchable_fields


@admin.register(ShareTransferOTPVerifyStatus)
class ShareTransferOTPVerifyStatusAdmin(admin.ModelAdmin):
    list_display = ShareTransferOTPVerifyStatus.DisplayList
    search_fields = ShareTransferOTPVerifyStatus.searchable_fields
