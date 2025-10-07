from django.contrib import admin
from apps.rental.models import ContactUsRentalDetails


@admin.register(ContactUsRentalDetails)
class ContactUsRentalDetailsAdmin(admin.ModelAdmin):
    list_display = ContactUsRentalDetails.DisplayList
    search_fields = ContactUsRentalDetails.searchable_fields
# Register your models here.
