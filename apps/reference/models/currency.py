from django.db import models

class Currency(models.Model):
    code = models.CharField(max_length=3, primary_key=True)  # ISO 4217
    name = models.CharField(max_length=50)
    symbol = models.CharField(max_length=8, blank=True, null=True)

    class Meta:
        db_table = "currency"
        verbose_name = "Currency"
        verbose_name_plural = "Currencies"

    def __str__(self):
        return self.code 