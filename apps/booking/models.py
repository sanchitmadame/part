import io
import mimetypes

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models

from apps.master.basecontent import BaseContent
from apps.master.image_compress import compress_image
from apps.master.models import City

# Import the main Booking model from booking_model.py
from .booking_model import Booking


class BookingType(BaseContent):
    booking_type_name = models.CharField(max_length=255, unique=True)
    type_image = models.FileField(upload_to='booking_type_images', blank=True, null=True)
    DisplayList = ['id', 'booking_type_name', 'type_image']
    searchable_fields = ['id', 'booking_type_name', 'type_image']

    class Meta:
        db_table = 'bookingapp_bookingtype'

    def __str__(self):
        return self.booking_type_name

    def save(self, *args, **kwargs):
        if self.type_image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.type_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.type_image)

                if compressed_image:
                    self.type_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.type_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super().save(*args, **kwargs)


class BookingRule(BaseContent):
    city_id = models.OneToOneField(to=City, on_delete=models.CASCADE, null=True)
    is_short_booking_available = models.BooleanField(default=False)
    booking_cycle = models.CharField(max_length=255, choices=[('0', 'Weekly'), ('1', 'Custom')])
    total_number_of_booking = models.IntegerField()
    number_of_normal_booking = models.IntegerField()
    number_of_star_night_booking = models.IntegerField()
    booking_cycle_day = models.JSONField()
    allow_booking_months = models.JSONField()
    booking_rule_name = models.CharField(max_length=255, unique=True)
    after_days = models.IntegerField(blank=True, null=True)
    till_days = models.IntegerField(blank=True, null=True)
    cancellations_day = models.IntegerField(blank=True, null=True)

    DisplayList = ['id', 'is_short_booking_available', 'booking_cycle', 'booking_cycle_day', 'allow_booking_months',
                   'booking_rule_name', 'after_days', 'till_days']
    searchable_fields = ['id']

    class Meta:
        db_table = 'bookingapp_bookingrule'

    def __str__(self):
        return self.booking_rule_name


class MaximumBookingNightsCount(BaseContent):
    booking_type_id = models.ForeignKey(to=BookingType, on_delete=models.CASCADE)
    booking_rule_id = models.ForeignKey(to=BookingRule, on_delete=models.CASCADE)
    maximum_number_of_active_bookings = models.PositiveIntegerField()
    DisplayList = ['id', 'booking_type_id', 'booking_rule_id', 'maximum_number_of_active_bookings']
    searchable_fields = ['id', 'booking_type_id', 'booking_rule_id', 'maximum_number_of_active_bookings']

    class Meta:
        db_table = 'bookingapp_maximumbookingnightscount'


class Season(BaseContent):  # High Mid Low
    season_name = models.CharField(max_length=255, unique=True)
    calender_colour_code = models.CharField(max_length=20)
    icon = models.FileField(upload_to="season_icon")
    position = models.IntegerField(default=0, null=True, blank=True)

    DisplayList = ['id', 'season_name', 'calender_colour_code', 'icon']
    searchable_fields = ['id', 'season_name', 'calender_colour_code', 'icon']

    class Meta:
        db_table = 'bookingapp_season'

    def __str__(self):
        return self.season_name

    def save(self, *args, **kwargs):
        if self.icon:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.icon.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.icon)

                if compressed_image:
                    self.icon = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.icon.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super().save(*args, **kwargs)


class HolidayPlan(BaseContent):
    city_id = models.ForeignKey(to=City, on_delete=models.CASCADE)
    property_season_id = models.ForeignKey(to=Season, on_delete=models.CASCADE, null=True)
    holiday_plan_name = models.CharField(max_length=255, null=True, blank=True)
    holiday_start_date = models.DateField()
    holiday_end_date = models.DateField()
    is_start_night = models.BooleanField(default=False, null=True, blank=True)
    is_holiday = models.BooleanField(default=False, null=True, blank=True)
    is_editable = models.BooleanField(default=True)
    holiday_name = models.CharField(max_length=255, null=True, blank=True)

    DisplayList = ['id', 'city_id', 'property_season_id', 'holiday_start_date', 'holiday_end_date', 'is_start_night',
                   'is_holiday']
    searchable_fields = ['id', 'city_id']

    class Meta:
        db_table = 'bookingapp_holidayplan'

    # def __str__(self):
    #     return self.holiday_plan_name


class QuotaManagement(BaseContent):
    bookingrule_id = models.ForeignKey(to=BookingRule, on_delete=models.CASCADE)
    sharepattern = models.IntegerField()
    month = models.IntegerField()
    season = models.ForeignKey(to=Season, on_delete=models.CASCADE)
    night = models.IntegerField()
    stay = models.IntegerField()

    DisplayList = ['id', 'bookingrule_id', 'sharepattern', 'month', 'season', 'night', 'stay']
    searchable_fields = ['id', 'bookingrule_id', 'sharepattern', 'month', 'season', 'night', 'stay']

    class Meta:
        db_table = 'bookingapp_quotamanagement'


class ReferralTable(BaseContent):
    REFERRAL_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
    ]
    reffer_to = models.EmailField(max_length=254)
    stage_completed = models.CharField(max_length=50, default='Code Sent')
    referral_code = models.CharField(default="mz82c0", max_length=50)
    campaign_code = models.CharField(max_length=50, null=True, blank=True)
    referred_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, blank=True, null=True)
    reffer_by_admin = models.BooleanField(default=False, null=True, blank=True)
    referral_apply_date = models.DateField(null=True)
    reffer_status = models.CharField(max_length=100, default='Pending', choices=REFERRAL_STATUS_CHOICES)
    is_coupon_allocated = models.BooleanField(default=False, null=True, blank=True)
    referral_date = models.DateTimeField(null=True, blank=True)

    DisplayList = ['id', 'reffer_to', 'stage_completed', 'referral_code', 'campaign_code', 'referred_by',
                   'reffer_by_admin', 'referral_apply_date', 'reffer_status', 'is_coupon_allocated']

    class Meta:
        db_table = 'bookingapp_referraltable'

    # def __str__(self):
    #     return f"{self.referrer.username} referred {self.referred.username}"
