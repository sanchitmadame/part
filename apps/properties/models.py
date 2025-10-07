import io
import mimetypes

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.utils import timezone

from ckeditor.fields import RichTextField

from apps.master.image_compress import compress_image
from apps.forex.models import DailyExchangeRate
from apps.master.basecontent import BaseContent
from apps.booking.models import BookingRule, Season, HolidayPlan
from apps.master.models import Country, State, City, Amenities, Specification


class PropertyType(BaseContent):
    name = models.CharField(max_length=225)
    icon = models.FileField(upload_to="Type_Icon")

    DisplayList = ['id', 'name', 'icon']
    searchable_fields = ['id', 'name', 'icon']

    class Meta:
        db_table = 'propertyapp_propertytype'

    def __str__(self):
        return self.name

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


class Property(BaseContent):
    property_type_id = models.ForeignKey(to=PropertyType, on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE, null=True, blank=True)
    state_id = models.ForeignKey(to=State, on_delete=models.CASCADE, null=True, blank=True)
    city_id = models.ForeignKey(to=City, on_delete=models.CASCADE)
    title = models.CharField(max_length=500, unique=True)
    description = RichTextField()
    slug = models.SlugField(unique=True)
    unit_number = models.CharField(max_length=20, null=True)
    region = models.CharField(max_length=100, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)  # default=None    or  blank=True, default='0'
    longitude = models.DecimalField(max_digits=9, decimal_places=6)  # default=None
    is_nearby_airport = models.BooleanField(default=False)
    is_nearby_port = models.BooleanField(default=False)
    sqmeter = models.IntegerField()  # default=0
    main_image = models.FileField(upload_to='Property_Main_Image')
    video_link = models.URLField(blank=True, null=True)
    video_link_3D = models.URLField(blank=True, null=True)
    main_floor_image = models.FileField(upload_to='Property_Floor_Image')
    rate_of_interest = models.FloatField(blank=True, null=True, default=0)  # default=None
    is_buy_now_pay_later = models.BooleanField(default=False)
    is_owner_can_rent_it = models.BooleanField(default=False)
    is_show_share_price = models.BooleanField(default=True)
    is_allow_booking = models.BooleanField(default=True)
    is_property_status = models.BooleanField(default=True)
    is_property_archive = models.BooleanField(default=False)
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True, null=True)
    zipcode = models.CharField(max_length=20)
    compound = models.CharField(max_length=20, blank=True, null=True)
    unit = models.CharField(max_length=20, blank=True, null=True)
    add_property_status = models.BooleanField(default=False)
    add_currency_status = models.BooleanField(default=False)
    add_amenity_status = models.BooleanField(default=False)
    add_specification_status = models.BooleanField(default=False)
    add_image_and_amenities_status = models.BooleanField(default=False)
    add_holiday_status = models.BooleanField(default=False)
    is_resale = models.BooleanField(default=False)
    home_page_listing = models.BooleanField(default=False, null=True)
    home_page_listing_position_status_CHOICES = (
        (0, 'unlisted'),
        (1, '1'),
        (2, '2'),
        (3, '3'),
        (4, '4'),
        (5, '5'),
        (6, '6'),
        (7, '7'),
        (8, '8'),
        (9, '9'),
        (10, '10'),
        (11, '11'),
        (12, '12'),
        (13, '13'),
        (14, '14'),
        (15, '15'),
        (16, '16'),
        (17, '17'),
        (18, '18'),
        (19, '19'),
        (20, '20'),
        (21, '21'),
        (22, '22'),
        (23, '23'),
        (24, '24'),
        (25, '25'),
        (26, '26'),
        (27, '27'),
        (28, '28'),
        (29, '29'),
        (30, '30'),
        (31, '31'),
        (32, '32'),
        (33, '33'),
        (34, '34'),
        (35, '35'),
        (36, '36'),
        (37, '37'),
        (38, '38'),
        (39, '39'),
        (40, '40'),

    )
    home_page_listing_position = models.IntegerField(choices=home_page_listing_position_status_CHOICES, default=0)

    def calculate_price_in_currency(self, target_currency_country_id):
        base_currency = PropertyPricing.objects.filter(property_id=self.id).last()
        target_currency_country = Country.objects.get(id=target_currency_country_id)
        pricing_entry = PropertyPricing.objects.filter(property_id=self.id,
                                                       country_id=target_currency_country_id).last()
        if pricing_entry:
            context = {
                'currency': target_currency_country.currency,
                'per_share_amount': pricing_entry.per_share_amount
            }
            return context
        else:
            dailyexchangerateobj = DailyExchangeRate.objects.get(base_currency=base_currency.country_id.currency)
            conversion_rates = dailyexchangerateobj.conversion_rates
            eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
            exchangeamount = round(float(base_currency.per_share_amount) * eur_conversion_rate, 2)
            context = {
                'currency': target_currency_country.currency,
                'per_share_amount': exchangeamount
            }

            return context

    def calculate_price_in_currency_detail(self, target_currency_country_id):
        base_currency = PropertyPricing.objects.filter(property_id=self.id).last()
        target_currency_country = Country.objects.get(id=target_currency_country_id)
        pricing_entry = PropertyPricing.objects.filter(property_id=self.id,
                                                       country_id=target_currency_country_id).last()
        if pricing_entry:
            context = {
                'currency': target_currency_country.currency,
                'per_share_amount': pricing_entry.per_share_amount,
                'maintenance_fee': pricing_entry.maintenance_fee,
                'platform_fee': pricing_entry.platform_fee,
                'monthly_subscription_fee': pricing_entry.monthly_subscription_fee
            }
            return context
        else:
            dailyexchangerateobj = DailyExchangeRate.objects.get(base_currency=base_currency.country_id.currency)
            conversion_rates = dailyexchangerateobj.conversion_rates
            eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
            context = {
                'currency': target_currency_country.currency,
                'per_share_amount': float(base_currency.per_share_amount) * eur_conversion_rate,
                'maintenance_fee': float(base_currency.maintenance_fee) * eur_conversion_rate,
                'platform_fee': float(base_currency.platform_fee) * eur_conversion_rate,
                'monthly_subscription_fee': float(base_currency.monthly_subscription_fee) * eur_conversion_rate
            }

            return context

    DisplayList = ['id', 'property_type_id', 'country_id', 'state_id', 'city_id', 'title', 'is_nearby_airport',
                   'is_nearby_port', 'is_show_share_price', 'is_property_archive', 'is_property_status']
    searchable_fields = ['id', 'title', 'property_type_id__name']

    class Meta:
        db_table = 'propertyapp_property'

    def save(self, *args, **kwargs):
        # Update the property status
        self.add_property_status = True

        def process_image(image_field):
            if image_field:
                content_type, _ = mimetypes.guess_type(image_field.name)
                if content_type and content_type.startswith('image'):
                    # Compress the image
                    compressed_image, content_type = compress_image(image_field)
                    if compressed_image:
                        return InMemoryUploadedFile(
                            io.BytesIO(compressed_image),
                            'FileField',
                            image_field.name,
                            content_type,
                            len(compressed_image),
                            None
                        )
            return image_field

        self.main_image = process_image(self.main_image)
        self.main_floor_image = process_image(self.main_floor_image)

        super(Property, self).save(*args, **kwargs)

    def __str__(self):
        return self.title


