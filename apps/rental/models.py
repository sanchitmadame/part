from django.db import models

from apps.master.models import BaseContent

class ContactUsRentalDetails(BaseContent):
    name = models.CharField(max_length=150, null=True, blank=True)
    email = models.EmailField(max_length=255, null=True, blank=True)
    phone_number_country_code = models.CharField(max_length=5, null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)
    call_time = models.CharField(max_length=10, choices=(('Morning', 'Morning'), ('Afternoon', 'Afternoon'), ('Night', 'Night')))
    area = models.CharField(max_length=60, null=True, blank=True)
    house_type = models.CharField(max_length=60, null=True, blank=True)

    DisplayList = ['id', 'name', 'email', 'phone_number_country_code', 'phone_number', 'call_time', 'area',
                   'house_type']
    searchable_fields = ['id', 'name']

    class Meta:
        ordering = ['-id']
        db_table = 'rental_contactusdetailsrental'

class ErrorLogNotifier(BaseContent):
    email_address = models.EmailField(null=True,blank=True)

    DisplayList = ['id', 'email_address','is_active']
    searchable_fields = ['email_address']
    class Meta:
        app_label = 'rental'

class ErrorLogModel(BaseContent):
    error_message = models.CharField(max_length=500,null=True,blank=True)
    source = models.CharField(max_length=50,null=True,blank=True)