from django.contrib import admin

from apps.landlord.models import MapRentalProperty, LandlordBooking, LandlordProperty, AccountManager


@admin.register(MapRentalProperty)
class MapRentalPropertyAdmin(admin.ModelAdmin):
    list_display = MapRentalProperty.DisplayList
    search_fields = MapRentalProperty.searchable_fields


@admin.register(LandlordBooking)
class MapRentalPropertyAdmin(admin.ModelAdmin):
    list_display = LandlordBooking.DisplayList
    search_fields = LandlordBooking.searchable_fields


@admin.register(LandlordProperty)
class LandlordPropertyAdmin(admin.ModelAdmin):
    list_display = LandlordProperty.DisplayList
    search_fields = LandlordProperty.searchable_fields


@admin.register(AccountManager)
class AccountManagerAdmin(admin.ModelAdmin):
    list_display = AccountManager.DisplayList
    search_fields = AccountManager.searchable_fields
