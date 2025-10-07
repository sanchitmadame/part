from django.db import models

class NotificationType(models.Model):
    code = models.CharField(max_length=100, primary_key=True)
    description = models.CharField(max_length=200)

    class Meta:
        db_table = "notification_type"
        verbose_name = "Notification Type"
        verbose_name_plural = "Notification Types"

    def __str__(self):
        return self.code 