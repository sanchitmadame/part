from django.db import models

from apps.master.models import BaseContent
from apps.booking_engine.models import PropertyModel


class MapRentalProperty(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    hostify_property_id = models.IntegerField(default=0)

    def __str__(self):
        return f'{self.user}'

    DisplayList = ['id', 'user', 'hostify_property_id']
    searchable_fields = ['id', 'user']

    class Meta:
        ordering = ["-id"]
        db_table = 'landlord_maprentalproperty'


class LandlordBooking(BaseContent):
    hostify_property_id = models.IntegerField()
    hostify_reservation_id = models.IntegerField()
    user = models.ForeignKey('accounts.User', on_delete=models.RESTRICT)
    status = models.CharField(max_length=10, choices=(('Pending', 'Pending'), ('Accepted', 'Accepted')))
    hostify_response = models.JSONField(null=True)
    start_date = models.DateField()
    end_date = models.DateField()

    DisplayList = ['id', 'hostify_property_id', 'hostify_reservation_id', 'user', 'status', 'start_date', 'end_date', 'hostify_response']
    searchable_fields = ['id', 'user']

    class Meta:
        ordering = ['-id']
        db_table = 'landlord_landlordbooking'


class LandlordProperty(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    property = models.ForeignKey(PropertyModel, on_delete=models.CASCADE)

    DisplayList = ['id', 'user', 'property']
    searchable_fields = ['id', 'user']

    class Meta:
        ordering = ['-id']
        db_table = 'landlord_landlordproperty'


class AccountManager(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='account_manager_users')
    landlord = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='account_manager_landlords')

    DisplayList = ['id', 'user', 'landlord']
    searchable_fields = ['id', 'user']

    class Meta:
        ordering = ['-id']
        db_table = 'landlord_accountmanager'

