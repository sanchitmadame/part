from django.db import models
from apps.booking.booking_model import Booking
from apps.master.basecontent import BaseContent
from apps.properties.models import Property


class SwapBooking(BaseContent):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    # property = models.ForeignKey(Property, on_delete=models.CASCADE, null=True,blank=True)
    old_user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='old_user')
    new_user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='new_user', null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    request_status = (
        (0, 'Reject'),
        (1, 'Pending'),
        (2, 'Approved'),
    )
    is_swap_request_approved = models.IntegerField(choices=request_status, default=1)
    booking_number = models.CharField(max_length=15, unique=True, null=True, blank=True)

    DisplayList = ['id', 'booking', 'old_user', 'new_user', 'start_date', 'end_date', 'is_swap_request_approved',
                   'booking_number']

    class Meta:
        db_table = 'bookingapp_SwapBookingRequest'
