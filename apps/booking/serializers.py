import json
from datetime import datetime
from logging import exception

import pytz
from django.db.models import Q
from rest_framework import serializers

from apps.booking.models import Booking
from apps.booking.models import (
    BookingType, BookingRule, MaximumBookingNightsCount, Season, HolidayPlan, QuotaManagement
)
from apps.properties.models import UserQuota, PropertyPurchaseLead, Property, MaintenanceDays, PropertyHolidayRule
from apps.properties.serializers import (
    PropertyAllSerializers, PropertyCustomSerializer, MaintainainceDaysSerializer, HolidayPlanSerializer,
    UserQuotaSerializer
)
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer


class BookingTypeSerializers(serializers.ModelSerializer):
    class Meta:
        model = BookingType
        fields = "__all__"


class BookingRuleSerializer(serializers.ModelSerializer):
    city = serializers.SerializerMethodField()
    country = serializers.SerializerMethodField()
    state = serializers.SerializerMethodField()
    is_short_booking_available = serializers.SerializerMethodField()

    class Meta:
        model = BookingRule
        fields = '__all__'

    def get_city(self, obj):
        return obj.city_id.city_name if obj.city_id else None

    def get_country(self, obj):
        return obj.city_id.country_id.name if obj.city_id and obj.city_id.country_id else None

    def get_state(self, obj):
        return obj.city_id.state_id.state_name if obj.city_id and obj.city_id.state_id else None

    def get_is_short_booking_available(self, obj):
        return int(obj.is_short_booking_available)


class BookingRuleWriteSerializer(serializers.ModelSerializer):

    class Meta:
        model = BookingRule
        fields = '__all__'

    def create(self, validated_data):
        # If is_short_booking_available is False, do not save after_days and till_days
        if not validated_data.get('is_short_booking_available'):
            validated_data.pop('after_days', None)
            validated_data.pop('till_days', None)
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        # If is_short_booking_available is False, do not save after_days and till_days
        if not validated_data.get('is_short_booking_available'):
            validated_data.pop('after_days', None)
            validated_data.pop('till_days', None)
        return super().update(instance=instance, validated_data=validated_data)


class MaximumBookingNightsCountSerializers(serializers.ModelSerializer):
    class Meta:
        model = MaximumBookingNightsCount
        fields = "__all__"


class SeasonSerializers(serializers.ModelSerializer):
    class Meta:
        model = Season
        fields = "__all__"


class UserQuotaSerializers(serializers.ModelSerializer):
    class Meta:
        model = UserQuota
        fields = "__all__"


class HolidayPlanSerializers(serializers.ModelSerializer):
    city_id = serializers.SerializerMethodField()
    country_id = serializers.SerializerMethodField()
    state_id = serializers.SerializerMethodField()
    booking_rule_name = serializers.CharField(read_only=True, source="property_bookingrule_id.booking_rule_name")
    season_name = serializers.CharField(read_only=True, source="property_season_id.season_name")
    calender_colour_code = serializers.CharField(read_only=True, source="property_season_id.calender_colour_code")
    holiday_plan_name = serializers.CharField(read_only=True, source="holidayplan_id.holiday_plan_name")

    class Meta:
        model = HolidayPlan
        fields = "__all__"

    def get_city_id(self, obj):
        return obj.city_id.city_name if obj.city_id else None

    def get_country_id(self, obj):
        return obj.city_id.country_id.name if obj.city_id and obj.city_id.country_id else None

    def get_state_id(self, obj):
        return obj.city_id.state_id.state_name if obj.city_id and obj.city_id.state_id else None


class QuotaManagementSerializer(serializers.ModelSerializer):
    season_name = serializers.CharField(read_only=True, source="season.season_name")

    class Meta:
        model = QuotaManagement
        fields = '__all__'


class ProfileTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfileDetail
        fields = ['id', 'first_name', 'last_name']


class AuthUserSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField()
    property_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['user_id', 'primary_email', 'profile', 'property_count']

    def get_property_count(self, obj):
        obj_purchaselead = PropertyPurchaseLead.objects.filter(user_id=obj.user_id, purchase_status=2).count()
        return obj_purchaselead

    def get_profile(self, obj):
        try:
            profile_obj = UserProfileDetail.objects.get(user=obj)
            return ProfileTableSerializer(profile_obj).data
        except UserProfileDetail.DoesNotExist:
            return None


