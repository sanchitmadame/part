from datetime import datetime, time

import pytz
from django.db.models import Q
from rest_framework import serializers

from apps.booking.booking_model import Booking
from apps.properties.models import PropertyPurchaseLead
from apps.swap_booking.models import SwapBooking
from apps.users.models import UserAuth
from apps.users.serializers import UserAuthWithProfileSerializer


class SwapBookingSerializers(serializers.ModelSerializer):
    old_user_details = serializers.SerializerMethodField()
    new_user_details = serializers.SerializerMethodField()
    property_name = serializers.CharField(read_only=True, source="booking.property_id.title")
    property_id = serializers.CharField(read_only=True, source="booking.property_id.id")

    class Meta:
        model = SwapBooking
        fields = "__all__"

    def get_old_user_details(self, obj):
        if obj.old_user is not None:
            obj_user_auth = UserAuth.objects.get(id=obj.old_user.id)
            serializer = UserAuthWithProfileSerializer(obj_user_auth).data
            return serializer
        return None

    def get_new_user_details(self, obj):
        if obj.new_user is not None:
            obj_user_auth = UserAuth.objects.get(id=obj.new_user.id)
            serializer = UserAuthWithProfileSerializer(obj_user_auth).data
            return serializer
        return None


class SwapBookingViewSerializers(serializers.ModelSerializer):
    class Meta:
        model = SwapBooking
        fields = "__all__"


class SwapBookingWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = SwapBooking
        fields = "__all__"

    def to_internal_value(self, data):
        new_data = {}
        for k, v in data.items():
            if k.endswith('_id'):
                new_data[k.replace('_id', '')] = v

        new_data['start_date'] = datetime.strptime(data['start_date'], '%d-%m-%Y')
        new_data['start_date'] = datetime.combine(new_data['start_date'].date(), time(15, 0, 0)).date()

        new_data['end_date'] = datetime.strptime(data['end_date'], '%d-%m-%Y')
        new_data['end_date'] = datetime.combine(new_data['end_date'].date(), time(11, 0, 0)).date()
        return super().to_internal_value(new_data)

    def create(self, validated_data):
        if SwapBooking.objects.filter(booking_id=validated_data['booking']).exclude(is_swap_request_approved=0).exists():
            raise Exception("Swap Request For These Dates Already Exists")

        return super().create(validated_data=validated_data)


class BookingEligibleSwapSerializer(serializers.Serializer):
    swap_booking_id = serializers.IntegerField(required=False, allow_null=True)
    start_date = serializers.DateTimeField()
    end_date = serializers.DateTimeField()

    def to_internal_value(self, data):
        new_data = data.copy()
        # Localize and add the specific times
        new_data['start_date'] = pytz.utc.localize(datetime.strptime(new_data['start_date'], '%d-%m-%Y')).replace(hour=15, minute=0, second=0)
        new_data['end_date'] = pytz.utc.localize(datetime.strptime(new_data['end_date'], '%d-%m-%Y')).replace(hour=11, minute=0, second=0)

        try:
            start_year = new_data['start_date'].year
            end_year = new_data['end_date'].year
            new_data['is_same_year'] = start_year == end_year
        except Exception as e:
            new_data['is_same_year'] = False

        return super().to_internal_value(new_data)

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            start_year = datetime.strptime(representation['start_date'].split('T')[0], '%Y-%m-%d').year
            end_year = datetime.strptime(representation['end_date'].split('T')[0], '%Y-%m-%d').year
            representation['is_same_year'] = start_year == end_year
        except Exception as e:
            representation['is_same_year'] = False

        return representation

    def validate_swap_booking_id(self, value):
        if not SwapBooking.objects.filter(pk=value).exists():
            raise Exception('Invalid value for swap_booking_id')
        return value

    def validate(self, data):

        if data['start_date'].date() == data['end_date'].date():
            raise Exception('start-date & end-date should not be same')

        if data['start_date'] > data['end_date']:
            raise Exception('start-date should be less than end-date')

        swap_booking = SwapBooking.objects.select_related('booking').get(id=data['swap_booking_id'])

        if not swap_booking.booking.property_id:
            raise Exception('Property does not exits.')

        if not swap_booking.booking.user_auth_id:
            raise Exception('User does not exits.')

        purchase_request = (PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id')
                .get(property_id=swap_booking.booking.property_id, user_auth_id=swap_booking.booking.user_auth_id,
                     purchase_status=2, is_booking_allow=True, is_active_co_owner=True))

        if not purchase_request.number_of_shares_approved:
            raise Exception('Number of shares approved is not define.')

        if not purchase_request.booking_rules:
            raise Exception('BookingRule does not exists.')

        if not purchase_request.property_id.propertyholidayrule:
            raise Exception('PropertyHolidayRule does not exists.')

        self.check_overlapping_condition(
            property_id=swap_booking.booking.property_id,
            start_date=data['start_date'], end_date=data['end_date']
        )

        return data

    def check_overlapping_condition(self, property_id, start_date, end_date):

        # Booking already exists or not for given date - pending , approved, cancel request reject , cancel request
        overlapping_bookings = Booking.objects.filter(
            Q(property_id=property_id) & (
                    Q(start_date__lte=end_date, end_date__gte=start_date) |
                    Q(start_date__gte=start_date, end_date__lte=end_date) |
                    Q(start_date__lte=start_date, end_date__gte=end_date)
            )
        ).exclude(booking_status__in=[0, 4])

        if overlapping_bookings.exists():
            raise Exception ("Overlapping Booking")

