from django.contrib import admin

from apps.swap_booking.models import SwapBooking


@admin.register(SwapBooking)
class SwapBookingAdmin(admin.ModelAdmin):
    list_display = SwapBooking.DisplayList
    # search_fields = SwapBooking.searchable_fields