class BookingSerializer(serializers.ModelSerializer):
    user = UserProfileDetailSerializer(many=True, read_only=True)
    property = PropertyAllSerializers(many=True, read_only=True)
    user_details = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = '__all__'
        depth = 1

    def get_user_details(self, obj):
        try:
            profile_obj = UserProfileDetail.objects.get(user=obj.user)
            return ProfileTableSerializer(profile_obj).data
        except UserProfileDetail.DoesNotExist:
            return None


class BookingGetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = '__all__'


class BookingCSVSerializer(serializers.ModelSerializer):
    start_season_name = serializers.CharField(read_only=True, source="start_season.season_name")
    end_season_name = serializers.CharField(read_only=True, source="end_season.season_name")
    end_year_start_season_name = serializers.CharField(read_only=True, source="end_year_start_season.season_name")
    end_year_end_season_name = serializers.CharField(read_only=True, source="end_year_end_season.season_name")
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    user_email = serializers.EmailField(read_only=True, source="user.primary_email")

    class Meta:
        model = Booking
        fields = '__all__'


class BookingSerializers(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ['id', 'start_date', 'end_date']


class PropertyPurchaseLeadApprovedGetSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="property_id.city_id.country_id.name")
    property_details = serializers.SerializerMethodField()
    maintenance_days = serializers.SerializerMethodField()
    holiday_plan = serializers.SerializerMethodField()
    user_quotas = serializers.SerializerMethodField()
    allocated_star_nights = serializers.SerializerMethodField()
    other_bookings = serializers.SerializerMethodField()
    self_bookings = serializers.SerializerMethodField()
    booking_rule = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = ['property_id', 'user_auth_id', 'number_of_shares', 'is_fully_interested', 'requested_date',
                  'schedule_call', 'purchase_status', 'number_of_shares_approved', 'allocated_star_nights_ids',
                  'closing_date', 'closing_price', 'description', 'is_active_co_owner', 'is_booking_allow',
                  'property_details', 'maintenance_days', 'holiday_plan', 'user_quotas', 'allocated_star_nights',
                  'other_bookings', 'self_bookings', 'booking_rule', 'country_name']

    def get_property_details(self, obj):
        obj_property = Property.objects.get(id=obj.property_id.id)
        serializers_property = PropertyCustomSerializer(obj_property).data
        return serializers_property

    def get_maintenance_days(self, obj):
        obj_maintenance_days = MaintenanceDays.objects.filter(property_id=obj.property_id.id)
        serializers_maintenance_day = MaintainainceDaysSerializer(obj_maintenance_days, many=True).data
        return serializers_maintenance_day

    def get_holiday_plan(self, obj):
        try:
            obj_property = Property.objects.get(id=obj.property_id.id)
            property_holiday_rule = PropertyHolidayRule.objects.get(property_id=obj_property)
            city_id = property_holiday_rule.city_id
            holidayplan_obj = HolidayPlan.objects.filter(city_id=city_id).exclude(is_start_night=True).exclude(
                is_holiday=True)
            serializers_holiday_plan = HolidayPlanSerializer(holidayplan_obj, many=True).data
            return serializers_holiday_plan
        except PropertyHolidayRule.DoesNotExist:

            return []

    def get_user_quotas(self, obj):
        obj_user_quota = UserQuota.objects.filter(propertypurchaselead_id=obj.id)
        obj_user_quota = obj_user_quota.order_by("season_id__position")
        serializers_user_quota = UserQuotaSerializer(obj_user_quota, many=True).data
        return serializers_user_quota

    def get_allocated_star_nights(self, obj):
        serializers_allocated_star_nights_ids_data = HolidayPlanSerializer(
            obj.allocated_star_nights_ids.all(), many=True
        ).data
        return serializers_allocated_star_nights_ids_data

    def get_other_bookings(self, obj):
        obj_booking = Booking.objects.filter(property_id=obj.property_id.id, booking_status=2).exclude(
            user_auth_id=obj.user_auth_id).exclude(booking_status=0).exclude(booking_status=3).exclude(
            booking_status=4).exclude(booking_status=5)
        serializers_booking = BookingSerializers(obj_booking, many=True).data
        return serializers_booking

    def get_self_bookings(self, obj):
        obj_booking = Booking.objects.filter(property_id=obj.property_id.id, user_auth_id=obj.user_auth_id.id).exclude(
            booking_status=0).exclude(booking_status=3).exclude(booking_status=4)
        serializers_booking = BookingSerializers(obj_booking, many=True).data
        return serializers_booking

    def get_booking_rule(self, obj):
        try:
            obj_property = Property.objects.get(id=obj.property_id.id)
            obj_bookingrule = BookingRule.objects.get(city_id=obj_property.city_id)
            serializers_bookingrule = BookingRuleSerializer(obj_bookingrule).data
            return serializers_bookingrule
        except BookingRule.DoesNotExist:
            return []


