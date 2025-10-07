import datetime
import io
import mimetypes

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.master.basecontent import BaseContent
from apps.master.image_compress import compress_image
from apps.master.models import Country, State, City, Occasion, RelationShip


class AccountType(BaseContent):
    Account_type_CHOICES = (
        (0, 'Super-admin'),
        (1, 'Admin'),
        (2, 'Guest'),
        (3, 'Family-member'),
        (4, 'Co-owner'),
        (5, 'Broker'),
        (6, 'Agent'),
        (7, 'Landlord'),
        (8, 'Property-developer'),
    )
    user_type = models.IntegerField(choices=Account_type_CHOICES, unique=True)

    DisplayList = ['id', 'user_type']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_accounttype'

    # def __str__(self):
    #     return self.user_type


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        return self.get(email=email)


class UserAuth(AbstractBaseUser, PermissionsMixin):
    # groups = models.ManyToManyField(
    #     "auth.Group",
    #     related_name="userauth_set",
    #     blank=True,
    #     help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.",
    #     related_query_name="userauth",
    # )
    # user_permissions = models.ManyToManyField(
    #     "auth.Permission",
    #     related_name="userauth_permissions",
    #     blank=True,
    #     help_text="Specific permissions for this user.",
    #     related_query_name="userauth_permission",
    # )
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    password_update_date = models.DateField(default=datetime.date.today, null=True, blank=True)
    user_account_type_id = models.ForeignKey(to=AccountType, on_delete=models.CASCADE, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_login_by_social_login = models.BooleanField(default=False)
    is_two_factor_auth_active = models.BooleanField(default=False)
    two_factor_auth_update_date = models.DateField(default=datetime.date.today, null=True, blank=True)
    invited_referral_code = models.CharField(max_length=20, null=True, blank=True)
    login_count = models.PositiveIntegerField(default=0)
    is_staff = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    otp = models.IntegerField(null=True, blank=True)
    otp_expire_at = models.DateTimeField(null=True, blank=True)
    is_otp_expired = models.BooleanField(default=False)
    subsbase_connected = models.BooleanField(null=True, blank=True, default=False)
    is_referred_user = models.BooleanField(default=False)
    referral_code = models.CharField(max_length=20, null=True, blank=True)
    is_referrer = models.BooleanField(default=False)
    hubspot_vid = models.CharField(max_length=100, null=True, blank=True)
    # Removed user field - we're using new accounts.User only

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # No additional required fields

    DisplayList = ['id', 'email', 'login_count', 'is_staff', 'is_admin', 'subsbase_connected']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_userauth'

    def __str__(self):
        return self.email


class ProfileTable(BaseContent):
    user_auth = models.OneToOneField('users.UserAuth', on_delete=models.CASCADE)
    country_id = models.ForeignKey(to=Country, on_delete=models.CASCADE, blank=True, null=True)
    state_id = models.ForeignKey(to=State, on_delete=models.CASCADE, blank=True, null=True)
    city_id = models.ForeignKey(to=City, on_delete=models.CASCADE, blank=True, null=True)
    profile_image = models.ImageField(upload_to='profile_images', blank=True, null=True)
    first_name = models.CharField(max_length=40, null=True, blank=True)
    middle_name = models.CharField(max_length=40, null=True, blank=True)
    last_name = models.CharField(max_length=40, null=True, blank=True)
    phone_number_country_code = models.CharField(max_length=5, null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)
    zip_code = models.CharField(max_length=10, null=True, blank=True)
    home_address = models.TextField(blank=True, null=True)
    home_address_2 = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    i_agree_on_terms_and_conditions = models.BooleanField(default=False)
    is_customer = models.BooleanField(default=False, null=True, blank=True)

    DisplayList = ['id', 'user_auth', 'country_id', 'city_id', 'first_name', 'last_name', 'phone_number']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_profiletable'

    def save(self, *args, **kwargs):

        if not self.profile_image:
            pass
        if self.profile_image:
            # Determine file type using mimetypes
            content_type, _ = mimetypes.guess_type(self.profile_image.name)

            if content_type and content_type.startswith('image'):
                # Compress image before saving
                compressed_image, content_type = compress_image(self.profile_image)

                if compressed_image:
                    self.profile_image = InMemoryUploadedFile(
                        io.BytesIO(compressed_image),
                        'ImageField',
                        self.profile_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        super().save(*args, **kwargs)


class UserAuthLog(BaseContent):
    user_auth = models.OneToOneField('accounts.User', on_delete=models.CASCADE)
    action_time = models.DateTimeField(blank=True, null=True)
    ip_address = models.CharField(max_length=50, blank=True, null=True)
    ip_location = models.CharField(max_length=100, blank=True, null=True)
    action_status = models.CharField(max_length=10, blank=True, null=True)
    action_remark = models.TextField(blank=True, null=True)
    action = models.CharField(max_length=10)
    is_device_unknown = models.BooleanField(blank=True, null=True)
    is_location_unknown = models.BooleanField(blank=True, null=True)

    DisplayList = ['id', 'user_auth', 'action_time', 'ip_address', 'ip_location', 'action_status']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_userauthlog'


class EmailLog(BaseContent):
    sent_to = models.EmailField()
    email_sent_status = models.BooleanField(default=False)
    unique_code = models.CharField(max_length=255)
    expires_at = models.DateTimeField()
    email_type = models.CharField(max_length=255)
    is_expired = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)

    DisplayList = ['id', 'sent_to', 'email_sent_status', 'unique_code', 'expires_at', 'email_type', 'is_expired',
                   'remarks']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_emaillog'


class UserEmailChangeLog(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    old_email = models.EmailField()
    new_email = models.EmailField()
    otp = models.IntegerField()
    otp_expire_at = models.DateTimeField()
    is_expired = models.BooleanField(null=True, blank=True, default=False)
    is_email_change_successful = models.BooleanField(null=True, blank=True, default=False)

    DisplayList = ['id', 'user', 'old_email', 'new_email', 'otp', 'otp_expire_at', 'is_expired',
                   'is_email_change_successful']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_useremailchangelog'


class LegacySocialAccount(BaseContent):
    user_id = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    social_account_type_CHOICES = (
        (1, 'Google'),
        (2, 'Facebook'),
        (3, 'Git'),
    )

    DisplayList = ['id', 'user_id']
    searchable_fields = ['id']

    class Meta:
        db_table ='userapp_socialaccount'


class UserDeleteAndReactiveRequest(models.Model):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='delete_requests')

    request_type = models.CharField(max_length=1, choices=(('0', 'Delete'), ('1', 'Reactive')))

    otp = models.CharField(max_length=20, blank=True, null=True)
    otp_expiry_date = models.DateTimeField(null=True, blank=True, default=None)
    requested_at = models.DateTimeField(null=True, blank=True, default=None)
    is_email_sent = models.BooleanField(default=False)
    otp_verified_at = models.DateTimeField(null=True, blank=True, default=None)

    remark = models.CharField(max_length=1, default='0', choices=(('0', 'New'), ('1', 'Used'), ('2', 'Regenerated'), ('3', 'Expired')))

    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, blank=True, null=True)

    class Meta:
        db_table = 'userapp_userdeleteandreactiverequest'

    def __str__(self):
        return f'[{self.remark}] [{self.request_type}] {self.user.email} | {self.otp} | {self.otp_expiry_date}'

    def __repr__(self):
        return str(self)

    @classmethod
    def create_delete_request(cls, user):
        prev_del_reqs = cls.objects.filter(user=user, request_type='0', remark='0')
        for prev_del_req in prev_del_reqs:
            if prev_del_req.otp_expiry_date:
                if prev_del_req.otp_expiry_date >= timezone.now():
                    prev_del_req.remark = '2'
                else:
                    prev_del_req.remark = '3'
                prev_del_req.save()

        new_del_req = cls.objects.create(user=user, request_type='0', remark='0')
        return new_del_req

    @classmethod
    def create_reactivate_request(cls, user):
        prev_new_reactivate_reqs = cls.objects.filter(user=user, request_type='1', remark='0')
        for prev_reactivate_req in prev_new_reactivate_reqs:
            if prev_reactivate_req.otp_expiry_date:
                if prev_reactivate_req.otp_expiry_date >= timezone.now():
                    prev_reactivate_req.remark = '2'
                else:
                    prev_reactivate_req.remark = '3'
                prev_reactivate_req.save()

        new_reactivate_req = cls.objects.create(user=user, request_type='1', remark='0')
        return new_reactivate_req

    @classmethod
    def get_latest_record(cls, user, request_type, otp):
        try:
            return cls.objects.filter(user=user, request_type=request_type, otp=otp, remark='0').latest('created_at')
        except Exception as e:
            return None

    @classmethod
    def deactivate_account(cls, user, req):
        try:
            user.is_active = False
            user.save()

            req.remark = '1'
            req.otp_verified_at = datetime.datetime.now()
            req.save()

            return True, user, req, 'success'
        except Exception as e:
            return False, user, req, str(e)

    @classmethod
    def reactivate_account(cls, user, req):
        try:
            user.is_active = True
            user.save()

            req.remark = '1'
            req.otp_verified_at = datetime.datetime.now()

            req.save()
            return True, user, req, 'success'
        except Exception as e:
            return False, user, req, str(e)

    @classmethod
    def delete_old_records(cls, user_ids_has_had_shares):
        total_records_deleted = 0
        date_before_14_days = timezone.now() - datetime.timedelta(days=14)

        user_ids = cls.objects.values_list('user_id', flat=True).filter(
            ~Q(user_id__in=user_ids_has_had_shares)  # user not having shares
            and Q(requested_at__lte=date_before_14_days)  # requested before 14 days
            and Q(remark='1')  # remark is used
            and Q(request_type='0')  # request-type is 0: Delete
        )
        user_ids = set(user_ids)
        for user_id in user_ids:
            try:
                # get latest request based on created-at
                request = cls.objects.filter(user_id=user_id).latest('created_at')

                # checking latest request have request-type Delete, remark Used, otp_verified_at is not None
                if request.request_type == '0' and request.remark == '1' and request.otp_verified_at:
                    user = request.user
                    PermanentUserDeletion.create_record(request=request)
                    user.delete()
                    total_records_deleted += 1
            except Exception as e:
                print('Exception at delete_old_records(): ', e)
        return total_records_deleted


