import datetime

import requests
from django.conf import settings
from rest_framework import serializers

from apps.users.models import UserAuth, AccountType, ProfileTable
from apps.landlord.models import MapRentalProperty, LandlordBooking, LandlordProperty, AccountManager
from apps.booking_engine.models import PropertyModel, PropertyAddress, PropertyAmenities, PropertyPricing, BookingMaster


class UserAuthMappingSerializers(serializers.ModelSerializer):
    class Meta:
        model = UserAuth
        fields = ['id', 'email']


class MapRentalPropertySerializer(serializers.ModelSerializer):
    user = UserAuthMappingSerializers()
    rental_property = serializers.SerializerMethodField()

    class Meta:
        model = MapRentalProperty
        fields = "__all__"

    def get_rental_property(self, obj):
        data = self.context.get('data')
        if data:
            return data.get(obj.hostify_property_id, {'name': '', 'city': '', 'nickname': ''})
        else:
            return {'name': '', 'city': '', 'nickname': ''}


class MapRentalPropertyWriteOnlySerializer(serializers.ModelSerializer):

    class Meta:
        model = MapRentalProperty
        fields = "__all__"


class LandlordBookingSerializer(serializers.ModelSerializer):

    class Meta:
        model = LandlordBooking
        fields = ('hostify_property_id', 'hostify_reservation_id', 'user', 'status', 'start_date', 'end_date')


class LandlordBookingDetailSerializer(serializers.ModelSerializer):

    class Meta:
        model = LandlordBooking
        fields = '__all__'


class PropertyModelSerializer(serializers.ModelSerializer):

    class Meta:
        model = PropertyModel
        fields = ['id', 'property_name']


class LandlordPropertySerializer(serializers.ModelSerializer):

    email = serializers.EmailField(read_only=True, source="user.email")
    property_name = serializers.CharField(read_only=True, source="property.property_name")

    class Meta:
        model = LandlordProperty
        exclude = ('last_updated_date', 'created_date')


class LandlordPropertyWriteOnlySerializer(serializers.ModelSerializer):

    class Meta:
        model = LandlordProperty
        exclude = ('last_updated_date', 'created_date')


class UserAuthSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserAuth
        fields = ['id', 'email', 'user_account_type_id']


class AccountManagerSerializer(serializers.ModelSerializer):
    user = serializers.EmailField(read_only=True, source="user.email")
    landlord = serializers.EmailField(read_only=True, source="landlord.email")

    class Meta:
        model = AccountManager
        exclude = ('last_updated_date', 'created_date')


class UserAuthReadSerializer(serializers.ModelSerializer):
    landlord_count  = serializers.SerializerMethodField()
    # landlord  = serializers.SerializerMethodField()

    class Meta:
        model = UserAuth
        fields = ['id', 'email', 'landlord_count']

    def get_landlord_count(self, obj):
        landlord = AccountManager.objects.filter(user=obj.id)
        landlord_count = landlord.count()
        return landlord_count

    # def get_landlord(self, obj):
    #     landlord = AccountManager.objects.filter(user=obj.id)
    #     landlord_serializer = AccountManagerSerializer(landlord, many=True).data
    #     return landlord_serializer


class AccountManagerWriteOnlySerializer(serializers.ModelSerializer):

    class Meta:
        model = AccountManager
        exclude = ('last_updated_date', 'created_date')


class AccountTypeReadSerializers(serializers.ModelSerializer):

    class Meta:
        model = AccountType
        exclude = ('last_updated_date', 'created_date')


class ProfileTableReadSerializers(serializers.ModelSerializer):

    class Meta:
        model = ProfileTable
        fields = ['id', 'first_name', 'middle_name', 'last_name', 'user_auth']


class PropertyGetSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='property_name', read_only=True)
    unit = serializers.SerializerMethodField()
    address = serializers.SerializerMethodField()
    id = serializers.CharField(source='property_uid', read_only=True)

    class Meta:
        model = PropertyModel
        fields = ['id', 'name', 'unit', 'address']

    def get_address(self, obj):
        property_address = PropertyAddress.objects.filter(property_uid=obj).first()
        if not property_address:
            return ""

        address_parts = [
            property_address.address,
            property_address.state,
            property_address.city,
            f"- {property_address.zipcode}" if property_address.zipcode else ""
        ]

        return ", ".join(filter(None, address_parts))

    def get_unit(self, obj):
        return 1


class UserPropertyDetailsSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='property_name', read_only=True)
    thumbnail_file = serializers.URLField(source='main_photo', read_only=True)
    bedrooms = serializers.SerializerMethodField()
    bathrooms = serializers.SerializerMethodField()
    pricing = serializers.SerializerMethodField()
    average_rating = serializers.FloatField(source='overall_reviews', default=0)
    address = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    zipcode = serializers.SerializerMethodField()
    lat = serializers.SerializerMethodField()
    lng = serializers.SerializerMethodField()
    unit = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = PropertyModel
        fields = [
            'id', 'name', 'thumbnail_file', 'bedrooms', 'bathrooms', 'pricing', 'average_rating', 'address', 'city',
            'zipcode', 'lat', 'lng', 'unit', 'status'
        ]

    def get_bedrooms(self, obj):
        amenities = PropertyAmenities.objects.filter(property_uid=obj).first()
        return amenities.bedrooms if amenities else 0

    def get_bathrooms(self, obj):
        amenities = PropertyAmenities.objects.filter(property_uid=obj).first()
        return round(amenities.bathrooms) if amenities and amenities.bathrooms is not None else 0

    def get_pricing(self, obj):
        pricing = PropertyPricing.objects.filter(property_uid=obj).first()
        if pricing:
            return {
                'currency': pricing.currency or "USD",
                'dailyRate': pricing.daily_rate or 0
            }
        return {
            'currency': "USD",
            'dailyRate': 0
        }

    def get_address(self, obj):
        addr = PropertyAddress.objects.filter(property_uid=obj).first()
        return addr.address if addr and addr.address else ""

    def get_city(self, obj):
        addr = PropertyAddress.objects.filter(property_uid=obj).first()
        return addr.city if addr else ""

    def get_zipcode(self, obj):
        addr = PropertyAddress.objects.filter(property_uid=obj).first()
        return addr.zipcode if addr else ""

    def get_lat(self, obj):
        addr = PropertyAddress.objects.filter(property_uid=obj).first()
        return addr.latitude if addr else None

    def get_lng(self, obj):
        addr = PropertyAddress.objects.filter(property_uid=obj).first()
        return addr.langitude if addr else None

    def get_unit(self, obj):
        return 1

    def get_status(self, obj):
        today = datetime.date.today()

        today_bookings = BookingMaster.objects.filter(
            pms_property_uid=obj.property_uid,
            checkin_date__lte=today,
            checkout_date__gt=today
        )

        if not today_bookings.exists():
            return "Vacant"

        if today_bookings.filter(pms_booking_type__iexact='BLOCKED').exists() or \
                today_bookings.filter(pms_booking_type__iexact='BOOKING').exists():
            return "Occupied"

        if today_bookings.filter(pms_booking_type__iexact='INQUIRY').exists() or \
                today_bookings.filter(pms_booking_type__iexact='BOOKING_REQUEST').exists():
            return "Vacant"

        return "Vacant"


class PropertyBookingsSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    stay = serializers.SerializerMethodField()
    nights = serializers.SerializerMethodField()
    unit = serializers.SerializerMethodField()
    rate = serializers.SerializerMethodField()
    type = serializers.CharField(source='pms_booking_type')
    platform = serializers.CharField(source='pms_source')
    status = serializers.SerializerMethodField()
    address = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()

    class Meta:
        model = BookingMaster
        fields = [
            'id', 'name', 'stay', 'nights', 'unit', 'rate',
            'type', 'platform', 'status', 'address', 'rating'
        ]

    def get_nights(self, obj):
        if obj.checkin_date and obj.checkout_date:
            delta = obj.checkout_date - obj.checkin_date
            nights = delta.days
            # If there's any remaining time after full days, count it as an extra night
            if delta.seconds > 0:
                nights += 1
            return nights
        return 0
    def get_name(self, obj):
        if obj.guest_info:
            first = obj.guest_info.first_name or ""
            last = obj.guest_info.last_name or ""
            return f"{first} {last}".strip()

        return ""

    def get_stay(self, obj):
        if obj.checkin_date and obj.checkout_date:
            return f"{obj.checkin_date.strftime('%Y-%m-%d %H:%M:%S')} - {obj.checkout_date.strftime('%Y-%m-%d %H:%M:%S')}"
        return ""

    def get_unit(self, obj):
        return 1  # Hardcoded as per your request

    def get_status(self, obj):
        try:

            now = datetime.datetime.now().date()
            checkout_date = obj.checkout_date.date()

            lead_status = obj.pms_booking_status or ""

            if lead_status in ["NEW", "PENDING"]:
                return "Confirmed" if checkout_date > now else "Completed"
            elif lead_status == "BOOKED" :
                return "Confirmed" if checkout_date > now else "Completed"
            elif lead_status in ["CLOSED", "CANCELLED", "DECLINED"]:
                return "Cancelled"
            else:
                return lead_status

        except Exception:
            return "Unknown"

    def get_address(self, obj):
        try:
            property_obj = PropertyModel.objects.filter(property_uid=obj.pms_property_uid).first()
            if not property_obj:
                return None

            address = PropertyAddress.objects.filter(property_uid=property_obj).first()
            if address and address.city:
                return address.city
        except Exception:
            pass
        return None

    def get_rating(self, obj):
        property_obj = PropertyModel.objects.filter(property_uid=obj.pms_property_uid).first()
        if not property_obj:
            return 0.0

        if property_obj and property_obj.overall_reviews is not None:
            return property_obj.overall_reviews

        return 0.0

    def get_rate(self, obj):
        nights = self.get_nights(obj)  # Use the correct nights calculation
        rate = obj.sub_total or 0
        print(rate,nights,"lok")
        try:
            if nights > 0:
                return round(rate / nights, 2)
        except (TypeError, ZeroDivisionError):
            pass

        return 0.0