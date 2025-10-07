import io
import mimetypes
import uuid

from ckeditor.fields import RichTextField
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.master.basecontent import BaseContent
from apps.master.image_compress import compress_image


class Country(BaseContent):
    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=10)
    currency = models.CharField(max_length=50)
    currency_symbol = models.CharField(max_length=10)
    is_state_available = models.BooleanField(default=False)
    slug = models.SlugField(unique=True, null=True)
    is_visible = models.BooleanField(default=True)

    DisplayList = ['id', 'name', 'code', 'currency', 'currency_symbol', 'is_state_available', 'slug']
    searchable_fields = ['id', 'name', 'code', 'currency']

    class Meta:
        db_table = 'masterapp_country'

    def __str__(self):
        return self.name


class State(BaseContent):
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE)
    state_name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(unique=True, null=True)

    DisplayList = ['id', 'country_id', 'state_name', 'slug']
    searchable_fields = ['id', 'state_name', 'slug']
    filter_fields = ['id', 'state_name', 'slug']

    class Meta:
        db_table = 'masterapp_state'

    def __str__(self):
        return self.state_name


class City(BaseContent):
    state_id = models.ForeignKey(to=State, on_delete=models.CASCADE, null=True, blank=True)
    country_id = models.ForeignKey(Country, on_delete=models.CASCADE)
    city_name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(unique=True, null=True)

    DisplayList = ['id', 'country_id', 'state_id', 'city_name', 'slug']
    searchable_fields = ['id', 'city_name', 'slug']

    class Meta:
        db_table = 'masterapp_city'

    def __str__(self):
        return self.city_name


class Amenities(BaseContent):
    name = models.CharField(max_length=255, unique=True)
    amenities_input_type = models.CharField(max_length=255)
    icon = models.FileField(upload_to='amenities', null=True)
    is_filter_active = models.BooleanField(default=True)
    is_features = models.TextField(null=True)
    is_luxury = models.BooleanField(default=False, null=True)
    is_plural = models.BooleanField(default=False)
    DisplayList = ['id', 'name', 'amenities_input_type', 'icon', 'is_filter_active', 'is_features', 'is_plural']
    searchable_fields = ['id', 'name']

    class Meta:
        db_table = 'masterapp_amenities'

    def __str__(self):
        return self.name


class Specification(BaseContent):
    specification_name = models.CharField(max_length=255, unique=True)
    specification_input_type = models.CharField(max_length=255)
    icon = models.FileField(upload_to="specification_icon", null=True)
    is_filter_active = models.BooleanField(default=True)
    is_features = models.TextField(null=True)
    is_plural = models.BooleanField(default=False)

    DisplayList = ['id', 'specification_name', 'specification_input_type', 'is_filter_active', 'is_features',
                   'is_plural']
    searchable_fields = ['id', 'specification_name']

    class Meta:
        db_table = 'masterapp_specification'

    def __str__(self):
        return self.specification_name


class FAQCategory(BaseContent):
    name = models.CharField(max_length=500, unique=True)
    is_show_on_top = models.BooleanField(default=False)

    DisplayList = ['id', 'name']
    searchable_fields = ['id', 'name']

    class Meta:
        db_table = 'masterapp_faqcategory'

    def __str__(self):
        return self.name


class FAQAnswer(BaseContent):
    category_id = models.ForeignKey(to=FAQCategory, on_delete=models.CASCADE)
    question = models.TextField()
    answer = RichTextField()
    is_display = models.BooleanField(default=False)
    position = models.PositiveBigIntegerField()

    DisplayList = ['id', 'category_id', 'question', 'answer', 'is_display', 'position']
    searchable_fields = ['id', 'category_id', 'question']

    class Meta:
        db_table = 'masterapp_faqanswer'

    def __str__(self):
        return self.question


class Banner(BaseContent):
    banner_box = RichTextField(null=True, blank=True, max_length=2000)
    DisplayList = ['id', 'banner_box']
    searchable_fields = ['id', 'banner_box']

    class Meta:
        db_table = 'masterapp_banner'


class UtilityCategory(BaseContent):
    category_name = models.CharField(max_length=255)
    icon = models.FileField(upload_to="utility_cayegory_icon")
    DisplayList = ['id', 'category_name']
    searchable_fields = ['id', 'category_name']

    class Meta:
        db_table = 'masterapp_utilitycategory'

    def __str__(self):
        return self.category_name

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


class RoleMasterCategory(BaseContent):
    role_master_category_name = models.CharField(max_length=255)
    role_master_category_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    description = models.TextField()
    DisplayList = ['id', 'role_master_category_name', 'role_master_category_id', 'description']
    searchable_fields = ['id', 'role_master_category_name']

    class Meta:
        db_table = 'masterapp_rolemastercategory'


class RoleMaster(BaseContent):
    role_master_category_id = models.ForeignKey(to=RoleMasterCategory, on_delete=models.CASCADE)
    role_master_name = models.CharField(max_length=255)
    role_master_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    description = models.TextField()

    DisplayList = ['id', 'role_master_category_id', 'role_master_name', 'role_master_id', 'description']
    searchable_fields = ['id', 'role_master_category_id', 'role_master_name']

    class Meta:
        db_table = 'masterapp_rolemaster'


class SharePattern(BaseContent):
    sharepattern = models.IntegerField()

    DisplayList = ['id', 'sharepattern']

    class Meta:
        db_table = 'masterapp_sharepattern'


class PropertySharePattern(BaseContent):
    total_share = models.IntegerField()
    sold_share = models.IntegerField(default=0)
    available_share = models.IntegerField(default=0)

    DisplayList = ['id', 'total_share', 'sold_share', 'available_share']
    searchable_fields = ['id', 'sold_share']

    class Meta:
        db_table = 'masterapp_propertysharepattern'


