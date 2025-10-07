from django.db import models

from apps.master.basecontent import BaseContent
from apps.properties.models import Property, PropertyPurchaseLead


class ResaleProperty(BaseContent):
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    propertypurchaselead_id = models.ForeignKey(to=PropertyPurchaseLead, on_delete=models.CASCADE, null=True)
    amount = models.FloatField(null=True, blank=True, default=0)
    user_amount = models.FloatField(null=True, blank=True, default=0)
    share = models.IntegerField()
    resale_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Approved'),
        (3, 'Approved Price change')
    )
    resale_request_status = models.IntegerField(choices=resale_status_CHOICES, default=1)
    owner_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Accepted'),
        (3, 'Requested for Price Change')
    )
    owner_action = models.IntegerField(choices=owner_status_CHOICES, default=1)
    approve_date = models.DateField(null=True)
    minimum_amount = models.FloatField(null=True, blank=True, default=0)
    maximum_amount = models.FloatField(null=True, blank=True, default=0)
    is_sold_share = models.BooleanField(default=False)

    DisplayList = ['id', 'user', 'property_id']
    searchable_fields = ['id', 'user', 'property_id']

    class Meta:
        db_table = 'marketplaceapp_resaleproperty'

    def __str__(self):
        return f"{self.user.primary_email} - {self.property_id.title}"


class InterestedUserForProperty(BaseContent):
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    is_active_status = models.BooleanField(default=False)

    DisplayList = ['id', 'user', 'property_id', 'is_active_status']
    searchable_fields = ['id', 'user', 'property_id', 'is_active_status']

    class Meta:
        db_table = 'marketplaceapp_interesteduserforproperty'


class PropertyResalePurchaseLead(BaseContent):
    resaleproperty_id = models.ForeignKey(to=ResaleProperty, on_delete=models.CASCADE, null=True)
    # TODO: Remove nullable after data migration from UserAuth to User
    old_user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='old_user_id', null=True, blank=True)
    # TODO: Remove nullable after data migration from UserAuth to User
    new_user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='new_user_id', null=True, blank=True)
    old_user_purchaserequest_lead = models.ForeignKey(to=PropertyPurchaseLead, on_delete=models.CASCADE)
    propertyresale_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Accepted')
    )
    status = models.IntegerField(choices=propertyresale_status_CHOICES, default=1)

    DisplayList = ['id', 'resaleproperty_id', 'old_user', 'new_user', 'old_user_purchaserequest_lead',
                   'status']
    searchable_fields = ['id', 'status', 'is_active_status']

    class Meta:
        db_table = 'marketplaceapp_propertyresalepurchaselead'

    def __str__(self):
        return f"share transfer from {self.old_user.primary_email} to {self.new_user.primary_email}"


class ShareTransferOTPVerifyStatus(BaseContent):
    propertyresalepurchaselead_id = models.ForeignKey(to=PropertyResalePurchaseLead, on_delete=models.CASCADE)
    old_user_auth_status = models.BooleanField(default=False)
    new_user_auth_status = models.BooleanField(default=False)

    DisplayList = ['id', 'propertyresalepurchaselead_id', 'old_user_auth_status', 'new_user_auth_status']
    searchable_fields = ['id', 'old_user_auth_status', 'new_user_auth_status']

    class Meta:
        db_table = 'marketplaceapp_sharetransferotpverifystatus'
