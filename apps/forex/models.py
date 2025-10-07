from django.db import models
from apps.master.basecontent import BaseContent
from apps.master.models import Country


# Create your models here.
class ForexRate(BaseContent):
    base_currency = models.ForeignKey(to=Country, on_delete=models.CASCADE, related_name="base_currency_rates")
    target_currency = models.ForeignKey(to=Country, on_delete=models.CASCADE, related_name="target_currency_rates")
    exchange_rate = models.FloatField()
    date = models.DateField()

    DisplayList = ['id', 'base_currency', 'target_currency', 'exchange_rate', 'date']
    searchable_fields = ['id']

    class Meta:
        db_table = 'forexapp_forexrate'


class ForexRateLog(BaseContent):
    forex_rate = models.ForeignKey(to=ForexRate, on_delete=models.CASCADE, related_name='logs')
    exchange_rate = models.FloatField()
    date = models.DateField()
    end_date = models.DateField(null=True, blank=True)

    DisplayList = ['id', 'forex_rate_id', 'exchange_rate', 'date', 'end_date']
    searchable_fields = ['id']

    class Meta:
        db_table = 'forexapp_forexratelog'


class DailyExchangeRate(BaseContent):
    date = models.DateField(auto_now=True)
    base_currency = models.CharField(max_length=10)
    conversion_rates = models.JSONField()

    DisplayList = ['id', 'date', 'base_currency', 'conversion_rates']
    searchable_fields = ['id']

    class Meta:
        db_table = 'forexapp_dailyexchangerate'