class BookingEligibleSerializer(serializers.Serializer):
    property_id = serializers.IntegerField()
    user_auth_id = serializers.IntegerField()
    start_date = serializers.DateTimeField()
    end_date = serializers.DateTimeField()
    booking_id = serializers.IntegerField(required=False, allow_null=True)
    family_member = serializers.IntegerField(required=False, allow_null=True)

    def to_internal_value(self, data):
        new_data = data.copy()
        new_data['start_date'] = datetime.strptime(new_data['start_date'], '%d-%m-%Y').replace(hour=15, minute=0, second=0)
        new_data['end_date'] = datetime.strptime(new_data['end_date'], '%d-%m-%Y').replace(hour=11, minute=0, second=0)

        try:
            start_year = new_data['start_date'].year
            end_year = new_data['end_date'].year
            new_data['is_same_year'] = start_year == end_year
        except Exception as e:
            new_data['is_same_year'] = False

        return super().to_internal_value(new_data)

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        with_admin_permission, family_member_data = self.get_check_with_admin_permission(
            instance.get('user_auth_id'), instance.get('family_member')
        )
        representation['with_admin_permission'] = with_admin_permission
        representation['family_member'] = family_member_data
        representation['booking_id'] = self.get_swap_booking_data(instance.get('booking_id'))
        try:
            start_year = datetime.strptime(representation['start_date'].split('T')[0], '%Y-%m-%d').year
            end_year = datetime.strptime(representation['end_date'].split('T')[0], '%Y-%m-%d').year
            representation['is_same_year'] = start_year == end_year
        except Exception as e:
            representation['is_same_year'] = False

        return representation

    def validate_property_id(self, value):
        if not Property.objects.filter(pk=value).exists():
            raise Exception('Invalid value for property_id')
        return value

    def validate_user_auth_id(self, value):
        if not User.objects.filter(pk=value).exists():
            raise Exception('Invalid value for user_auth_id')
        return value

    def validate_booking_id(self, value):
        if value:
            if not Booking.objects.filter(pk=value).exists():
                raise Exception('Invalid value for booking_id')
        return value

    def validate_family_member(self, value):
        if value:
            if not User.objects.filter(pk=value, user_account_type_id__user_type=3).exists():
                raise Exception('Invalid value for family_member')
        return value

    def validate(self, data):
        if data['start_date'].date() == data['end_date'].date():
            raise Exception('start-date & end-date should not be same')

        if data['start_date'] > data['end_date']:
            raise Exception('start-date should be less than end-date')

        purchase_request = PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id').filter(
            property_id=data['property_id'], user_id=data['user_auth_id'], purchase_status=2, is_booking_allow=True
        ).first()

        if not purchase_request:
            raise Exception('No approved property purchase lead found for this user and property')

        if not purchase_request.number_of_shares_approved :
            raise Exception('Number of shares approved is not define.')

        if not purchase_request.booking_rules:
            raise Exception('BookingRule does not exists.')

        if not purchase_request.property_id.propertyholidayrule:
            raise Exception('PropertyHolidayRule does not exists.')

        self.check_overlapping_condition(
            property_id=data['property_id'], start_date=data['start_date'], end_date=data['end_date'],
            user_auth_id=data['user_auth_id'], booking_id=data.get('booking_id'),
            family_member=data.get('family_member')
        )

        return data

    def get_check_with_admin_permission(self, user_auth_id, family_member):
        f, family_member_data = None, None
        if family_member:
            family_member_user = User.objects.filter(
                co_owner=user_auth_id, user_auth=family_member
            ).first()
            if family_member_user:
                actions = family_member_user.role_group.action
                actions_list = json.loads(actions)
                for action in actions_list:
                    if action.get("Action") == "booking with super admin approval" and action.get("action_no") == 3:
                        f = True
                    elif action.get("Action") == "booking without super admin approval" and action.get(
                            "action_no") == 4:
                        f = False
                family_member_data = UserProfileDetailSerializer(family_member_user.user_auth).data

        return f, family_member_data

    def get_swap_booking_data(self, booking_id):
        if booking_id:
            obj_booking_swap = Booking.objects.filter(id=booking_id).first()
            if obj_booking_swap:
                return BookingGetSerializer(obj_booking_swap).data
        return None

    def check_overlapping_condition(self, property_id, start_date, end_date, user_auth_id, booking_id, family_member):
        # Booking already exists or not for given date
        overlapping_bookings = Booking.objects.filter(
            Q(property_id=property_id) & (
                    Q(start_date__lte=end_date, end_date__gte=start_date) |
                    Q(start_date__gte=start_date, end_date__lte=end_date) |
                    Q(start_date__lte=start_date, end_date__gte=end_date)
            )
        ).exclude(booking_status__in=[0, 4])

        # Booking already exists or not for given date - pending , approved, cancel request reject, Cancel Request
        # exclude bookings status - Rejected, Approved Cancel Request
        overlapping_bookings_other_user = overlapping_bookings.exclude(user_auth_id=user_auth_id)

        if overlapping_bookings.exists() and booking_id is None:
            raise Exception("Overlapping booking")
        elif not overlapping_bookings_other_user.exists() and booking_id is not None:
            raise Exception("Not Overlapping booking for swap booking")
        elif overlapping_bookings_other_user.exists() and booking_id is not None and family_member is not None:
            raise Exception("Family member not create swap booking")