class Occasion(BaseContent):
    occasion_name = models.CharField(max_length=255)

    DisplayList = ['id', 'occasion_name']
    searchable_fields = ['id']

    class Meta:
        db_table = 'masterapp_occasion'


class RelationShip(BaseContent):
    relationship_name = models.CharField(max_length=255)

    DisplayList = ['id', 'relationship_name']
    searchable_fields = ['id']

    class Meta:
        db_table = 'masterapp_relationship'


class HomeBanner(BaseContent):
    file = models.FileField(upload_to="Home_Banner")
    is_video = models.BooleanField(null=True)

    DisplayList = ['id']
    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_homebanner'

    # def save(self, *args, **kwargs):
    #     if self.file:
    #         # Determine file type using mimetypes
    #         content_type, _ = mimetypes.guess_type(self.file.name)
    #
    #         if content_type and content_type.startswith('image'):
    #             # Compress image before saving
    #             compressed_image, content_type = compress_image(self.file)
    #
    #             if compressed_image:
    #                 self.file = InMemoryUploadedFile(
    #                     io.BytesIO(compressed_image),
    #                     'FileField',
    #                     self.file.name,
    #                     content_type,
    #                     len(compressed_image),
    #                     None
    #                 )
    #         elif content_type and content_type.startswith('video'):
    #             pass
    #     super().save(*args, **kwargs)


class InvestorsLogo(BaseContent):
    icon = models.ImageField(upload_to="Investors_Logo")
    url = models.URLField()

    DisplayList = ['id']
    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_investorslogo'

    def save(self, *args, **kwargs):
        # Determine file type using mimetypes
        content_type, _ = mimetypes.guess_type(self.icon.name)

        if content_type and content_type.startswith('image'):
            if self.icon:
                # Compress image before saving
                compressed_image, content_type = compress_image(self.icon)

                if compressed_image:
                    self.icon = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.icon.name,
                        content_type,
                        len(compressed_image),
                        None
                    )
        super().save(*args, **kwargs)


class LeadType(BaseContent):
    title = models.CharField(_('title'), max_length=60, unique=True, null=False, blank=False)

    DisplayList = ['id', 'title']

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_leadtype'


class WebsiteLead(BaseContent):
    lead_type = models.ForeignKey(LeadType, on_delete=models.RESTRICT)
    full_name = models.CharField(_('full name'), max_length=80)
    email = models.EmailField(_('email'), unique=True)
    hubspot_vid = models.CharField(_('hubspot vid'), max_length=100, null=True, blank=True)
    is_subscribed = models.BooleanField(_('is subscribed'), default=False)
    is_synced_with_hubspot = models.BooleanField(_('is synced with hubspot'), default=False)
    source_url = models.URLField(_('source_url'),blank=True, null=True)
    phone_number_country_code = models.CharField(max_length=5, null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)
    # interested_in_property = models.ForeignKey(to=Property, on_delete=models.SET_NULL, null=True)
    # interested_in_destination = models.ForeignKey(to=LuxuryDestination, on_delete=models.SET_NULL, null=True)

    DisplayList = ['id', 'lead_type', 'full_name', 'email', 'hubspot_vid', 'is_subscribed', 'is_synced_with_hubspot', 'source_url', 'phone_number']

    def __str__(self):
        return f'{self.email}'

    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_websitelead'


class ContUsQueType(BaseContent):
    title = models.CharField(_('title'), max_length=500, unique=True, null=False, blank=False)

    DisplayList = ['id', 'title']

    def __str__(self):
        return f'{self.title}'

    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_contusquetype'


class ContactUs(BaseContent):
    cont_us_que_type = models.ForeignKey(ContUsQueType, on_delete=models.RESTRICT)
    full_name = models.CharField(_('full name'),max_length=80)
    email = models.EmailField(_('email'))
    description = models.TextField(_('description'),null=False, blank=False)
    source_type = models.CharField(_('source type'), max_length=80, blank=True, null=True) # Request demo | Schedule call | Contact us
    source_url = models.URLField(_('source url'), blank=True, null=True)
    customer_type = models.CharField(_('customer_type'), max_length=80, blank=True, null=True)
    ip_address = models.GenericIPAddressField(_('ip address'), blank=True, null=True)  # For storing both IPv4 and IPv6
    timestamp = models.DateTimeField(_('timestamp'),auto_now_add=True, blank=True, null=True) #
    country = models.CharField(_('country'),max_length=100, blank=True, null=True) #
    hubspot_vid = models.CharField(_('hubspot vid'), max_length=100, null=True, blank=True)
    is_synced_with_hubspot = models.BooleanField(_('is synced with hubspot'), default=False)

    DisplayList = ['id', 'cont_us_que_type', 'full_name', 'email']

    def __str__(self):
        return f'{self.email}'

    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_contactus'


class OfficeAddressMaster(BaseContent):
    address = models.CharField(_('address'), max_length=500, null=False, blank=False)
    country_code = models.CharField(_('country code'), max_length=5, null=True, blank=True)
    contact_no = models.CharField(_('contact_no'), max_length=15, null=True, blank=True)
    email = models.EmailField(_('email'), max_length=255)
    is_headquarter = models.BooleanField(_('is headquarter'), default=False)
    latitude = models.FloatField(_('latitude'), default=0.0, null=True, blank=True)
    longitude = models.FloatField(_('longitude'), default=0.0, null=True, blank=True)

    DisplayList = ['id', 'address', 'country_code', 'contact_no', 'email', 'is_headquarter', 'latitude', 'longitude']

    def __str__(self):
        return f'{self.email}'

    class Meta:
        ordering = ["id"]
        db_table = 'masterapp_officeaddressmaster'
