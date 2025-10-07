from django.contrib import admin

from apps.properties.models import (
    PropertyType, Property, PropertyOtherImage, PropertyRealImage, PropertyFloorImage, PropertyShare, PropertyPricing,
    PropertyAmenity, PropertySpecification, PropertyRibbon, PropertyHolidayRule, PropertyPurchaseLead,
    UserAppreciationPrice, UserQuota, UserPropertyAgreement, PropertyQuoterlySharePricing, PropertyManager,
    MaintenanceDays, WishList, BidNow
)


# Register your models here.

# admin.site.register(PropertyType)
@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = PropertyType.DisplayList
    search_fields = PropertyType.searchable_fields


# admin.site.register(Property)
@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = Property.DisplayList
    search_fields = Property.searchable_fields


# admin.site.register(PropertyOtherImage)
@admin.register(PropertyOtherImage)
class PropertyOtherImageAdmin(admin.ModelAdmin):
    list_display = PropertyOtherImage.DisplayList
    # search_fields = PropertyOtherImage.searchable_fields


@admin.register(PropertyRealImage)
class PropertyRealImageAdmin(admin.ModelAdmin):
    list_display = PropertyRealImage.DisplayList


# admin.site.register(PropertyFloorImage)
@admin.register(PropertyFloorImage)
class PropertyFloorImageAdmin(admin.ModelAdmin):
    list_display = PropertyFloorImage.DisplayList
    search_fields = PropertyFloorImage.searchable_fields


# admin.site.register(PropertyShare)
@admin.register(PropertyShare)
class PropertyShareAdmin(admin.ModelAdmin):
    list_display = PropertyShare.DisplayList
    search_fields = PropertyShare.searchable_fields


# admin.site.register(PropertyPricing)
@admin.register(PropertyPricing)
class PropertyPricingAdmin(admin.ModelAdmin):
    list_display = PropertyPricing.DisplayList
    search_fields = PropertyPricing.searchable_fields


# admin.site.register(PropertyAmenity)
@admin.register(PropertyAmenity)
class PropertyAmenityAdmin(admin.ModelAdmin):
    list_display = PropertyAmenity.DisplayList
    search_fields = PropertyAmenity.searchable_fields


# admin.site.register(PropertySpecification)
@admin.register(PropertySpecification)
class PropertySpecificationAdmin(admin.ModelAdmin):
    list_display = PropertySpecification.DisplayList
    search_fields = PropertySpecification.searchable_fields


# admin.site.register(PropertyRibbon)
@admin.register(PropertyRibbon)
class PropertyRibbonAdmin(admin.ModelAdmin):
    list_display = PropertyRibbon.DisplayList
    search_fields = PropertyRibbon.searchable_fields


# admin.site.register(PropertyHolidayRule)
@admin.register(PropertyHolidayRule)
class PropertyHolidayRuleAdmin(admin.ModelAdmin):
    list_display = PropertyHolidayRule.DisplayList
    search_fields = PropertyHolidayRule.searchable_fields


# admin.site.register(PropertyPurchaseLead)
@admin.register(PropertyPurchaseLead)
class PropertyPurchaseLeadAdmin(admin.ModelAdmin):
    list_display = PropertyPurchaseLead.DisplayList
    search_fields = PropertyPurchaseLead.searchable_fields


@admin.register(UserAppreciationPrice)
class UserAppreciationPriceAdmin(admin.ModelAdmin):
    list_display = UserAppreciationPrice.DisplayList


@admin.register(UserQuota)
class UserQuotaAdmin(admin.ModelAdmin):
    list_display = ['id', 'year', 'property_id', 'propertypurchaselead_id', 'season_id', 'total_allocated_nights',
                    'total_allocated_stays', 'available_nights', 'available_stays']


# admin.site.register(UserPropertyAgreement)
@admin.register(UserPropertyAgreement)
class UserPropertyAgreementAdmin(admin.ModelAdmin):
    list_display = UserPropertyAgreement.DisplayList
    # search_fields = UserPropertyAgreement.searchable_fields


@admin.register(PropertyQuoterlySharePricing)
class PropertyQuoterlySharePricingAdmin(admin.ModelAdmin):
    list_display = PropertyQuoterlySharePricing.DisplayList
    search_fields = PropertyQuoterlySharePricing.searchable_fields


@admin.register(PropertyManager)
class PropertyManagerAdmin(admin.ModelAdmin):
    list_display = PropertyManager.DisplayList
    # search_fields = PropertyQuoterlySharePricing.searchable_fields


@admin.register(MaintenanceDays)
class MaintenanceDaysAdmin(admin.ModelAdmin):
    list_display = MaintenanceDays.DisplayList
    # search_fields = PropertyQuoterlySharePricing.searchable_fields


@admin.register(WishList)
class WishListAdmin(admin.ModelAdmin):
    list_display = WishList.DisplayList
    search_fields = WishList.searchable_fields


@admin.register(BidNow)
class BidNowAdmin(admin.ModelAdmin):
    list_display = BidNow.DisplayList
    search_fields = BidNow.searchable_fields