class PropertyAmenity(BaseContent):
    property = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    amenities = models.ForeignKey(to=Amenities, on_delete=models.CASCADE)
    is_checked = models.BooleanField(default=False)
    quantity = models.CharField(max_length=100)
    is_visible_slider = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        super(PropertyAmenity, self).save(*args, **kwargs)
        self.property.add_amenity_status = True
        self.property.save()

    DisplayList = ['id', 'property', 'amenities', 'is_checked', 'quantity', 'is_visible_slider']
    searchable_fields = ['id', 'property__title', 'amenities__name']

    class Meta:
        db_table = 'propertyapp_propertyamenity'


class PropertySpecification(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    specification_id = models.ForeignKey(to=Specification, on_delete=models.CASCADE)
    is_checked = models.BooleanField(default=False)
    quantity = models.CharField(max_length=100)
    is_visible_slider = models.BooleanField(default=False)

    DisplayList = ['id', 'property_id', 'specification_id', 'is_checked', 'quantity', 'is_visible_slider']
    searchable_fields = ['id', 'is_checked']

    class Meta:
        db_table = 'propertyapp_propertyspecification'

    def save(self, *args, **kwargs):
        super(PropertySpecification, self).save(*args, **kwargs)
        self.property_id.add_specification_status = True
        self.property_id.save()


class PropertyOtherImage(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    image = models.FileField(upload_to='Property_Images', null=True, blank=True)
    is_visible_slider = models.BooleanField(default=False)

    DisplayList = ['id', 'property_id', 'is_visible_slider']

    class Meta:
        db_table = 'propertyapp_propertyotherimage'

    def save(self, *args, **kwargs):
        if self.image:

            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.image)

                if compressed_image:
                    self.image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super(PropertyOtherImage, self).save(*args, **kwargs)
        if not self.property_id.add_image_and_amenities_status:
            self.property_id.add_image_and_amenities_status = True
            self.property_id.save()


class PropertyFloorImage(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    floor_image = models.FileField(upload_to='Property_Floor_Images', null=True, blank=True)

    DisplayList = ['id', 'property_id', 'floor_image']
    searchable_fields = ['id', 'property_id']

    class Meta:
        db_table = 'propertyapp_propertyfloorimage'

    def save(self, *args, **kwargs):
        if self.floor_image:

            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.floor_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.floor_image)

                if compressed_image:
                    self.floor_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.floor_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super().save(*args, **kwargs)


class PropertyRealImage(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    image = models.FileField(upload_to='Property_Real_Images', null=True, blank=True)

    DisplayList = ['id', 'property_id', 'image']

    class Meta:
        db_table = 'propertyapp_propertyrealimage'

    def save(self, *args, **kwargs):
        if self.image:

            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.image)

                if compressed_image:
                    self.image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super().save(*args, **kwargs)


class PropertyPricing(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    amount = models.FloatField()
    per_share_amount = models.FloatField()
    maintenance_fee = models.FloatField()
    platform_fee = models.FloatField()
    monthly_subscription_fee = models.FloatField()
    base_currency = models.BooleanField(default=False)

    DisplayList = ['id', 'property_id', 'country_id', 'amount', 'per_share_amount', 'maintenance_fee', 'platform_fee',
                   'monthly_subscription_fee']
    searchable_fields = ['id', 'property_id__title', 'country_id__name', 'country_id__code']

    class Meta:
        db_table = 'propertyapp_propertypricing'

    def calculate_price_in_currency(self, target_currency_country_id):
        base_currency = PropertyPricing.objects.filter(property_id=self.id).last()
        target_currency_country = Country.objects.get(id=target_currency_country_id)
        pricing_entry = PropertyPricing.objects.filter(property_id=self.id,
                                                       country_id=target_currency_country_id).last()
        if pricing_entry:
            context = {
                'currency': base_currency.country_id.currency,
                'per_share_amount': pricing_entry.per_share_amount,
                'maintenance_fee': pricing_entry.maintenance_fee,
                'platform_fee': pricing_entry.platform_fee,
                'monthly_subscription_fee': pricing_entry.monthly_subscription_fee
            }
            return context
        else:
            dailyexchangerateobj = DailyExchangeRate.objects.get(base_currency=base_currency.country_id.currency)
            conversion_rates = dailyexchangerateobj.conversion_rates
            eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
            context = {
                'currency': base_currency.country_id.currency,
                'per_share_amount': float(base_currency.per_share_amount) * eur_conversion_rate,
                'maintenance_fee': float(base_currency.maintenance_fee) * eur_conversion_rate,
                'platform_fee': float(base_currency.platform_fee) * eur_conversion_rate,
                'monthly_subscription_fee': float(base_currency.monthly_subscription_fee) * eur_conversion_rate
            }

            return context

    def save(self, *args, **kwargs):
        super(PropertyPricing, self).save(*args, **kwargs)
        self.property_id.add_currency_status = True
        self.property_id.save()


class PropertyQuoterlySharePricing(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    currency_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    year = models.IntegerField()
    quarter1_per_share_amount = models.FloatField(null=True, blank=True)
    quarter2_per_share_amount = models.FloatField(null=True, blank=True)
    quarter3_per_share_amount = models.FloatField(null=True, blank=True)
    quarter4_per_share_amount = models.FloatField(null=True, blank=True)
    # rental_quarter1_per_share_amount = models.FloatField(null=True , blank=True)
    # rental_quarter2_per_share_amount = models.FloatField(null=True , blank=True)
    # rental_quarter3_per_share_amount = models.FloatField(null=True , blank=True)
    # rental_quarter4_per_share_amount = models.FloatField(null=True , blank=True)

    DisplayList = ['id', 'property_id', 'currency_id', 'year', 'quarter1_per_share_amount', 'quarter2_per_share_amount',
                   'quarter3_per_share_amount', 'quarter4_per_share_amount']
    # DisplayList = ['id','property_id','currency_id','year','quarter1_per_share_amount','quarter2_per_share_amount','quarter3_per_share_amount','quarter4_per_share_amount','rental_quarter1_per_share_amount','rental_quarter2_per_share_amount','rental_quarter3_per_share_amount','rental_quarter4_per_share_amount']
    searchable_fields = ['id']

    class Meta:
        db_table = 'propertyapp_propertyquoterlysharepricing'


class PropertyShare(BaseContent):
    property_id = models.OneToOneField(to=Property, on_delete=models.CASCADE)
    total_share = models.IntegerField()
    sold_share = models.IntegerField(default=0)
    available_share = models.IntegerField(default=0)
    original_sold_share = models.IntegerField(default=0)
    original_available_share = models.IntegerField(default=0)

    DisplayList = ['id', 'property_id', 'total_share', 'sold_share', 'available_share', 'original_sold_share',
                   'original_available_share']
    searchable_fields = ['id']

    class Meta:
        db_table = 'propertyapp_propertyshare'


class PropertyRibbon(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    status_name = models.CharField(max_length=100, null=True)
    status_colourcode = models.CharField(max_length=20, null=True)
    discount_and_offers1 = models.CharField(max_length=100, null=True)
    discount_and_offers1_colourcode = models.CharField(max_length=20, null=True)
    discount_and_offers2 = models.CharField(max_length=100, null=True)
    discount_and_offers2_colourcode = models.CharField(max_length=20, null=True)
    everything_else1 = models.CharField(max_length=100, null=True)
    everything_else2 = models.CharField(max_length=100, null=True)
    everything_else3 = models.CharField(max_length=100, null=True)
    everything_else4 = models.CharField(max_length=100, null=True)

    DisplayList = ['id', 'property_id', 'status_name']
    searchable_fields = ['id', 'property_id', 'status_name']

    class Meta:
        db_table = 'propertyapp_propertyribbon'

    def __str__(self):
        return self.status_name


class PropertyHolidayRule(BaseContent):
    property_id = models.OneToOneField(to=Property, on_delete=models.CASCADE)
    city_id = models.ForeignKey(to=City, on_delete=models.CASCADE)

    DisplayList = ['id', 'property_id', 'city_id']
    searchable_fields = ['id', 'property_id', 'city_id']

    class Meta:
        db_table = 'propertyapp_propertyHolidayrule'

    def save(self, *args, **kwargs):
        super(PropertyHolidayRule, self).save(*args, **kwargs)
        self.property_id.add_holiday_status = True
        self.property_id.save()


class PropertyPurchaseLead(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    number_of_shares = models.IntegerField()
    is_fully_interested = models.BooleanField(default=False)
    requested_date = models.DateTimeField(default=timezone.now)
    schedule_call = models.DateTimeField()
    purchase_status_CHOICES = (
        (0, 'Rejected'),
        (1, 'Pending'),
        (2, 'Approved')
    )
    purchase_status = models.IntegerField(choices=purchase_status_CHOICES, default=1)
    number_of_shares_approved = models.IntegerField(null=True, blank=True)
    allocated_star_nights_ids = models.ManyToManyField(to=HolidayPlan, blank=True)
    booking_rules = models.ForeignKey(to=BookingRule, on_delete=models.SET_NULL, null=True)
    closing_date = models.DateField(null=True)
    closing_price = models.FloatField(null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    is_active_co_owner = models.BooleanField(default=False)
    is_booking_allow = models.BooleanField(default=False)

    DisplayList = ['id', 'property_id', 'user', 'number_of_shares_approved', 'closing_price', 'purchase_status',
                   'is_active_co_owner', 'is_booking_allow']
    searchable_fields = ['id', 'property_id', 'user', 'number_of_shares']

    class Meta:
        db_table = 'propertyapp_propertypurchaselead'

    def __str__(self):
        return self.user.primary_email


class UserAppreciationPrice(BaseContent):
    property_purchase_lead = models.OneToOneField(to=PropertyPurchaseLead, on_delete=models.CASCADE)
    quarter1_per_share_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    quarter2_per_share_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    quarter3_per_share_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    quarter4_per_share_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True)

    DisplayList = ['id', 'property_purchase_lead', 'quarter1_per_share_amount', 'quarter2_per_share_amount',
                   'quarter3_per_share_amount', 'quarter4_per_share_amount']

    class Meta:
        db_table = 'propertyapp_UserAppreciationPrice'


class UserQuota(BaseContent):
    property_id = models.ForeignKey(Property, on_delete=models.CASCADE)
    propertypurchaselead_id = models.ForeignKey(to=PropertyPurchaseLead, on_delete=models.SET_NULL, null=True)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    season_id = models.ForeignKey(to=Season, on_delete=models.SET_NULL, null=True)
    year = models.IntegerField()
    total_allocated_nights = models.IntegerField()
    total_allocated_stays = models.IntegerField()
    available_nights = models.IntegerField()
    available_stays = models.IntegerField()

    class Meta:
        db_table = 'propertyapp_UserQuota'


class UserPropertyAgreement(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    agreement_file = models.FileField(upload_to='user_aggrements/', null=True)

    DisplayList = ['id', 'property_id', 'user', 'agreement_file']

    class Meta:
        db_table = 'propertyapp_UserPropertyAgreement'


class MaintenanceDays(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    description = models.TextField(null=True, blank=True)

    DisplayList = ['id', 'property_id', 'start_date', 'end_date', 'description']

    class Meta:
        db_table = 'propertyapp_MaintenanceDays'


class PropertyManager(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=500)
    phone_number = models.CharField(max_length=15, null=True)
    profile_image = models.FileField(upload_to='maneger_images', blank=True, null=True)
    country_code = models.CharField(max_length=10, null=True)

    DisplayList = ['id', 'property_id', 'full_name', 'phone_number', 'profile_image', 'country_code']

    class Meta:
        db_table = 'propertyapp_PropertyManager'

    def save(self, *args, **kwargs):
        if self.profile_image:

            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.profile_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.profile_image)

                if compressed_image:
                    self.profile_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'FileField',
                        self.profile_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
            elif content_type and content_type.startswith('video'):
                pass
        super().save(*args, **kwargs)


class WishList(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)

    DisplayList = ['id', 'property_id', 'user']
    searchable_fields = ['id', 'property_id', 'user']

    class Meta:
        db_table = 'propertyapp_wishlist'


class BidNow(BaseContent):
    property_id = models.ForeignKey(to=Property, on_delete=models.CASCADE)
    # TODO: Remove nullable after data migration from UserAuth to User
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True)
    bedding_amount = models.FloatField(null=True, blank=True, default=0)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)

    DisplayList = ['id', 'property_id', 'user', 'country_id']
    searchable_fields = ['id', 'property_id', 'user', 'country_id']

    class Meta:
        db_table = 'propertyapp_bidnow'
