from rest_framework import serializers

from apps.billing.models import InvoiceForecast, Income, Invoice, IncomeForecast


class InvoiceForecastViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceForecast
        fields = "__all__"


class IncomeSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    utilitycategory_name = serializers.CharField(read_only=True, source="utilitycategory_id.category_name")
    user_email = serializers.EmailField(read_only=True, source="user_id.email")

    class Meta:
        model = Income
        fields = "__all__"


class InvoiceViewSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    utilitycategory_name = serializers.CharField(read_only=True, source="utilitycategory_id.category_name")

    class Meta:
        model = Invoice
        fields = "__all__"


class IncomeForecastViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncomeForecast
        fields = "__all__"
