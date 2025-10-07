from django.contrib import admin

from apps.investor.models import (
    SharePriceMaster, OfferPriceMaster, SharePurchaseLimitMaster, OnboardingStepMaster, KnowledgeMaster,
    ProfileStatus, UserOrder, Wallet, WalletTransaction, WalletLog, UserOrderLegalDocument
)


@admin.register(SharePriceMaster)
class SharePriceMasterAdmin(admin.ModelAdmin):
    list_display = SharePriceMaster.display_list
    search_fields = SharePriceMaster.searchable_fields


@admin.register(OfferPriceMaster)
class OfferPriceMasterAdmin(admin.ModelAdmin):
    list_display = OfferPriceMaster.display_list
    search_fields = OfferPriceMaster.searchable_fields


@admin.register(SharePurchaseLimitMaster)
class SharePurchaseLimitMasterAdmin(admin.ModelAdmin):
    list_display = SharePurchaseLimitMaster.display_list
    search_fields = SharePurchaseLimitMaster.searchable_fields


@admin.register(KnowledgeMaster)
class KnowledgeMasterAdmin(admin.ModelAdmin):
    list_display = KnowledgeMaster.display_list
    search_fields = KnowledgeMaster.searchable_fields


@admin.register(OnboardingStepMaster)
class OnboardingStepMasterAdmin(admin.ModelAdmin):
    list_display = OnboardingStepMaster.display_list
    search_fields = OnboardingStepMaster.searchable_fields


@admin.register(ProfileStatus)
class ProfileStatusAdmin(admin.ModelAdmin):
    list_display = ProfileStatus.display_list
    search_fields = ProfileStatus.searchable_fields


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = Wallet.display_list
    search_fields = Wallet.searchable_fields


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = WalletTransaction.display_list
    search_fields = WalletTransaction.searchable_fields


@admin.register(WalletLog)
class WalletLogAdmin(admin.ModelAdmin):
    list_display = WalletLog.display_list
    search_fields = WalletLog.searchable_fields


@admin.register(UserOrder)
class UserOrderAdmin(admin.ModelAdmin):
    list_display = UserOrder.display_list
    search_fields = UserOrder.searchable_fields


@admin.register(UserOrderLegalDocument)
class UserOrderLegalDocumentAdmin(admin.ModelAdmin):
    list_display = UserOrderLegalDocument.display_list
    search_fields = UserOrderLegalDocument.searchable_fields
