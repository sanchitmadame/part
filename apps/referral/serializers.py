from rest_framework import serializers
from apps.referral.models import (
    ReffralMaster, Campaign, ReffralUserType, ReffralCouponType, Coupon, Wallet, CouponAssignment, WalletTransaction,
    Referral, Products
)
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.accounts.models import User
from apps.booking.models import ReferralTable


class ReffralMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReffralMaster
        fields = "__all__"

    def create(self, validated_data):
        if ReffralMaster.objects.filter(title=validated_data.get('title')).exists():
            raise Exception(f'ReffralMaster with title: {validated_data.get("title")} already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('title'):
            if ReffralMaster.objects.filter(title=validated_data.get('title')).exclude(pk=instance.id).exists():
                raise Exception(f'ReffralMaster with title: {validated_data.get("title")} already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class CampaignSerializer(serializers.ModelSerializer):
    reffralmaster_title = serializers.CharField(source='reffralmaster_id.title', read_only=True)

    class Meta:
        model = Campaign
        fields = "__all__"

    def create(self, validated_data):
        if Campaign.objects.filter(code=validated_data.get('code')).exists():
            raise Exception(f'Campaign with code: {validated_data.get("code")} already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('code'):
            if Campaign.objects.filter(code=validated_data.get('code')).exclude(pk=instance.id).exists():
                raise Exception(f'Campaign with code: {validated_data.get("code")} already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class ReffralUserTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReffralUserType
        fields = "__all__"

    def create(self, validated_data):
        if ReffralUserType.objects.filter(title=validated_data.get('title')).exists():
            raise Exception(f'ReffralUserType with title: {validated_data.get("title")} already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('title'):
            if ReffralUserType.objects.filter(title=validated_data.get('title')).exclude(pk=instance.id).exists():
                raise Exception(f'ReffralUserType with title: {validated_data.get("title")} already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class ReffralCouponTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReffralCouponType
        fields = "__all__"

    def create(self, validated_data):
        if ReffralCouponType.objects.filter(title=validated_data.get('title')).exists():
            raise Exception(f'ReffralCouponType with title: {validated_data.get("title")} already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('title'):
            if ReffralCouponType.objects.filter(title=validated_data.get('title')).exclude(pk=instance.id).exists():
                raise Exception(f'ReffralCouponType with title: {validated_data.get("title")} already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class CouponSerializer(serializers.ModelSerializer):
    reffral_user_type_name = serializers.CharField(read_only=True, source="reffral_user_type.title")
    reffral_coupon_type_name = serializers.CharField(read_only=True, source="reffral_coupon_type.title")

    class Meta:
        model = Coupon
        fields = '__all__'

    def create(self, validated_data):
        if Coupon.objects.filter(code=validated_data.get('code')).exists():
            raise Exception(f'Coupon with code: {validated_data.get("code")} already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('code'):
            if Coupon.objects.filter(code=validated_data.get('code')).exclude(pk=instance.id).exists():
                raise Exception(f'Coupon with code: {validated_data.get("code")} already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = '__all__'


class CouponAssignmentSerializer(serializers.ModelSerializer):
    user = UserProfileDetailSerializer()
    coupon = CouponSerializer()
    from_wallet = WalletSerializer()
    coupon_name = serializers.CharField(read_only=True, source="coupon.name")

    class Meta:
        model = CouponAssignment
        fields = '__all__'


class WalletTransactionSerializer(serializers.ModelSerializer):
    wallet_name = serializers.CharField(read_only=True, source="wallet.name")
    coupon_code = serializers.CharField(read_only=True, source="coupon.code")

    class Meta:
        model = WalletTransaction
        fields = '__all__'


class ReferralUserSerializer(serializers.ModelSerializer):
    reffer_by = serializers.EmailField(read_only=True, source="referred_by.primary_email")

    class Meta:
        model = ReferralTable
        fields = "__all__"


class ReferralSerializer(serializers.ModelSerializer):
    reffer_by_email = serializers.CharField(read_only=True, source="referred_by.primary_email")

    class Meta:
        model = Referral
        fields = "__all__"


class ReferralUserSerializer(serializers.ModelSerializer):
    reffer_by = serializers.CharField(read_only=True, source="referred_by.primary_email")

    class Meta:
        model = Referral
        fields = ['reffer_to', 'curr_stage', 'referral_code', 'reffer_by', 'referral_apply_dt', 'reffer_status']


class UserReferralStatusSerializer(serializers.ModelSerializer):
    reffer_by = serializers.CharField(read_only=True, source="referred_by.primary_email")

    class Meta:
        model = Referral
        fields = ['referral_code', 'reffer_by', 'reffer_status']


"""class UserReferralSerializer(DynamicFieldsModelSerializer):
 
    class Meta:
        model = UserReferral
        fields = "__all__" """


class ReferralByGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Referral
        fields = "__all__"


class AuthUserGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = "__all__"


class ReferralUserSerializer(serializers.ModelSerializer):
    profile_table_data = serializers.SerializerMethodField()
    reffer_by = serializers.SerializerMethodField()

    class Meta:
        model = Referral
        fields = "__all__"

    def get_profile_table_data(self, obj):
        try:
            obj_user = User.objects.get(primary_email=obj.reffer_to)
            obj_profile = UserProfileDetail.objects.get(user=obj_user)
            serializers_profile = UserProfileDetailSerializer(obj_profile).data
            return serializers_profile
        except User.DoesNotExist:
            serializers_profile = []
            return serializers_profile

    def get_reffer_by(self, obj):
        try:
            obj_user = User.objects.get(primary_email=obj.referred_by.primary_email)
            return obj_user.primary_email
        except:
            return None

class ProductsSerializer(serializers.ModelSerializer):

    class Meta:
        model = Products
        fields = '__all__'

class CouponReadSerializer(serializers.ModelSerializer):
    product_name = serializers.SerializerMethodField()

    class Meta:
        model = Coupon
        fields = '__all__'

    def get_product_name(self, obj):
        if obj.product:
            return  obj.product.product_name
        return None
