from django.contrib import admin

from apps.billing.models import Invoice, InvoiceForecast, Income, IncomeForecast, ReconciliationPropertyAmountStatus


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = Invoice.DisplayList
    search_fields = Invoice.searchable_fields


@admin.register(InvoiceForecast)
class InvoiceForecastAdmin(admin.ModelAdmin):
    list_display = InvoiceForecast.DisplayList
    search_fields = InvoiceForecast.searchable_fields


@admin.register(Income)
class InvoiceForecastAdmin(admin.ModelAdmin):
    list_display = Income.DisplayList
    search_fields = Income.searchable_fields


@admin.register(IncomeForecast)
class IcomeForecastAdmin(admin.ModelAdmin):
    list_display = IncomeForecast.DisplayList
    search_fields = IncomeForecast.searchable_fields


@admin.register(ReconciliationPropertyAmountStatus)
class ReconciliationPropertyAmountStatusAdmin(admin.ModelAdmin):
    list_display = ReconciliationPropertyAmountStatus.DisplayList
    search_fields = ReconciliationPropertyAmountStatus.searchable_fields
