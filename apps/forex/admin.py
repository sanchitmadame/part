from django.contrib import admin

from apps.forex.models import ForexRate, ForexRateLog, DailyExchangeRate


@admin.register(ForexRate)
class ForexRateAdmin(admin.ModelAdmin):
    list_display = ForexRate.DisplayList
    search_fields = ForexRate.searchable_fields


@admin.register(ForexRateLog)
class ForexRateLogAdmin(admin.ModelAdmin):
    list_display = ForexRateLog.DisplayList
    search_fields = ForexRateLog.searchable_fields


@admin.register(DailyExchangeRate)
class DailyExchangeRateAdmin(admin.ModelAdmin):
    list_display = DailyExchangeRate.DisplayList
    search_fields = DailyExchangeRate.searchable_fields
