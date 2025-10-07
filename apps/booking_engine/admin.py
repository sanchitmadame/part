from django.contrib import admin

from apps.booking_engine.models import (TransactionMaster, BookingMaster, GuestInfo,
                            PropertyModel,PropertyPhotoGallery,PropertyAddress,
                            PropertyAmenities,PropertyPricing,PropertyDescription,
                            PropertyReview,PropertyRules,BedTypes,Gift)
from apps.rental.models import ErrorLogNotifier

admin.site.register(TransactionMaster)
admin.site.register(GuestInfo)
admin.site.register(PropertyPhotoGallery)
admin.site.register(PropertyAmenities)
admin.site.register(PropertyDescription)
admin.site.register(PropertyReview)
admin.site.register(PropertyRules)
admin.site.register(Gift)

@admin.register(PropertyModel)
class PropertyModelAdmin(admin.ModelAdmin):
    list_display = PropertyModel.DisplayList

@admin.register(BookingMaster)
class BookingMasterAdmin(admin.ModelAdmin):
    list_display = BookingMaster.DisplayList

@admin.register(PropertyPricing)
class PropertyPricingAdmin(admin.ModelAdmin):
    list_display = PropertyPricing.DisplayList

@admin.register(PropertyAddress)
class PropertyAddressAdmin(admin.ModelAdmin):
    list_display = PropertyAddress.DisplayList

admin.site.register(ErrorLogNotifier)
admin.site.register(BedTypes)