class UserOccasion(BaseContent):
    user_auth = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    occasion = models.ForeignKey(to=Occasion, on_delete=models.CASCADE)
    relationship = models.ForeignKey(to=RelationShip, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    occasion_date = models.DateField()

    def __str__(self):
        return f"{self.occasion.occasion_name} for {self.name} on {self.occasion_date}"
    
    DisplayList = ['id', 'user_auth', 'occasion', 'relationship', 'name', 'occasion_date']
    searchable_fields = ['id']

    class Meta:
        db_table = 'userapp_useroccasion'


class PermanentUserDeletion(BaseContent):
    email = models.EmailField(unique=True)
    user_account_type_id = models.ForeignKey(to=AccountType, on_delete=models.CASCADE, null=True, blank=True)
    invited_referral_code = models.CharField(max_length=20, null=True, blank=True)
    is_referred_user = models.BooleanField(default=False)
    is_referrer = models.BooleanField(default=False)
    referral_code = models.CharField(max_length=20, null=True, blank=True)
    last_deleted_request = models.DateTimeField()
    permanent_deleted_on = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    country_id = models.ForeignKey(to=Country, on_delete=models.SET_NULL, blank=True, null=True)
    state_id = models.ForeignKey(to=State, on_delete=models.SET_NULL, blank=True, null=True)
    city_id = models.ForeignKey(to=City, on_delete=models.SET_NULL, blank=True, null=True)
    profile_image = models.ImageField(upload_to='profile_images', blank=True, null=True)
    first_name = models.CharField(max_length=40, null=True, blank=True)
    middle_name = models.CharField(max_length=40, null=True, blank=True)
    last_name = models.CharField(max_length=40, null=True, blank=True)
    phone_number_country_code = models.CharField(max_length=5, null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)
    zip_code = models.CharField(max_length=10, null=True, blank=True)
    home_address = models.TextField(blank=True, null=True)
    home_address_2 = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    is_customer = models.BooleanField(default=False, null=True, blank=True)

    class Meta:
        db_table = 'userapp_permanentuserdeletion'

    @staticmethod
    def create_record(request: UserDeleteAndReactiveRequest):
        try:
            curr_class_field_names = [i.name for i in PermanentUserDeletion._meta.fields]
            if 'id' in curr_class_field_names:
                curr_class_field_names.remove('id')

            data = {'last_deleted_request': request.requested_at}

            user = request.user
            # copying profile-table data, if associated profile-table record for given user found.
            if hasattr(user, 'profiletable'):
                for k, v in user.profiletable.__dict__.items():
                    if k in curr_class_field_names:
                        data[k] = v

            # copying user data,
            for k, v in user.__dict__.items():
                if k in curr_class_field_names:
                    data[k] = v

            record = PermanentUserDeletion.objects.create(**data)
            return record
        except Exception as e:
            return None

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
                        'ImageField',
                        self.profile_image.name,
                        content_type,
                        len(compressed_image),
                        None
                    )

        super().save(*args, **kwargs)


class UserAccountType(BaseContent):
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    account_type = models.ForeignKey(to=AccountType, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'account_type')


