from django.db import models

from apps.properties.models import Property
from apps.accounts.models import User


class BaseContent(models.Model):
    created_date = models.DateTimeField(auto_now=True)
    last_updated_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class SharePriceMaster(BaseContent):
    property = models.ForeignKey(Property, on_delete=models.RESTRICT)
    from_date = models.DateTimeField()
    to_date = models.DateTimeField()
    currency = models.CharField(max_length=50)
    per_share_price = models.FloatField()

    display_list = ('id', 'property', 'from_date', 'to_date', 'currency', 'per_share_price')
    searchable_fields = ('id', 'property', 'from_date', 'to_date', 'currency', 'per_share_price')

    class Meta:
        ordering = ["-id"]
        unique_together = ('property', 'from_date', 'to_date', 'currency')

    @classmethod
    def get_current_price(cls, curr_date, property_id, currency=None):
        queryset = cls.objects.filter(property_id=property_id, from_date__date__lte=curr_date, to_date__date__gte=curr_date)
        if currency:
            queryset.filter(currency=currency)
        return queryset.first()


class OfferPriceMaster(BaseContent):
    property = models.ForeignKey(Property, on_delete=models.RESTRICT)
    title = models.CharField(max_length=500)
    from_date = models.DateTimeField()
    to_date = models.DateTimeField()
    offer_price = models.FloatField()
    currency = models.CharField(max_length=50)

    display_list = ('id', 'title', 'property', 'from_date', 'to_date', 'offer_price', 'currency')
    searchable_fields = ('id', 'title', 'from_date', 'to_date')

    class Meta:
        ordering = ['-id']
        unique_together = ('property', 'title', 'from_date', 'to_date', )


class SharePurchaseLimitMaster(BaseContent):
    property = models.OneToOneField(Property, on_delete=models.RESTRICT)
    min_share_qty = models.IntegerField(default=1)
    max_share_qty = models.IntegerField()

    display_list = ('id', 'property', 'min_share_qty', 'max_share_qty')
    searchable_fields = ('id', 'property', 'min_share_qty', 'max_share_qty')

    class Meta:
        ordering = ['-id']


class KnowledgeMaster(BaseContent):
    title = models.CharField(max_length=55, unique=True, null=False, blank=False)
    image = models.ImageField(upload_to='knowledge_master', null=True, blank=True)
    cta = models.URLField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    display_list = ('id', 'title', 'image', 'cta', 'is_active')
    searchable_fields = ('id', 'title', 'is_active')

    class Meta:
        ordering = ['-id']


class OnboardingStepMaster(BaseContent):
    step_name = models.CharField(max_length=100, unique=True, blank=False, null=False)
    description = models.CharField(max_length=500, blank=True, null=True)
    is_mandatory = models.BooleanField()
    order_number = models.IntegerField(unique=True, null=False, blank=False)

    display_list = ('id', 'step_name', 'description', 'is_mandatory', 'order_number')
    searchable_fields = ('id', 'step_name', 'is_mandatory', 'order_number')

    class Meta:
        ordering = ['-id']


class ProfileStatus(BaseContent):
    CH_STATUS = (('completed', 'completed'), ('pending', 'pending'), ('skipped', 'skipped'))

    user = models.ForeignKey(User, on_delete=models.RESTRICT, to_field='user_id')
    onboarding_step = models.ForeignKey(OnboardingStepMaster, on_delete=models.RESTRICT)
    status = models.CharField(max_length=30, choices=CH_STATUS)
    is_verified = models.BooleanField(default=False)

    display_list = ('id', 'user', 'onboarding_step', 'status', 'is_verified')
    searchable_fields = ('id', 'user', 'onboarding_step', 'status', 'is_verified')

    class Meta:
        ordering = ['-id']
        unique_together = ('user', 'onboarding_step')


class Wallet(BaseContent):
    CH_STATUS = (('active', 'active'), ('inactive', 'inactive'), ('suspended', 'suspended'))

    user = models.OneToOneField(User, on_delete=models.RESTRICT, related_name='investor_wallet', to_field='user_id')
    last_transaction = models.DateTimeField(null=True, blank=True)
    current_balance = models.FloatField(default=0)
    currency = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=CH_STATUS)

    display_list = ('id', 'user', 'last_transaction', 'current_balance', 'currency', 'status')
    searchable_fields = ('id', 'user', 'currency', 'status')

    class Meta:
        ordering = ('-id', )

    def __str__(self):
        return f"{self.user} Wallet"

    def __repr__(self):
        return f"<Wallet: {self.user} - {self.current_balance} {self.currency}>"


