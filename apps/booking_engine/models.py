from django.db import models
import json


class CommonsModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True

class PropertyModel(CommonsModel):
    agency_uid = models.CharField(max_length=500,null=True,blank=True)
    property_uid = models.CharField(max_length=500,null=True,blank=True)
    property_name = models.CharField(max_length=500,null=True,blank=True)
    min_guests = models.IntegerField(null=True,blank=True)
    max_guests = models.IntegerField(null=True,blank=True)
    min_stay = models.IntegerField(null=True,blank=True)
    max_stay = models.IntegerField(null=True,blank=True)
    is_active = models.BooleanField(default=False,null=True,blank=True)
    main_photo = models.URLField(null=True,blank=True)
    # photo_gallery = models.ManyToManyField("PropertyPhotoGallery")
    reviews_count = models.IntegerField(null=True,blank=True)
    overall_reviews = models.FloatField(null=True,blank=True)
    grouped_reviews = models.JSONField(null=True,blank=True)
    cancellation_policy = models.TextField(null=True,blank=True,default="")
    check_in_time_start= models.CharField(max_length=50,null=True,blank=True)
    check_in_time_end= models.CharField(max_length=50,null=True,blank=True)
    check_in_time_flexible= models.BooleanField(default=False,null=True,blank=True)
    check_out_time= models.CharField(max_length=50,null=True,blank=True)
    DisplayList = ['id', 'agency_uid', 'property_uid', 'property_name', 'min_guests', 'max_guests','is_active']

    class Meta:
        app_label = 'booking_engine'  # the app name you want

    def __str__(self):
        return self.property_name


