import datetime

import django.core.files.base
from django.conf import settings
from django.db.models import Q
from rest_framework import serializers

from apps.investor.models import (
    Wallet, SharePriceMaster, OfferPriceMaster, SharePurchaseLimitMaster, OnboardingStepMaster, KnowledgeMaster,
    ProfileStatus, UserOrder, WalletTransaction, UserOrderLegalDocument
)
from apps.properties.models import Property
from apps.accounts.models import User
from apps.users.models import ProfileTable


class UserSerializer(serializers.ModelSerializer):

    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('user_id', 'primary_email', 'name')

    def get_name(self, obj):
        if hasattr(obj, 'profiletable'):
            return f'{obj.profiletable.first_name} {obj.profiletable.last_name}'
        return 'N/A'


class PropertyReadSerializer(serializers.ModelSerializer):
    property_type = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Property
        fields = ('id', 'title', 'property_type')

    def get_property_type(self, obj):
        if obj.property_type_id:
            return obj.property_type_id.name
        return None


class WalletReadSerializer(serializers.ModelSerializer):
    user = UserSerializer()

    class Meta:
        model = Wallet
        fields = '__all__'


class WalletWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = Wallet
        fields = '__all__'


class SharePriceMasterReadSerializer(serializers.ModelSerializer):
    property = PropertyReadSerializer()

    class Meta:
        model = SharePriceMaster
        exclude = ('created_date', 'last_updated_date')


class SharePriceMasterOnlyReadSerializer(serializers.ModelSerializer):

    is_active = serializers.SerializerMethodField()

    class Meta:
        model = SharePriceMaster
        exclude = ('created_date', 'last_updated_date')

    def get_is_active(self, obj):
        if obj.from_date and obj.to_date:
            if obj.from_date.date() <= datetime.date.today() <= obj.to_date.date():
                return True
        return False


class SharePriceMasterWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SharePriceMaster
        fields = '__all__'

    def validate(self, data):
        queryset = SharePriceMaster.objects.filter(property_id=data['property']).filter(
            (Q(from_date__date__lte=data['from_date']) & Q(to_date__date__gte=data['from_date']))
            | (Q(from_date__date__lte=data['to_date']) & Q(to_date__date__gte=data['to_date']))
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError("Invalid date range selected".title())
        return data


class OfferPriceMasterReadSerializer(serializers.ModelSerializer):
    property = PropertyReadSerializer()

    class Meta:
        model = OfferPriceMaster
        fields = '__all__'


class OfferPriceMasterWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferPriceMaster
        fields = '__all__'

    def validate(self, data):
        queryset = OfferPriceMaster.objects.filter(property_id=data['property']).filter(
            (Q(from_date__date__lte=data['from_date']) & Q(to_date__date__gte=data['from_date']))
            | (Q(from_date__date__lte=data['to_date']) & Q(to_date__date__gte=data['to_date']))
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError("Invalid date range selected".title())
        return data


class SharePurchaseLimitMasterReadSerializer(serializers.ModelSerializer):
    property = PropertyReadSerializer()

    class Meta:
        model = SharePurchaseLimitMaster
        fields = '__all__'


class SharePurchaseLimitMasterOnlyReadSerializer(serializers.ModelSerializer):

    class Meta:
        model = SharePurchaseLimitMaster
        fields = '__all__'


class SharePurchaseLimitMasterWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SharePurchaseLimitMaster
        fields = '__all__'


class OnboardingStepMasterSerializer(serializers.ModelSerializer):

    class Meta:
        model = OnboardingStepMaster
        # fields = '__all__'
        exclude = ('created_date', 'last_updated_date')


class KnowledgeMasterSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if data.get('image') and not isinstance(data.get('image'), django.core.files.base.File):
            del data['image']
        return super().to_internal_value(data)

    class Meta:
        model = KnowledgeMaster
        fields = '__all__'


class ProfileStatusReadSerializer(serializers.ModelSerializer):

    onboarding_step = OnboardingStepMasterSerializer()
    user = UserSerializer()

    class Meta:
        model = ProfileStatus
        fields = '__all__'

    @staticmethod
    def custom_empty_response_data(user_id):
        try:
            user = User.objects.get(pk=user_id)
            data = []
            steps = OnboardingStepMaster.objects.filter()
            for i in steps:
                temp = {
                        'id': 0,
                        'user': UserSerializer(user).data,
                        'onboarding_step': OnboardingStepMasterSerializer(i).data,
                        'status': 'pending',
                        'is_verified': False
                    }
                data.append(temp)
        except Exception as e:
            print('Exception at custom_empty_response_data(): ', e)
        return data

    @staticmethod
    def custom_response_data(data):
        temp = {}
        try:
            for record in data:
                user = record['user']
                if user['user_id'] not in temp:
                    temp[user['user_id']] = {'user_id': user['user_id'], 'primary_email': user['primary_email'], 'name': user['name'], 'statuses': []}

                temp[user['user_id']]['statuses'].append(
                    {
                        'id': record['onboarding_step']['id'],
                        'step_name': record['onboarding_step']['step_name'],
                        'status': record['status'],
                        'is_verified': record['is_verified']
                    }
                )
        except Exception as e:
            print('Exception at custom_response_data(): ', e)

        return list(temp.values())


class ProfileStatusWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProfileStatus
        fields = '__all__'


class PropertySharePriceAndPurchaseLimitSerializer(serializers.ModelSerializer):
    per_share_price = serializers.SerializerMethodField()
    purchase_limit = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = ('id', 'title', 'slug', 'per_share_price', 'purchase_limit')

    def get_per_share_price(self, obj):
        queryset = obj.sharepricemaster_set.filter()
        return SharePriceMasterOnlyReadSerializer(queryset, many=True).data

    def get_purchase_limit(self, obj):
        purchase_limit = obj.sharepurchaselimitmaster_set.filter().first()
        if purchase_limit:
            return SharePurchaseLimitMasterOnlyReadSerializer(purchase_limit).data
        else:
            return {}


class UserOrderLegalDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserOrderLegalDocument
        exclude = ('created_date', 'last_updated_date')


class UserOrderReadSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    property = PropertyReadSerializer()
    legal_document = serializers.SerializerMethodField()

    class Meta:
        model = UserOrder
        fields = '__all__'

    def get_legal_document(self, obj):
        legal_doc = obj.legal_documents.all().first()
        if legal_doc:
            data = UserOrderLegalDocumentSerializer(legal_doc).data
            return f'{data["document"]}'
        return ''


class UserOrderWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserOrder
        fields = '__all__'


class WalletTransactionReadSerializer(serializers.ModelSerializer):
    wallet = WalletReadSerializer()

    class Meta:
        model = WalletTransaction
        fields = '__all__'