class WalletTransaction(BaseContent):
    CH_TR_TYPE = (('credit', 'credit'), ('investment', 'investment'), ('refund', 'refund'), ('withdrawal', 'withdrawal'))
    CH_STATUS = (('pending', 'pending'), ('completed', 'completed'), ('failed', 'failed'), ('reversed', 'reserved'))

    wallet = models.ForeignKey(Wallet, on_delete=models.RESTRICT, related_name='transactions')
    amount = models.FloatField()
    # transaction_number = "T" + yyyymm - 00000pk-(incr by 1)
    transaction_number = models.CharField(max_length=40, null=True, blank=True, unique=True)
    transaction_time = models.DateTimeField(blank=True, null=True)
    transaction_type = models.CharField(max_length=20, choices=CH_TR_TYPE)
    status = models.CharField(max_length=20, choices=CH_STATUS)
    reference_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    transaction_note = models.TextField(null=True, blank=True)
    payment_instrument = models.CharField(max_length=65, blank=True, null=True)
    payment_mode = models.CharField(max_length=65, blank=True, null=True)

    display_list = ('id', 'wallet', 'amount', 'transaction_number', 'transaction_time', 'transaction_type', 'status')
    searchable_fields = ('id', 'wallet', 'transaction_number', 'transaction_time', 'transaction_type', 'status')

    class Meta:
        ordering = ('-id', )

    def __str__(self):
        return f"{self.transaction_number} - {self.amount}"


class WalletLog(BaseContent):
    CH_CHANGE_TYPE = (('credit', 'credit'), ('investment', 'investment'), ('refund', 'refund'), ('withdrawal', 'withdrawal'))

    wallet = models.ForeignKey(Wallet, on_delete=models.RESTRICT, related_name='logs')
    transaction = models.ForeignKey(WalletTransaction, on_delete=models.RESTRICT, related_name='logs')
    change_type = models.CharField(max_length=20, choices=CH_CHANGE_TYPE)
    previous_balance = models.FloatField(blank=True, null=True)
    new_balance = models.FloatField(blank=True, null=True)
    log_message = models.TextField(blank=True, null=True)
    log_time = models.DateTimeField(blank=True, null=True)

    display_list = ('id', 'wallet', 'transaction', 'change_type', 'previous_balance', 'new_balance', 'log_message', 'log_time')
    searchable_fields = ('id', 'wallet', 'transaction')

    class Meta:
        ordering = ('-id', )

    def __str__(self):
        return f"{self.wallet} - {self.change_type}"


class UserOrder(BaseContent):
    CH_STATUS = (('pending', 'pending'), ('completed', 'completed'), ('failed', 'failed'))

    user = models.ForeignKey(User, on_delete=models.RESTRICT, related_name='orders', to_field='user_id')
    property = models.ForeignKey(Property, on_delete=models.RESTRICT, related_name='orders')
    transaction = models.OneToOneField(WalletTransaction, on_delete=models.RESTRICT, related_name='order', null=True)
    order_number = models.CharField(max_length=40, null=True, blank=True, unique=True)
    transaction_time = models.DateTimeField(blank=True, null=True)
    number_of_shares_purchased = models.IntegerField(blank=True, null=True)
    per_share_price = models.FloatField(blank=True, null=True)
    currency = models.CharField(max_length=50,blank=True, null=True)
    discount_amount = models.FloatField(default=0.0)
    total_amount = models.FloatField(default=0.0)
    status = models.CharField(max_length=30, choices=CH_STATUS)
    payment_reference = models.CharField(max_length=50, null=True, blank=True)

    display_list = ('id', 'user', 'property', 'transaction', 'order_number', 'transaction_time', 'per_share_price',
                    'currency', 'discount_amount', 'total_amount', 'payment_reference', 'status')
    searchable_fields = ('id', 'user', 'property', 'status')

    class Meta:
        ordering = ('-id', )

    def __str__(self):
        return f"{self.order_number} - {self.user}"


class UserOrderLegalDocument(BaseContent):
    user_order = models.ForeignKey(UserOrder, on_delete=models.RESTRICT, related_name='legal_documents')
    document = models.FileField(upload_to='legal_docs')

    display_list = ('user_order', 'document')
    searchable_fields = ('id', 'user_order', 'document')

    class Meta:
        ordering = ('-id', )

    def __str__(self):
        return f"{self.user_order} - {self.document}"
