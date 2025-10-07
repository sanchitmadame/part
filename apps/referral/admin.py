from django.contrib import admin

from apps.referral.models import (
    ReffralMaster, ReffralUserType, ReffralCouponType, Campaign, Coupon, Wallet, CouponAssignment, WalletTransaction,
    Referral, Products
)


@admin.register(ReffralMaster)
class ReffralMasterAdmin(admin.ModelAdmin):
    list_display = ReffralMaster.DisplayList
    search_fields = ReffralMaster.searchable_fields


@admin.register(ReffralUserType)
class ReffralUserTypeAdmin(admin.ModelAdmin):
    list_display = ReffralUserType.DisplayList
    search_fields = ReffralUserType.searchable_fields


@admin.register(ReffralCouponType)
class ReffralCouponTypeAdmin(admin.ModelAdmin):
    list_display = ReffralCouponType.DisplayList
    search_fields = ReffralCouponType.searchable_fields


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = Campaign.DisplayList
    search_fields = Campaign.searchable_fields


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = Coupon.DisplayList
    search_fields = Coupon.searchable_fields


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = Wallet.DisplayList
    search_fields = Wallet.searchable_fields


@admin.register(CouponAssignment)
class CouponAssignmentAdmin(admin.ModelAdmin):
    list_display = CouponAssignment.DisplayList
    search_fields = CouponAssignment.searchable_fields


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = WalletTransaction.DisplayList
    search_fields = WalletTransaction.searchable_fields


@admin.register(Referral)
class Referral(admin.ModelAdmin):
    list_display = Referral.DisplayList
    search_fields = Referral.searchable_fields


@admin.register(Products)
class Products(admin.ModelAdmin):
    list_display = Products.DisplayList
    search_fields = Products.searchable_fields
