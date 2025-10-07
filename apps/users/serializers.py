from datetime import date
from datetime import datetime


from django.contrib.auth.hashers import check_password, make_password
from django.utils.timezone import get_current_timezone
from rest_framework import serializers

from apps.properties.models import PropertyPurchaseLead, UserPropertyAgreement
from apps.referral.models import Referral
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.accounts.models import User
from apps.users.models import (
    AccountType, UserEmailChangeLog, UserAuthLog, UserOccasion, UserAuth, UserDeleteAndReactiveRequest, PermanentUserDeletion, ProfileTable
)
from apps.reference.serializers import CountrySerializer as CountrySerializers
from apps.reference.serializers import StateSerializer as StateSerializers
from apps.reference.serializers import CitySerializer as CitySerializers
from apps.users.notification import EmailNotification


class AccountTypeSerializers(serializers.ModelSerializer):
    user_type_name = serializers.SerializerMethodField()
    class Meta:
        model = AccountType
        fields = ['id', 'user_type', 'user_type_name']
    def get_user_type_name(self, obj):
        return obj.get_user_type_display()


class UserAuthSerializers(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['user_id', 'primary_email', 'email_verified', 'is_active', 'is_staff', 'is_superuser']


class UserAuthTwoFactorSerializers(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['is_two_factor_auth_active']


class ProfileTableSerializers(serializers.ModelSerializer):
    country_id = CountrySerializers()
    state_id = StateSerializers()
    city_id = CitySerializers()
    email = serializers.EmailField(read_only=True, source="user_auth.email")

    class Meta:
        model = ProfileTable
        fields = "__all__"


class ProfileTableGetSerializers(serializers.ModelSerializer):
    email = serializers.EmailField(read_only=True, source="user.primary_email")
    country_slug = serializers.SlugField(source="country_id.slug", read_only=True)
    state_slug = serializers.SlugField(source="state_id.slug", read_only=True)
    city_slug = serializers.SlugField(source="city_id.slug", read_only=True)

    class Meta:
        model = UserProfileDetail
        fields = "__all__"


class UserAuthGetSerializers(serializers.ModelSerializer):
    profile_table = serializers.SerializerMethodField()
    synced_with_hubspot = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['user_id', 'primary_email', 'synced_with_hubspot', 'profile_table', ]

    def get_profile_table(self, obj):
        try:
            obj_profile = UserProfileDetail.objects.get(user=obj)
            serializers_profile = UserProfileDetailSerializer(obj_profile).data
            return serializers_profile
        except UserProfileDetail.DoesNotExist:
            return None

    def get_synced_with_hubspot(self, obj):
        return True if obj.hubspot_vid else False


class PropertyPurchaseLeadGetSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    user_details = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = ['id', 'number_of_shares_approved', 'user_details', 'property_name', 'is_active_co_owner',
                  'is_booking_allow', ]

    def get_user_details(self, obj):
        user = obj.user
        serializers_user = UserAuthGetSerializers(user).data
        return serializers_user


class UserEmailChangeLogSerializers(serializers.ModelSerializer):

    class Meta:
        model = UserEmailChangeLog
        fields = ['id', 'old_email', 'user', 'new_email']


# for get api
class ProfileTableSerializer(serializers.ModelSerializer):
    country_name=serializers.CharField(read_only=True, source="country_id.name")
    state_name=serializers.CharField(read_only=True, source="state_id.state_name")
    city_name=serializers.CharField(read_only=True, source="city_id.city_name")

    class Meta:
        model = UserProfileDetail
        fields = '__all__'

    def get_country_name(self, obj):
        return obj.country_id.name if obj.country_id else None

    def get_state_name(self, obj):
        return obj.state_id.state_name if obj.state_id else None

    def get_city_name(self, obj):
        return obj.city_id.city_name if obj.city_id else None


class UserAuthWithProfileSerializer(serializers.ModelSerializer):
    profiletable = ProfileTableSerializer(source='userprofiledetail', read_only=True)

    class Meta:
        model = User
        fields = '__all__'


class UserOccasionSerializer(serializers.ModelSerializer):
    occasion_name=serializers.CharField(read_only=True, source="occasion.occasion_name")
    relationship_name=serializers.CharField(read_only=True, source="relationship.relationship_name")

    class Meta:
        model = UserOccasion
        fields = "__all__"

    def create(self, validated_data):
        return UserOccasion.objects.create(**validated_data)

    def update(self, instance, validated_data):
        validated_data.pop('user', None)
        UserOccasion.objects.filter(id=instance.id).update(**validated_data)
        instance.refresh_from_db()
        return instance

class UserPropertyAgreementAllSerializers(serializers.ModelSerializer):
    class Meta:
        model = UserPropertyAgreement
        fields = '__all__'


class RegisterUserPurchaseLeadSerializer(serializers.ModelSerializer):
    property_name=serializers.CharField(read_only=True, source="property_id.title")
    email=serializers.CharField(read_only=True, source="user.primary_email")
    userproperty_agreement_file = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = '__all__'

    def get_userproperty_agreement_file(self, obj):
        obj_property_agreement = UserPropertyAgreement.objects.filter(property_id = obj.property_id.id, user = obj.user)
        serializers_property_agreement = UserPropertyAgreementAllSerializers(obj_property_agreement, many = True).data
        return serializers_property_agreement
    

class RegisterUserAllViewSerializer(serializers.ModelSerializer):
    
    user_details = serializers.SerializerMethodField()
    user_purchaseleads = serializers.SerializerMethodField()
    user_useroccasion = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['user_id','primary_email','user_account_type_id','is_verified','is_active','is_login_by_social_login','is_two_factor_auth_active','is_referred_user','login_count','is_superuser','is_staff',
        'is_admin','subsbase_connected','is_referrer', 'referral_code', 'is_referred_user','user_details','user_purchaseleads','user_useroccasion']

    def get_user_details(self,obj):
        try:
            obj_profile = UserProfileDetail.objects.get(user=obj)
            serializer = ProfileTableSerializer(obj_profile).data
            return serializer
        except UserProfileDetail.DoesNotExist:
            return None

    def get_user_purchaseleads(self,obj):
        obj_purchaselead = PropertyPurchaseLead.objects.filter(user=obj, purchase_status=2)
        serializer = RegisterUserPurchaseLeadSerializer(obj_purchaselead, many=True).data
        return serializer
    
    def get_user_useroccasion(self,obj):
        obj_useroccasion = UserOccasion.objects.filter(user_auth = obj.user_id)
        serializer = UserOccasionSerializer(obj_useroccasion, many=True).data
        return serializer
    

# new implementation
class SignupWriteSerializer(serializers.ModelSerializer):
    profile = serializers.DictField()

    ip_address = serializers.CharField(allow_blank=True, allow_null=True)
    referral_code = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    campaign_code = serializers.CharField(allow_blank=True, allow_null=True, required=False)


    primary_phone = serializers.CharField()

    class Meta:
        model = UserAuth
        fields = ['email', 'password', 'primary_phone', 'profile', 'ip_address', 'referral_code', 'campaign_code']

    def create(self, validated_data):
        profile_data = validated_data.pop('profile')
        ip_address = validated_data.pop('ip_address', None)
        referral_code = validated_data.pop('referral_code', None)
        campaign_code = validated_data.pop('campaign_code', None)

        password = validated_data.pop('password')
        validated_data['primary_email'] = validated_data['email'].lower()
        validated_data['primary_phone'] = validated_data['primary_phone']
        del validated_data['email']

        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()

        profile_data['user'] = user
        profile = UserProfileDetail.objects.create(**profile_data)
        authlog_data = {'ip_address': ip_address, 'user_auth': user}
        user_auth_log = UserAuthLog.objects.create(**authlog_data)

        referral = Referral.objects.filter(reffer_to=user.primary_email).first()
        if referral:
            referral.curr_stage = "Stage 2"
            referral.referral_apply_dt = date.today()
            referral.save()
            user.is_referred_user = True
            user.save()

        if referral_code:
            referrer_user = User.objects.filter(referral_code=referral_code).first()
            if referrer_user:
                user.is_referred_user = True
                user.save()
                referral = Referral.objects.create(
                    reffer_to=user.primary_email,
                    curr_stage="Stage2",
                    campaign_code=campaign_code,
                    referral_code=referral_code,
                    referred_by=referrer_user,
                    referral_apply_dt=datetime.now(tz=get_current_timezone()),
                    reffer_status="Pending",
                    is_coupon_allocated=False
                )
                en = EmailNotification()
                email_status = (
                        en.send_email(
                            user.primary_email, "Successfully Used a Referral Code", "", "referee",
                            data={"username": user.userprofiledetail.first_name or None,
                                  "referral": referrer_user.userprofiledetail.first_name or "Referral"}
                        )
                        and en.send_email(
                    referrer_user.primary_email, "Referral Code Was Successfully Used", "", "referral",
                    data={"username": referrer_user.userprofiledetail.first_name or None,
                          "referee": user.userprofiledetail.first_name or "referee"})
                )

        return user


class SignUpSuperUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    confirm_password = serializers.CharField()

    def validate(self, attrs):
        if User.objects.filter(primary_email=attrs['email']).exists():
            raise Exception('User already exist with this email address.')

        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError('password and confirm-password should be same.')

        return attrs

    def create(self, validated_data):
        validated_data['primary_email'] = validated_data['primary_email'].lower()
        user = User.objects.create_superuser(primary_email=validated_data['primary_email'], password=validated_data['password'], is_admin=True)
        return user


class PasswordAndSecuritySerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    new_password = serializers.CharField()
    new_confirm_password = serializers.CharField()

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_confirm_password']:
            raise serializers.ValidationError('new-password and new-confirm-password should be same.')
        return attrs

    def create(self, validated_data):
        user = User.objects.get(primary_email=validated_data['email'])
        if not check_password(validated_data['password'], user.password):
            raise serializers.ValidationError('Invalid old password.')
        user.password = make_password(validated_data['new_password'])
        user.password_update_date = date.today()
        user.save()
        return user


class UserDeleteAndReactiveRequestSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserDeleteAndReactiveRequest
        fields = '__all__'


class PermanentUserDeletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PermanentUserDeletion
        fields = '__all__'
