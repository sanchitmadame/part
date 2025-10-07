from rest_framework import serializers

from apps.booking_engine.models import BookingMaster, GuestInfo, TransactionMaster, Gift
import json

class GuestInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = GuestInfo
        fields = '__all__'


class BookingMasterSerializer(serializers.ModelSerializer):
    guest_info = GuestInfoSerializer()

    class Meta:
        model = BookingMaster
        fields = '__all__'

    def create(self, validated_data):
        guest_info = validated_data.pop('guest_info', None)
        instance = BookingMaster.objects.create(**validated_data)
        if guest_info:
            guest_info, created = GuestInfo.objects.get_or_create(
                email=guest_info.get('email'), country=guest_info.get('country'),
                phone_code=guest_info.get('phone_code'), phone_number=guest_info.get('phone_number'),
                first_name=guest_info.get('first_name'), last_name=guest_info.get('last_name')
            )
            instance.guest_info = guest_info
            instance.save()
        return instance


class TransactionMasterSerializer(serializers.ModelSerializer):

    class Meta:
        model = TransactionMaster
        fields = '__all__'


class GiftSerializer(serializers.ModelSerializer):
    notify_to = serializers.ListField(
        child=serializers.EmailField(),
        allow_empty=True
    )

    class Meta:
        model = Gift
        fields = ['id', 'gift', 'city', 'notify_to']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['notify_to'] = instance.get_notify_to()
        return data

    def to_internal_value(self, data):
        validated_data = super().to_internal_value(data)
        # Convert list to JSON string for saving in model
        validated_data['notify_to'] = json.dumps(validated_data['notify_to'])
        return validated_data