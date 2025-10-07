from rest_framework import serializers

from apps.forex.models import ForexRate, DailyExchangeRate, ForexRateLog
from apps.master.models import Country


class ForexRateSerializer(serializers.ModelSerializer):
    base_currency = serializers.CharField(read_only=True, source="base_currency.name")
    target_currency = serializers.CharField(read_only=True, source="target_currency.name")

    class Meta:
        model = ForexRate
        fields = ['id', 'base_currency', 'target_currency', 'exchange_rate', 'date']


class ForexRateWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = ForexRate
        fields = '__all__'

    def to_internal_value(self, data):
        new_data = data.copy()
        try:
            new_data['base_currency'] = Country.objects.get(name=new_data.get('base_currency')).id
        except Country.DoesNotExist:
            raise Exception('Invalid base_currency.')

        try:
            new_data['target_currency'] = Country.objects.get(name=new_data.get('target_currency')).id
        except Country.DoesNotExist:
            raise Exception('Invalid target_currency.')

        return super().to_internal_value(new_data)

    def create(self, validated_data):
        if ForexRate.objects.filter(target_currency=validated_data['target_currency']).exists():
            raise Exception(f"ForexRate with {validated_data['target_currency']} is already available.")
        f_rate = super().create(validated_data=validated_data)
        _ = ForexRateLog.objects.create(forex_rate=f_rate, exchange_rate=f_rate.exchange_rate, date=f_rate.date)
        return f_rate

    def update(self, instance, validated_data):
        f_rate = super().update(instance=instance, validated_data=validated_data)

        forex_rate_log = ForexRateLog.objects.filter(forex_rate=f_rate).last()
        if forex_rate_log:
            forex_rate_log.end_date = f_rate.date
            forex_rate_log.save()

        _ = ForexRateLog.objects.create(forex_rate=f_rate, exchange_rate=f_rate.exchange_rate,date=f_rate.date)
        return f_rate


class DailyExchangeRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyExchangeRate
        fields = "__all__"
