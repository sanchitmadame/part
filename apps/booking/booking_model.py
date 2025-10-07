from django.db import models

from apps.master.basecontent import BaseContent


class Booking(BaseContent):
    property_id = models.ForeignKey('properties.Property', on_delete=models.CASCADE, null=True, blank=True,
                                    related_name="property_id")
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True,
                             related_name="booking_user")
    start_season = models.ForeignKey('booking.Season', on_delete=models.SET_NULL, null=True, related_name='start_season')
    end_season = models.ForeignKey('booking.Season', on_delete=models.SET_NULL, null=True, related_name='end_season')
    end_year_start_season = models.ForeignKey('booking.Season', on_delete=models.SET_NULL, null=True, blank=True,
                                              related_name='end_year_start_season')
    end_year_end_season = models.ForeignKey('booking.Season', on_delete=models.SET_NULL, null=True, blank=True,
                                            related_name='end_year_end_season')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    star_nights = models.IntegerField(default=0, null=True, blank=True)
    lock_code = models.CharField(max_length=20, null=True, blank=True)
    lock_expires_at = models.DateTimeField(null=True, blank=True)
    lock_code_status_CHOICES = (
        (0, 'Request for code generation'),
        (1, 'Request for code regeneration'),
        (2, 'Code generated'),
    )
    lock_code_status = models.IntegerField(choices=lock_code_status_CHOICES, default=None, null=True, blank=True)
    request_extended_time = models.IntegerField(null=True, blank=True)
    request_extended_time_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Approved'),
    )
    request_extended_status = models.IntegerField(choices=request_extended_time_status_CHOICES, default=None, null=True,
                                                  blank=True)
    high_nights = models.IntegerField(null=True, blank=True)
    mid_nights = models.IntegerField(null=True, blank=True)
    low_nights = models.IntegerField(null=True, blank=True)
    is_edited = models.BooleanField(default=False, null=True, blank=True)
    booking_reason = models.CharField(max_length=255, null=True, blank=True)
    booking_details = models.JSONField(default=None, null=True, blank=True)
    booking_id = models.ForeignKey(to='self', null=True, blank=True, on_delete=models.CASCADE)
    booking_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Approved'),
        (3, 'Cancel Request'),
        (4, 'Approved Cancel Request'),
        (5, 'Rejected Cancel Request'),
    )
    booking_status = models.IntegerField(choices=booking_status_CHOICES, default=1)
    is_short_booking = models.BooleanField(default=False, null=True, blank=True)
    is_swap_booking = models.BooleanField(default=False, null=True, blank=True)
    booking_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    family_member = models.ForeignKey('accounts.User', null=True, blank=True, on_delete=models.CASCADE,
                                      related_name="family_members_user")
    co_owner_status__CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Approved')
    )
    familymemberbooking_status = models.IntegerField(choices=co_owner_status__CHOICES, default=None, null=True,
                                                     blank=True)

    DisplayList = ['id', 'property_id', 'user', 'start_season', 'end_season', 'start_date', 'end_date',
                   'booking_status', 'is_short_booking', 'is_swap_booking', 'booking_number', 'family_member']

    # searchable_fields = ['id','bookingrule_id','sharepattern','month','season','night','stay']

    class Meta:
        db_table = 'bookingapp_booking'
