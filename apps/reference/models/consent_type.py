from django.db import models

class ConsentType(models.Model):
    code = models.CharField(max_length=100, primary_key=True)
    description = models.CharField(max_length=200)

    class Meta:
        db_table = "consent_type"
        verbose_name = "Consent Type"
        verbose_name_plural = "Consent Types"

    def __str__(self):
        return self.code 