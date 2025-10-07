import io
import mimetypes

from ckeditor.fields import RichTextField
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models

from apps.master.basecontent import BaseContent
from apps.master.image_compress import compress_image


class Referral(BaseContent):
    # REFERRAL_STATUS_CHOICES = [
    #     ('pending', 'Pending'),
    #     ('completed', 'Completed'),
    # ]
    reffer_to = models.EmailField(max_length=254)
    curr_stage = models.CharField(max_length=50, default='Stage 1')  # 1st = referral super admin and 2nd = referral co-owner user
    referral_code = models.CharField(default="mz82c0", max_length=50)
    campaign_code = models.CharField(max_length=50, null=True, blank=True)
    referred_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE, blank=True, null=True)
    reffer_by_admin = models.BooleanField(default=False, null=True, blank=True)
    referral_apply_dt = models.DateField(null=True)
    # reffer_status =models.CharField(max_length=100,default='Pending', choice=REFERRAL_STATUS_CHOICES)
    reffer_status = models.CharField(max_length=100, default='Pending')
    is_coupon_allocated = models.BooleanField(default=False, null=True, blank=True)

    class Meta:
        db_table = 'referralapp_referral'
        constraints = [
            models.UniqueConstraint(fields=['reffer_to', 'referral_code', 'referred_by'], name='refferuser')
        ]

    DisplayList = ['id', 'reffer_to', 'curr_stage', 'referral_code', 'referred_by', 'referral_apply_dt', 'reffer_status']
    searchable_fields = ['id', 'reffer_to', 'curr_stage', 'referral_code', 'referred_by', 'referral_apply_dt',
                         'reffer_status']


class ReffralMaster(BaseContent):
    title = models.CharField(max_length=225)
    is_campaign = models.BooleanField(default=False)

    DisplayList = ['id', 'title', "is_active"]
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_reffralmaster'

    def __str__(self):
        return self.title


class ReffralUserType(BaseContent):
    title = models.CharField(max_length=225)

    DisplayList = ['id', 'title']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_reffralusertype'

    def __str__(self):
        return self.title


class ReffralCouponType(BaseContent):
    title = models.CharField(max_length=225)

    DisplayList = ['id', 'title']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_reffralcoupontype'

    def __str__(self):
        return self.title


class Campaign(BaseContent):
    reffralmaster_id = models.ForeignKey(to=ReffralMaster, on_delete=models.CASCADE)
    title = models.CharField(max_length=225)
    description = models.TextField(blank=True)
    code = models.CharField(max_length=10, blank=True, null=True)
    image = models.ImageField(upload_to='campaign/image', blank=True)
    icon = models.ImageField(upload_to='campaign/icon', blank=True)
    start_timestamp = models.DateTimeField()
    end_timestamp = models.DateTimeField()
    termsandcondition = RichTextField()
    value = models.FloatField()
    # coupon_total_usage = models.IntegerField(default=0,null=True, blank=True)

    DisplayList = ['id', 'title', 'reffralmaster_id', 'description', 'code', 'image', 'start_timestamp',
                   'end_timestamp', 'termsandcondition', 'value']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_campaign'

    def __str__(self):
        return self.title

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
                        'ImageField',
                        self.icon.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        if self.image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.image)

                if compressed_image:
                    self.image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        super().save(*args, **kwargs)

class Products(BaseContent):
    product_name = models.CharField(max_length=100)

    DisplayList = ['id', 'product_name']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_products'

class Coupon(BaseContent):
    campaign = models.ForeignKey(to=Campaign, on_delete=models.CASCADE, null=True, blank=True)
    is_standard_referral_flow_coupon = models.BooleanField(default=False, null=True, blank=True)
    reffral_Master = models.ForeignKey(to=ReffralMaster, on_delete=models.CASCADE, null=True, blank=True)
    reffral_user_type = models.ForeignKey(to=ReffralUserType, on_delete=models.CASCADE, null=True, blank=True)
    reffral_coupon_type = models.ForeignKey(to=ReffralCouponType, on_delete=models.CASCADE, null=True, blank=True)
    product = models.ForeignKey(to=Products, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=100, null=True, blank=True)
    code = models.CharField(unique=True, max_length=100, null=True, blank=True)
    ctype = models.CharField(max_length=100)  # Fixed, Percentage
    value = models.IntegerField(null=True, blank=True)
    usages_per_user = models.IntegerField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    invoice_choices = models.IntegerField(null=True, blank=True)  # 1= Subscription, 2= Add-hoc invoice
    total_usage = models.IntegerField(default=0, null=True, blank=True)

    DisplayList = ['id', 'campaign', 'reffral_user_type', 'reffral_coupon_type', 'name', 'ctype', 'code', 'start_date',
                   'end_date']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_coupon'

    def __str__(self):
        return self.name


class Wallet(BaseContent):  # sale and marketing and other
    name = models.CharField(max_length=50, unique=True)
    final_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    description = models.TextField()
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    DisplayList = ['id', 'name', 'final_amount', 'description', 'user']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_wallet'

    def __str__(self):
        return self.name


class CouponAssignment(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    coupon = models.ForeignKey(to=Coupon, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)
    from_wallet = models.ForeignKey(to=Wallet, on_delete=models.CASCADE)

    DisplayList = ['id', 'user', 'coupon', 'assigned_at', 'from_wallet']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_couponassignment'
    # def __str__(self):
    #     return f"{self.user.username} assigned {self.coupon.code}"


class WalletTransaction(BaseContent):
    TRANSACTION_TYPES = [
        (0, 'Debit'),
        (1, 'Credit'),
    ]

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    timestamp = models.DateTimeField(auto_now_add=True)
    coupon = models.ForeignKey(to=Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField()

    DisplayList = ['id', 'wallet', 'transaction_type', 'amount', 'timestamp', 'coupon', 'user']
    searchable_fields = ['id']

    class Meta:
        db_table = 'referralapp_wallettransaction'

    def __str__(self):
        return f"{self.get_transaction_type_display()} of {self.amount} for {self.wallet.name}"