class BookingCreateSerializer(serializers.Serializer):
    property_id = serializers.IntegerField()
    user_id = serializers.UUIDField()
    start_date = serializers.DateTimeField()
    end_date = serializers.DateTimeField()
    booking_id = serializers.IntegerField(required=False, allow_null=True)
    family_member = serializers.IntegerField(required=False, allow_null=True)
    lock_code = serializers.IntegerField(required=False, allow_null=True)


    def to_internal_value(self, data):
        new_data = data.copy()
        new_data['start_date'] = datetime.strptime(new_data['start_date'], '%d-%m-%Y').replace(hour=15, minute=0, second=0)
        new_data['end_date'] = datetime.strptime(new_data['end_date'], '%d-%m-%Y').replace(hour=11, minute=0, second=0)

        try:
            start_year = new_data['start_date'].year
            end_year = new_data['end_date'].year
            new_data['is_same_year'] = start_year == end_year
        except Exception as e:
            new_data['is_same_year'] = False

        return super().to_internal_value(new_data)

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        booking_obj, serializers_booking = self.get_edit_booking_data(instance.get('booking_id'))
        with_admin_permission, family_member_user, profile, family_member_data = self.get_check_with_admin_permission(
            instance.get('user_id'), instance.get('family_member')
        )

        representation['booking_obj'] = booking_obj
        representation['serializers_booking'] = serializers_booking
        representation['with_admin_permission'] = with_admin_permission
        representation['family_member_user'] = family_member_user   #object
        representation['profile_obj'] = profile
        representation['family_member'] = family_member_data    #serializer

        try:
            start_year = datetime.strptime(representation['start_date'].split('T')[0], '%Y-%m-%d').year
            end_year = datetime.strptime(representation['end_date'].split('T')[0], '%Y-%m-%d').year
            representation['is_same_year'] = start_year == end_year
        except Exception as e:
            representation['is_same_year'] = False

        return representation

    def validate_property_id(self, value):
        if not Property.objects.filter(pk=value).exists():
            raise Exception('Invalid value for property_id')
        return value

    def validate_user_id(self, value):
        # Check if user exists in the accounts.User table
        from apps.accounts.models import User
        user = User.objects.filter(user_id=value).first()
        if not user:
            raise Exception('Invalid value for user_id')

        return value

    def validate_booking_id(self, value):
        if value:
            if not Booking.objects.filter(pk=value).exists():
                raise Exception('Invalid value for booking_id')
        return value

    def validate_family_member(self, value):
        if value:
            family_user = User.objects.filter(user_id=value).first()
            if not family_user:
                raise Exception('Invalid value for family_member')

            try:
                UserProfileDetail.objects.get(user=family_user)
            except UserProfileDetail.DoesNotExist:
                raise Exception('Family Member profile does not exist.')

            return value

    def validate(self, data):
        if data['start_date'].date() == data['end_date'].date():
            raise Exception('start-date & end-date should not be same')

        if data['start_date'] > data['end_date']:
            raise Exception('start-date should be less than end-date')

        purchase_request = PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id').filter(
            property_id=data['property_id'], user_id=data['user_id'], purchase_status=2, is_booking_allow=True,
            is_active_co_owner=True
        ).first()

        if not purchase_request:
            raise Exception('No approved property purchase lead found for this user and property')

        if not purchase_request.number_of_shares_approved:
            raise Exception('Number of shares approved is not define.')

        if not purchase_request.booking_rules:
            raise Exception('BookingRule does not exists.')

        if not purchase_request.property_id.propertyholidayrule:
            raise Exception('PropertyHolidayRule does not exists.')

        self.check_overlapping_condition(
            property_id=data['property_id'], start_date=data['start_date'], end_date=data['end_date'],
            user_auth_id=data['user_id'], booking_id=data.get('booking_id')
        )

        return data

    def get_edit_booking_data(self, booking_id):
        if booking_id:
            booking = Booking.objects.filter(id=booking_id).first()
            if booking :
                serializer = BookingGetSerializer(booking).data
                return booking, serializer

        return None, None

    def get_check_with_admin_permission(self, user_id, family_member):
        f, user_auth, profile, family_member_data = None, None, None, None
        if family_member:
            family_member_user = User.objects.filter(
                user_id=family_member
            ).first()
            if family_member_user:
                try:
                    actions = family_member_user.role_group.action
                    actions_list = json.loads(actions)
                    for action in actions_list:
                        if action.get("Action") == "booking with super admin approval" and action.get("action_no") == 3:
                            f = True
                        elif action.get("Action") == "booking without super admin approval" and action.get(
                                "action_no") == 4:
                            f = False
                except:
                    f = False

                user_auth = family_member_user
                try:
                    profile = UserProfileDetail.objects.get(user=family_member_user)
                except UserProfileDetail.DoesNotExist:
                    profile = None
                family_member_data = UserProfileDetailSerializer(family_member_user).data

        return f, user_auth, profile, family_member_data

    def check_overlapping_condition(self, property_id, start_date, end_date, user_auth_id, booking_id):
        # Booking already exists or not for given date
        overlapping_bookings = Booking.objects.filter(
            Q(property_id=property_id) & (
                    Q(start_date__lte=end_date, end_date__gte=start_date) |
                    Q(start_date__gte=start_date, end_date__lte=end_date) |
                    Q(start_date__lte=start_date, end_date__gte=end_date)
            )
        ).exclude(booking_status__in=[0, 4])

        overlapping_bookings_edit = Booking.objects.filter(
            Q(property_id=property_id, user=user_auth_id)
        ).filter(
            Q(start_date__lte=start_date,
              end_date__gte=end_date) |  # New booking completely encompasses the old booking
            Q(start_date__gte=start_date,
              end_date__lte=end_date) |  # Old booking completely encompasses the new booking
            Q(start_date__lte=start_date,
              end_date__gte=start_date) |  # Start date of new booking within old booking range
            Q(start_date__gte=start_date,
              start_date__lte=end_date) |  # Start date of old booking within new booking range
            Q(end_date__date=start_date.date()) |  # End date of new booking matches start date of old booking
            Q(start_date__date=end_date.date())  # Start date of new booking matches end date of old booking
        ).exclude(
            booking_status__in=[0, 3, 4]
        )

        if (booking_id and overlapping_bookings_edit.exists()) or (
                not booking_id and not overlapping_bookings.exists()):
            pass
        else:
            raise Exception("Bookings already associated with another booking")


class BookingEditSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    new_booking_start_date = serializers.DateTimeField()
    new_booking_last_date = serializers.DateTimeField()

    def to_internal_value(self, data):
        new_data = data.copy()
        # Localize and add the specific times
        new_data['new_booking_start_date'] = pytz.utc.localize(datetime.strptime(new_data['new_booking_start_date'], '%d-%m-%Y')).replace(hour=15, minute=0, second=0)
        new_data['new_booking_last_date'] = pytz.utc.localize(datetime.strptime(new_data['new_booking_last_date'], '%d-%m-%Y')).replace(hour=11, minute=0, second=0)

        try:
            start_year = new_data['new_booking_start_date'].year
            end_year = new_data['new_booking_last_date'].year
            new_data['is_same_year'] = start_year == end_year
        except Exception as e:
            new_data['is_same_year'] = False

        return super().to_internal_value(new_data)

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            start_year = datetime.strptime(representation['new_booking_start_date'].split('T')[0], '%Y-%m-%d').year
            end_year = datetime.strptime(representation['new_booking_last_date'].split('T')[0], '%Y-%m-%d').year
            representation['is_same_year'] = start_year == end_year
        except Exception as e:
            representation['is_same_year'] = False

        return representation

    def validate_booking_id(self, value):
        if not Booking.objects.filter(pk=value).exists():
            raise Exception('Invalid value for booking_id')
        return value

    def validate(self, data):

        if data['new_booking_start_date'].date() == data['new_booking_last_date'].date():
            raise Exception('start-date & end-date should not be same')

        if data['new_booking_start_date'] > data['new_booking_last_date']:
            raise Exception('start-date should be less than end-date')

        booking = Booking.objects.select_related('property_id', 'user').get(id=data['booking_id'])

        if not booking.property_id:
            raise Exception('Property does not exits.')

        if not booking.user:
            raise Exception('User does not exits.')

        purchase_request = (PropertyPurchaseLead.objects.select_related('booking_rules', 'property_id')
                .filter(property_id=booking.property_id, user_id=booking.user.user_id,
                purchase_status=2, is_booking_allow=True, is_active_co_owner=True).first())
        
        if not purchase_request:
            raise Exception('No approved property purchase lead found for this user and property')

        if not purchase_request.number_of_shares_approved:
            raise Exception('Number of shares approved is not define.')

        if not purchase_request.booking_rules:
            raise Exception('BookingRule does not exists.')

        if not purchase_request.property_id.propertyholidayrule:
            raise Exception('PropertyHolidayRule does not exists.')

        self.check_overlapping_condition(
            property_id= booking.property_id, user_auth_id=booking.user_auth_id ,
            start_date=data['new_booking_start_date'], end_date=data['new_booking_last_date'],
            old_start_date = booking.start_date, old_end_date = booking.end_date
        )

        return data


    def check_overlapping_condition(self, property_id, user_auth_id, start_date, end_date, old_start_date, old_end_date):

        # Booking already exists or not for given date - pending , approved, cancel request reject , cancel request
        overlapping_bookings = Booking.objects.filter(
            Q(property_id=property_id) & (
                    Q(start_date__lte=end_date, end_date__gte=start_date) |
                    Q(start_date__gte=start_date, end_date__lte=end_date) |
                    Q(start_date__lte=start_date, end_date__gte=end_date)
            )
        ).exclude(user_auth_id=user_auth_id).exclude(booking_status__in=[0, 4])

        if overlapping_bookings.exists():
            raise Exception ("You can't edit these booking because already booked that dates another user.")

        # day overlapping condition
        if (start_date.date() <= old_start_date.date() and old_end_date.date() <= end_date.date()) or (
                old_start_date.date() <= start_date.date() and end_date.date() <= old_end_date.date()) or (
                start_date.date() <= old_start_date.date() <= end_date.date()) or (
                old_start_date.date() <= start_date.date() <= old_end_date.date()) or (
                end_date.date() == old_start_date.date()) or (start_date.date() == old_end_date.date()):
            pass
        else:
            raise Exception ("Days not overlapping")

        overlapping_bookings_edit = Booking.objects.filter(
                Q(property_id=property_id, user_auth_id=user_auth_id)
            ).filter(
                Q(start_date__lte=old_start_date,
                  end_date__gte=old_end_date) |  # New booking completely encompasses the old booking
                Q(start_date__gte=old_start_date,
                  end_date__lte=old_end_date) |  # Old booking completely encompasses the new booking
                Q(start_date__lte=old_start_date,
                  end_date__gte=old_start_date) |  # Start date of new booking within old booking range
                Q(start_date__gte=old_start_date,
                  start_date__lte=old_end_date) |  # Start date of old booking within new booking range
                Q(end_date__date=old_start_date.date()) |  # End date of new booking matches start date of old booking
                Q(start_date__date=old_end_date.date())  # Start date of new booking matches end date of old booking
            ).exclude(
                booking_status__in=[0, 3, 4]
            )

        if not overlapping_bookings_edit.exists():
            raise Exception ("Apologies, we are unable to proceed with this booking. This issue may arise if you have exceeded your allocated booking quota or if your last Start Night booking has not been completed. For more information, please contact the partment community.")