class PropertyPhotoGallery(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    photo_uid =  models.CharField(max_length=500,null=True,blank=True)
    display_order = models.IntegerField(null=True,blank=True)
    original_img_url = models.URLField(null=True,blank=True)
    small_img_url = models.URLField(null=True,blank=True)
    medium_img_url = models.URLField(null=True,blank=True)
    large_img_url = models.URLField(null=True,blank=True)
    class Meta:
        app_label = 'booking_engine'


class GuestInfo(CommonsModel):
    first_name = models.CharField(max_length=65, null=True, blank=True)
    last_name = models.CharField(max_length=65, null=True, blank=True)
    email = models.CharField(max_length=255,null=True, blank=True)
    phone_code = models.CharField(max_length=5, null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    country = models.CharField(max_length=55, null=True, blank=True)

    def __str__(self):
        return f'{self.email}: {self.first_name} {self.last_name}'

    def __repr__(self):
        return str(self)
    class Meta:
        app_label = 'booking_engine'


class BookingMaster(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    created_by = models.EmailField(max_length=255)  # logged in user-email
    booking_date = models.DateTimeField(auto_now_add=True)
    checkin_date = models.DateTimeField()
    checkout_date = models.DateTimeField()
    length_of_stay = models.IntegerField(default=0)
    number_of_guests = models.IntegerField()

    pms_source = models.CharField(max_length=60,)
    pms_lead_uid = models.CharField(max_length=50, null=True, blank=True)
    pms_property_uid = models.CharField(max_length=50)
    pms_booking_status = models.CharField(max_length=30, null=True, blank=True)
    pms_booking_type = models.CharField(max_length=30, null=True, blank=True)

    guest_info = models.ForeignKey(GuestInfo, on_delete=models.SET_NULL, null=True, blank=True)

    promo_code = models.CharField(max_length=35, null=True, blank=True, default=None)
    promo_code_type = models.CharField(max_length=35, null=True, blank=True, default=None)
    promo_code_value = models.FloatField(null=True, blank=True, default=0.0)

    discount_amount = models.FloatField(default=0.0, null=True, blank=True)
    tax_fee = models.FloatField(default=0.0, null=True, blank=True)
    cleaning_fee = models.FloatField(default=0.0, null=True, blank=True)
    sub_total = models.FloatField(default=0.0, null=True, blank=True)
    gross_total = models.FloatField(default=0.0, null=True, blank=True)
    currency = models.CharField(max_length=20, null=True, blank=True)
    gift_selection = models.BooleanField(default=False,null=True, blank=True)
    
    DisplayList = ['id', 'property_uid','pms_lead_uid' ,'checkin_date', 'checkout_date', 'length_of_stay', 'number_of_guests', 'pms_property_uid', 'pms_booking_status']

    class Meta:
        app_label = 'booking_engine'


class TransactionMaster(CommonsModel):
    booking = models.ForeignKey(BookingMaster, on_delete=models.RESTRICT, related_name='transactions')
    payment_gateway_order_id = models.CharField(max_length=100, unique=True, null=True, blank=True)

    transaction_time = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    amount = models.FloatField(default=0, blank=True, null=True)
    currency = models.CharField(max_length=20, blank=True, null=True)
    status = models.CharField(
        max_length=40, default='new',
        choices=(('new', 'new'), ('success', 'success'), ('pending', 'pending'), ('failed', 'failed'))
    )
    payment_method = models.CharField(max_length=65, blank=True, null=True)
    service_provider = models.CharField(max_length=100, blank=True, null=True)
    payment_gateway_transaction_id = models.CharField(max_length=100, null=True, blank=True)
    payment_gateway_resp = models.JSONField(null=True, blank=True)

    @classmethod
    def update_transaction(cls, source='paymob', **kwargs,):
        try:
            if source == 'paymob':
                transaction = TransactionMaster.objects.get(payment_gateway_order_id=kwargs['order'], status='new')
                transaction.amount = float(kwargs['amount_cents']) / 100
                transaction.currency = kwargs['currency']
                transaction.status = 'success' if kwargs['success'] == 'true' else 'failed'
                transaction.payment_method = f"type:{kwargs.get('source_data.type', '')}, subtype:{kwargs.get('source_data.sub_type', '')}"
                transaction.service_provider = 'paymob'
                transaction.payment_gateway_transaction_id = kwargs['id']
                transaction.payment_gateway_resp = kwargs
                transaction.save()
                return transaction, 'success'
            else:
                return None, 'Invalid source'

        except TransactionMaster.DoesNotExist as e:
            return None, f"Record not found for given payment_gateway_order_id: {kwargs['order']}"
        except Exception as e:
            return None, str(e)
    class Meta:
        app_label = 'booking_engine'


class PropertyAddress(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    address = models.TextField(null=True,blank=True)
    country = models.CharField(max_length=500,null=True,blank=True)
    country_code = models.CharField(max_length=500,null=True,blank=True)
    state = models.CharField(max_length=500,null=True,blank=True)
    state_code = models.CharField(max_length=500,null=True,blank=True)
    city = models.CharField(max_length=500,null=True,blank=True)
    city_code = models.CharField(max_length=500,null=True,blank=True)
    zipcode = models.CharField(max_length=500,null=True,blank=True)
    latitude = models.FloatField(null=True,blank=True)
    langitude = models.FloatField(null=True,blank=True)

    DisplayList = ['id', 'property_uid', 'address', 'country', 'state', 'city', 'zipcode', 'latitude', 'langitude']

    class Meta:
        app_label = 'booking_engine'

class PropertyAmenities(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    bedrooms = models.FloatField(null=True,blank=True)
    bathrooms = models.FloatField(null=True,blank=True)
    beds = models.FloatField(null=True,blank=True)
    bed_count = models.FloatField(null=True,blank=True)
    bed_type = models.ForeignKey('BedTypes',null=True,blank=True,on_delete=models.RESTRICT)
    indoor = models.JSONField(null=True, blank=True)
    outdoor = models.JSONField(null=True, blank=True)
    family = models.JSONField(null=True, blank=True)
    extra = models.JSONField(null=True, blank=True)
    rules = models.JSONField(null=True, blank=True)
    class Meta:
        app_label = 'booking_engine'
class BedTypes(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    king_bed = models.IntegerField(null=True,blank=True)
    queen_bed = models.IntegerField(null=True,blank=True)
    double_bed = models.IntegerField(null=True,blank=True)
    single_bed = models.IntegerField(null=True,blank=True)
    sofa_bed = models.IntegerField(null=True,blank=True)
    futon_bed = models.IntegerField(null=True,blank=True)
    floor_mattress = models.IntegerField(null=True,blank=True)
    bunk_bed = models.IntegerField(null=True,blank=True)
    toddler_bed = models.IntegerField(null=True,blank=True)
    crib = models.IntegerField(null=True,blank=True)
    hammock_bed = models.IntegerField(null=True, blank=True)  
    water_bed = models.IntegerField(null=True, blank=True)    
    couch = models.IntegerField(null=True,blank=True)
    air_mattress = models.IntegerField(null=True,blank=True)
    class Meta:
        app_label = 'booking_engine'

class PropertyPricing(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    currency = models.CharField(max_length=100,null=True,blank=True)
    daily_rate = models.FloatField(null=True,blank=True)
    daily_rate_date = models.FloatField(null=True,blank=True)
    tax_rate = models.FloatField(null=True,blank=True)
    service_fee = models.FloatField(null=True,blank=True)
    service_fee_type = models.CharField(max_length=100,null=True,blank=True)
    security_deposit = models.FloatField(null=True,blank=True)
    cleaning_fee = models.FloatField(null=True,blank=True)
    extra_guest_fee = models.FloatField(null=True,blank=True)
    base_price = models.FloatField(null=True,blank=True) #base price comming from main setting

    DisplayList = ['id', 'property_uid', 'currency', 'daily_rate', 'daily_rate_date', 'tax_rate', 'service_fee', 'service_fee_type']

    class Meta:
        app_label = 'booking_engine'

class PropertyDescription(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    short_summary = models.CharField(max_length=1000,null=True,blank=True)
    summary = models.TextField()
    notes = models.TextField()
    class Meta:
        app_label = 'booking_engine'

class PropertyReview(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    lead_uid = models.CharField(max_length=500,null=True,blank=True)
    uid = models.CharField(max_length=500,null=True,blank=True)
    author = models.CharField(max_length=500,null=True,blank=True)
    title = models.CharField(max_length=1000,null=True,blank=True)
    content = models.CharField(max_length=1000,null=True,blank=True)
    rating = models.FloatField(null=True,blank=True)
    date = models.DateField(null=True,blank=True)
    source = models.CharField(max_length=1000,null=True,blank=True)
    private_feedback = models.CharField(max_length=1000,null=True,blank=True)
    class Meta:
        app_label = 'booking_engine'

class PropertyRules(CommonsModel):
    property_uid = models.ForeignKey(PropertyModel,on_delete=models.RESTRICT,null=True,blank=True)
    rules = models.JSONField(null=True, blank=True)
    class Meta:
        app_label = 'booking_engine'

class Gift(models.Model):
    gift = models.BooleanField(default=False)
    city = models.CharField(max_length=50, null=True, blank=True)
    notify_to = models.TextField(default='[]', help_text="Store emails as JSON list")

    def set_notify_to(self, emails):
        self.notify_to = json.dumps(emails)

    def get_notify_to(self):
        return json.loads(self.notify_to or '[]')