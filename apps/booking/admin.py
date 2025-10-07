from django.contrib import admin

from apps.booking.models import Booking
from apps.booking.models import (
    BookingType, BookingRule, MaximumBookingNightsCount, Season, HolidayPlan,  QuotaManagement, ReferralTable
)


@admin.register(BookingType)
class BookingTypeAdmin(admin.ModelAdmin):
    list_display = BookingType.DisplayList
    search_fields = BookingType.searchable_fields


@admin.register(BookingRule)
class BookingRuleAdmin(admin.ModelAdmin):
    list_display = BookingRule.DisplayList
    search_fields = BookingRule.searchable_fields


@admin.register(MaximumBookingNightsCount)
class MaximumBookingNightsCountAdmin(admin.ModelAdmin):
    list_display = MaximumBookingNightsCount.DisplayList
    search_fields = MaximumBookingNightsCount.searchable_fields


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = Season.DisplayList
    search_fields = Season.searchable_fields


@admin.register(HolidayPlan)
class HolidayPlanAdmin(admin.ModelAdmin):
    list_display = HolidayPlan.DisplayList
    search_fields = HolidayPlan.searchable_fields


@admin.register(QuotaManagement)
class QuotaManagementAdmin(admin.ModelAdmin):
    list_display = QuotaManagement.DisplayList
    search_fields = QuotaManagement.searchable_fields


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = Booking.DisplayList
    # search_fields = Booking.searchable_fields


@admin.register(ReferralTable)
class ReferralTableAdmin(admin.ModelAdmin):
    list_display = ReferralTable.DisplayList
    # search_fields = Booking.searchable_fields
