from django.contrib import admin

from apps.master.models import (
    Country, State, City, Amenities, Specification, FAQCategory, FAQAnswer, Banner, UtilityCategory, RoleMasterCategory,
    RoleMaster, PropertySharePattern, SharePattern, Occasion, RelationShip, HomeBanner, InvestorsLogo, LeadType,
    WebsiteLead, ContUsQueType, ContactUs, OfficeAddressMaster
)


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = Country.DisplayList
    search_fields = Country.searchable_fields


# admin.site.register(State)
@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = State.DisplayList
    search_fields = State.searchable_fields
    filter_fields = State.filter_fields


# admin.site.register(City)
@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = City.DisplayList
    search_fields = City.searchable_fields


# admin.site.register(Amenities)
@admin.register(Amenities)
class AmenitiesAdmin(admin.ModelAdmin):
    list_display = Amenities.DisplayList
    search_fields = Amenities.searchable_fields


# admin.site.register(Specification)
@admin.register(Specification)
class SpecificationAdmin(admin.ModelAdmin):
    list_display = Specification.DisplayList
    search_fields = Specification.searchable_fields

# admin.site.register(FAQCategory)


@admin.register(FAQCategory)
class FAQCategoryAdmin(admin.ModelAdmin):
    list_display = FAQCategory.DisplayList
    search_fields = FAQCategory.searchable_fields


# admin.site.register(FAQAnswer)
@admin.register(FAQAnswer)
class FAQAnswerAdmin(admin.ModelAdmin):
    list_display = FAQAnswer.DisplayList
    search_fields = FAQAnswer.searchable_fields


# admin.site.register(Banner)
@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = Banner.DisplayList
    search_fields = Banner.searchable_fields


# admin.site.register(UtilityCategory)
@admin.register(UtilityCategory)
class UtilityCategoryAdmin(admin.ModelAdmin):
    list_display = UtilityCategory.DisplayList
    search_fields = UtilityCategory.searchable_fields


# admin.site.register(RoleMasterCategory)
@admin.register(RoleMasterCategory)
class RoleMasterCategoryAdmin(admin.ModelAdmin):
    list_display = RoleMasterCategory.DisplayList
    search_fields = RoleMasterCategory.searchable_fields


# admin.site.register(RoleMaster)
@admin.register(RoleMaster)
class RoleMasterAdmin(admin.ModelAdmin):
    list_display = RoleMaster.DisplayList
    search_fields = RoleMaster.searchable_fields


# admin.site.register(PropertySharePattern)
@admin.register(PropertySharePattern)
class PropertySharePatternAdmin(admin.ModelAdmin):
    list_display = PropertySharePattern.DisplayList
    search_fields = PropertySharePattern.searchable_fields


@admin.register(SharePattern)
class SharePatternAdmin(admin.ModelAdmin):
    list_display = SharePattern.DisplayList

@admin.register(Occasion)
class OccasionAdmin(admin.ModelAdmin):
    list_display = Occasion.DisplayList
    search_fields = Occasion.searchable_fields

@admin.register(RelationShip)
class RelationShipAdmin(admin.ModelAdmin):
    list_display = RelationShip.DisplayList
    search_fields = RelationShip.searchable_fields

@admin.register(HomeBanner)
class HomeBannerAdmin(admin.ModelAdmin):
    list_display = HomeBanner.DisplayList

@admin.register(InvestorsLogo)
class InvestorsLogoAdmin(admin.ModelAdmin):
    list_display = InvestorsLogo.DisplayList

@admin.register(LeadType)
class LeadTypeAdmin(admin.ModelAdmin):
    list_display = LeadType.DisplayList

@admin.register(WebsiteLead)
class WebsiteLeadAdmin(admin.ModelAdmin):
    list_display = WebsiteLead.DisplayList

@admin.register(ContUsQueType)
class ContUsQueTypeAdmin(admin.ModelAdmin):
    list_display = ContUsQueType.DisplayList

@admin.register(ContactUs)
class ContactUsAdmin(admin.ModelAdmin):
    list_display = ContactUs.DisplayList

@admin.register(OfficeAddressMaster)
class OfficeAddressMasterAdmin(admin.ModelAdmin):
    list_display = OfficeAddressMaster.DisplayList
