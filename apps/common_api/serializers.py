import json
from datetime import timedelta, date

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from apps.booking.booking_model import Booking
from apps.booking.models import BookingRule, QuotaManagement, HolidayPlan
from apps.forex.models import DailyExchangeRate, ForexRate
from apps.forex.serializers import ForexRateSerializer
from apps.marketplace.models import ResaleProperty
from apps.master.models import Country, City, State, Specification
from apps.master.serializers import CountrySerializers, StateSerializers, CitySerializers
from apps.properties.models import (
    Property, BidNow, PropertyShare, PropertyPricing, PropertyAmenity,
    PropertySpecification, PropertyFloorImage, PropertyOtherImage, PropertyRibbon, PropertyPurchaseLead, WishList,
    PropertyManager, PropertyHolidayRule, UserQuota, MaintenanceDays
)
from apps.properties.serializers import (
    PropertyShareSerializers, PropertyPricingGetSerializers,
    PropertyAmenitySerializer, PropertySpecificationSerializer, PropertyFloorImageDetailsSerializer,
    PropertyGetImageSerializers, PropertyOtherImageSerializers, PropertyRibbonSerializers, HolidayPlanSerializer,
    PropertyPurchaseLeadSerializer, PropertyCustomSerializer, PropertyAllSerializers, UserQuotaSerializer,
    MaintainainceDaysSerializer, WishListWriteSerializer
)
from apps.swap_booking.models import SwapBooking
from apps.swap_booking.serializer import SwapBookingViewSerializers
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer


class PropertyMainImageSerializers(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = ['id', 'main_image']


class BookingRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingRule
        fields = '__all__'


class QuotaManagementSerializer(serializers.ModelSerializer):
    season_name = serializers.CharField(read_only=True, source="season.season_name")

    class Meta:
        model = QuotaManagement
        fields = '__all__'


class BidNowSerializer(serializers.ModelSerializer):
    country_data = serializers.SerializerMethodField()

    class Meta:
        model = BidNow
        fields = "__all__"

    def get_country_data(self, obj):
        try:
            country = Country.objects.get(id=obj.country_id.id)
            country_data = CountrySerializers(country).data
            return country_data
        except Country.DoesNotExist:
            return None


class AllPropertySerializers(serializers.ModelSerializer):
    property_share = serializers.SerializerMethodField()
    price_in_target_currency = serializers.SerializerMethodField()
    property_amenity = serializers.SerializerMethodField()
    property_specifiaction = serializers.SerializerMethodField()
    property_pricing = serializers.SerializerMethodField()
    property_floor_image = serializers.SerializerMethodField()
    property_ribbon = serializers.SerializerMethodField()
    property_holiday_rule = serializers.SerializerMethodField()
    property_purchase_lead = serializers.SerializerMethodField()
    property_otherimage = serializers.SerializerMethodField()
    property_country = serializers.SerializerMethodField()
    property_state = serializers.SerializerMethodField()
    property_city = serializers.SerializerMethodField()
    bedroomcount = serializers.SerializerMethodField()
    bedroomicon = serializers.SerializerMethodField()
    bathroomcount = serializers.SerializerMethodField()
    bathroomicon = serializers.SerializerMethodField()
    wishlist_status = serializers.SerializerMethodField()
    bidnow_data = serializers.SerializerMethodField()
    resale_property_status = serializers.SerializerMethodField()
    base_currency = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = "__all__"

    def get_property_share(self, obj):
        try:
            property_share = PropertyShare.objects.get(property_id=obj.id)
            property_share_data = PropertyShareSerializers(property_share).data
            return property_share_data
        except PropertyShare.DoesNotExist:
            return None

    def get_price_in_target_currency(self, obj):
        try:
            target_currency = self.context.get('target_currency_country_id')
            propertyshareobj = PropertyShare.objects.get(property_id=obj.id)
            target_currency_country = Country.objects.get(id=target_currency)
            base_currency = PropertyPricing.objects.filter(property_id=obj.id, base_currency=True).first()
            property_price_obj = PropertyPricing.objects.filter(property_id=obj.id).first()

            obj_resaleproperty = ResaleProperty.objects.filter(property_id=obj.id, resale_request_status=2,
                                                               owner_action=2, is_sold_share=False)
            if obj_resaleproperty.exists():
                min_resale_property = obj_resaleproperty.order_by('user_amount').first()
                if target_currency_country.id == obj.country_id.id:
                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': min_resale_property.user_amount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id
                    }
                    return context
                elif base_currency:
                    dailyexchangerateobj = DailyExchangeRate.objects.get(
                        base_currency=base_currency.country_id.currency)
                    conversion_rates = dailyexchangerateobj.conversion_rates
                    eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
                    exchangeamount = round(float(base_currency.per_share_amount) * eur_conversion_rate, 2)

                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': exchangeamount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id
                    }
                    return context
                else:
                    dailyexchangerateobj = DailyExchangeRate.objects.get(
                        base_currency=property_price_obj.country_id.currency)
                    conversion_rates = dailyexchangerateobj.conversion_rates
                    eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
                    exchangeamount = round(float(property_price_obj.per_share_amount) * eur_conversion_rate, 2)

                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': exchangeamount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id
                    }
                    return context

            else:
                price_in_target_currency = obj.calculate_price_in_currency(target_currency)
                return price_in_target_currency

        except Exception as e:
            return str(e)

    def get_property_pricing(self, obj):
        property_pricings = PropertyPricing.objects.filter(property_id=obj.id)
        property_pricings_data = PropertyPricingGetSerializers(property_pricings, many=True).data
        return property_pricings_data

    def get_property_amenity(self, obj):
        property_amenities = PropertyAmenity.objects.filter(property=obj.id)
        property_amenities_data = PropertyAmenitySerializer(property_amenities, many=True).data
        return property_amenities_data

    def get_property_specifiaction(self, obj):
        property_specifications = PropertySpecification.objects.filter(property_id=obj.id)
        property_specifications_data = PropertySpecificationSerializer(property_specifications, many=True).data
        return property_specifications_data

    def get_property_floor_image(self, obj):
        property_floor_images = PropertyFloorImage.objects.filter(property_id=obj.id)
        property_floor_images_data = PropertyFloorImageDetailsSerializer(property_floor_images, many=True).data
        return property_floor_images_data

    def get_property_otherimage(self, obj):
        other_image = PropertyOtherImage.objects.filter(property_id=obj.id)
        serializer_main_image = PropertyGetImageSerializers(obj)
        serializer_other_image = PropertyOtherImageSerializers(other_image, many=True)
        serializer_other_image_list = serializer_other_image.data
        serializer_other_image_list.append(serializer_main_image.data)
        return serializer_other_image_list

    def get_property_ribbon(self, obj):
        property_ribbons = PropertyRibbon.objects.filter(property_id=obj.id)
        property_ribbons_data = PropertyRibbonSerializers(property_ribbons, many=True).data
        return property_ribbons_data

    def get_property_holiday_rule(self, obj):
        holiday_plans_data = None
        try:
            holiday_plans = HolidayPlan.objects.filter(city_id=obj.city_id)
            if holiday_plans.exists():
                holiday_plans_data = HolidayPlanSerializer(holiday_plans, many=True).data
                return holiday_plans_data
        except HolidayPlan.DoesNotExist:
            pass
        return holiday_plans_data

    def get_property_purchase_lead(self, obj):
        property_purchase_leads = PropertyPurchaseLead.objects.filter(property_id=obj.id)
        property_purchase_leads_data = PropertyPurchaseLeadSerializer(property_purchase_leads, many=True).data
        return property_purchase_leads_data

    def get_property_country(self, obj):
        try:
            city = City.objects.get(id=obj.city_id.id)
            country = Country.objects.get(id=city.country_id.id)
            country_data = CountrySerializers(country).data
            return country_data
        except Country.DoesNotExist:
            return None

    def get_property_state(self, obj):
        try:
            city = City.objects.get(id=obj.city_id.id)
            if city.state_id is None:
                state_data = {}
            else:
                state = State.objects.get(id=city.state_id.id)
                state_data = StateSerializers(state).data
            return state_data
        except State.DoesNotExist:
            return None

    def get_property_city(self, obj):
        try:
            city = City.objects.get(id=obj.city_id.id)
            city_data = CitySerializers(city).data
            return city_data
        except City.DoesNotExist:
            return None

    def get_bedroomcount(self, obj):
        specification_bedroom = Specification.objects.filter(specification_name="Bedroom").first()
        if specification_bedroom:
            property_specification = PropertySpecification.objects.filter(
                property_id=obj.id, specification_id=specification_bedroom
            ).first()
            if property_specification:
                bathroom_count = property_specification.quantity
            else:
                bathroom_count = 0
        else:
            bathroom_count = 0
        return bathroom_count

    def get_bedroomicon(self, obj):
        return f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bedroom']}"

    def get_bathroomcount(self, obj):
        specification_bathroom = Specification.objects.filter(specification_name="Bathroom").first()
        if specification_bathroom:
            property_specification = PropertySpecification.objects.filter(
                property_id=obj.id, specification_id=specification_bathroom
            ).first()

            if property_specification:
                bathroom_count = property_specification.quantity
            else:
                bathroom_count = 0
        else:
            bathroom_count = 0
        return bathroom_count

    def get_bathroomicon(self, obj):
        return f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bathroom']}"

    def get_wishlist_status(self, obj):
        user_id = self.context.get('user_id')
        if user_id:
            f = True if WishList.objects.filter(property_id=obj.id, user_id=user_id).first() else False
            return f
        else:
            return None

    def get_bidnow_data(self, obj):
        try:
            user_id = self.context.get('user_id')
            bid_now = BidNow.objects.get(property_id=obj.id, user_id=user_id)
            return BidNowSerializer(bid_now).data
        except Exception as e:
            return None

    def get_resale_property_status(self, obj):
        obj_resaleproperty = ResaleProperty.objects.filter(
            property_id=obj.id, resale_request_status=2, owner_action=2, is_sold_share=False
        )
        return obj_resaleproperty.exists()

    def get_base_currency(self, obj):
        property_pricing = PropertyPricing.objects.filter(property_id=obj.id, base_currency=True).first()
        if property_pricing :
            property_pricing_data = PropertyPricingGetSerializers(property_pricing).data
        else:
            property_pricing_data = None
        return property_pricing_data

class BookingSerializers(serializers.ModelSerializer):
    family_member_name = serializers.SerializerMethodField()
    co_owner_name = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = ['id', 'start_date', 'end_date', 'booking_id', 'family_member_name', 'co_owner_name']

    def get_family_member_name(self, obj):
        if obj.family_member is not None:
            profile_family_member = UserProfileDetail.objects.filter(user=obj.family_member.id).first()
            if profile_family_member:
                return profile_family_member.first_name
        return None

    def get_co_owner_name(self, obj):
        if obj.user is not None:
            profile_co_owner = UserProfileDetail.objects.filter(user=obj.user).first()
            if profile_co_owner:
                return profile_co_owner.first_name
        return None


class PropertyPurchaseLeadApprovedSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="property_id.city_id.country_id.name")
    user_email = serializers.EmailField(read_only=True, source="user.primary_email")
    property_details = serializers.SerializerMethodField()
    user_details = serializers.SerializerMethodField()
    maintenance_days = serializers.SerializerMethodField()
    holiday_plan = serializers.SerializerMethodField()
    user_quotas = serializers.SerializerMethodField()
    allocated_star_nights = serializers.SerializerMethodField()
    other_bookings = serializers.SerializerMethodField()
    self_bookings = serializers.SerializerMethodField()
    booking_rule = serializers.SerializerMethodField()
    resale_status = serializers.SerializerMethodField()
    custom_holidays = serializers.SerializerMethodField()
    swap_booking = serializers.SerializerMethodField()
    user_permissions = serializers.SerializerMethodField()
    family_memberuser = serializers.SerializerMethodField()
    bookings_details = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = ['id', 'property_id', 'user', 'number_of_shares', 'is_fully_interested', 'requested_date',
                  'schedule_call', 'purchase_status', 'number_of_shares_approved', 'allocated_star_nights_ids',
                  'closing_date', 'closing_price', 'description', 'is_active_co_owner', 'is_booking_allow',
                  'property_details', 'user_details', 'maintenance_days', 'holiday_plan', 'user_quotas',
                  'allocated_star_nights', 'other_bookings', 'self_bookings', 'booking_rule', 'country_name',
                  'resale_status', 'custom_holidays', 'user_email', 'swap_booking', 'user_permissions',
                  'family_memberuser', 'bookings_details']

    def get_property_details(self, obj):
        property = Property.objects.get(id=obj.property_id.id)
        property_data = PropertyCustomSerializer(property).data
        return property_data

    def get_user_details(self, obj):
        profile_data = None
        try:
            profile = UserProfileDetail.objects.get(user=obj.user)
            profile_data = UserProfileDetailSerializer(profile).data
        except:
            pass
        return profile_data

    def get_maintenance_days(self, obj):
        maintenance_days = MaintenanceDays.objects.filter(property_id=obj.property_id.id)
        maintenance_days_data = MaintainainceDaysSerializer(maintenance_days, many=True).data
        return maintenance_days_data

    def get_holiday_plan(self, obj):
        try:
            property_holiday_rule = PropertyHolidayRule.objects.get(property_id=obj.property_id)
            holiday_plans = HolidayPlan.objects.filter(
                city_id=property_holiday_rule.city_id
            ).exclude(is_start_night=True).exclude(is_holiday=True)
            holiday_plans_data = HolidayPlanSerializer(holiday_plans, many=True).data
            return holiday_plans_data
        except PropertyHolidayRule.DoesNotExist:
            return []

    def get_user_quotas(self, obj):
        obj_user_quota = UserQuota.objects.filter(propertypurchaselead_id=obj.id)
        obj_user_quota = obj_user_quota.order_by('season_id__position')

        serializers_user_quota = UserQuotaSerializer(obj_user_quota, many=True).data
        return serializers_user_quota

    def get_allocated_star_nights(self, obj):
        serializers_allocated_star_nights_ids_data = HolidayPlanSerializer(
            obj.allocated_star_nights_ids.all(), many=True
        ).data
        return serializers_allocated_star_nights_ids_data

    def get_other_bookings(self, obj):
        bookings = Booking.objects.filter(
            property_id=obj.property_id.id
        ).exclude(user=obj.user).exclude(booking_status=0).exclude(booking_status=4)
        bookings_data = BookingSerializers(bookings, many=True).data
        return bookings_data

    def get_self_bookings(self, obj):
        bookings = Booking.objects.filter(
            property_id=obj.property_id.id, user=obj.user
        ).exclude(booking_status=0).exclude(booking_status=4)
        bookings_data = BookingSerializers(bookings, many=True).data
        return bookings_data

    def get_booking_rule(self, obj):
        try:
            property = Property.objects.get(id=obj.property_id.id)
            booking_rule = BookingRule.objects.get(city_id=property.city_id)
            booking_rule_data = BookingRuleSerializer(booking_rule).data
            return booking_rule_data
        except BookingRule.DoesNotExist:
            return []

    def get_resale_status(self, obj):
        try:
            property_purchase_lead = PropertyPurchaseLead.objects.get(id=obj.id)
            purchase_date = property_purchase_lead.closing_date
            if isinstance(purchase_date, date):
                time_difference = timezone.now().date() - purchase_date
                return time_difference >= timedelta(days=365)
        except PropertyPurchaseLead.DoesNotExist:
            return False

    def get_custom_holidays(self, obj):
        try:
            property_holiday_rule = PropertyHolidayRule.objects.get(property_id=obj.property_id)
            holiday_plans = HolidayPlan.objects.filter(city_id=property_holiday_rule.city_id, is_holiday=True)
            holiday_plans_data = HolidayPlanSerializer(holiday_plans, many=True).data
            return holiday_plans_data
        except PropertyHolidayRule.DoesNotExist:
            return []

    def get_swap_booking(self, obj):
        swapbooking_id = self.context.get('swapbooking_id')
        swap_booking_data = None
        if swapbooking_id is not None:
            try:
                swap_booking = SwapBooking.objects.get(id=swapbooking_id)
                swap_booking_data = SwapBookingViewSerializers(swap_booking).data
            except SwapBooking.DoesNotExist:
                pass
        return swap_booking_data

    def get_family_member_data(self, obj):
        """Get family member relationship data using new relationships system"""
        user_id = self.context.get('user_id')
        if user_id is None:
            return None
            
        try:
            from apps.relationships.models import Relationship
            user = User.objects.get(id=user_id)
            
            # Find family relationship where this user is the target and obj owner is initiator
            relationship = Relationship.objects.filter(
                initiator__user_id=obj.user_auth_id.id,
                target=user,
                relationship_type='FAMILY',
                status='ACCEPTED'
            ).first()
            
            if relationship:
                return {
                    'id': str(relationship.id),
                    'relationship_type': relationship.relationship_type,
                    'status': relationship.status,
                    'permissions': relationship.permissions,
                    'created_at': relationship.created_at
                }
        except Exception:
            pass
        return None

    def get_user_permissions(self, obj):
        """Get user permissions from family relationship"""
        user_id = self.context.get('user_id')
        if user_id is None:
            return None
            
        try:
            from apps.relationships.models import Relationship
            user = User.objects.get(id=user_id)
            
            # Find family relationship to get permissions
            relationship = Relationship.objects.filter(
                initiator__user_id=obj.user_auth_id.id,
                target=user,
                relationship_type='FAMILY',
                status='ACCEPTED'
            ).first()
            
            if relationship:
                return {
                    'permissions': relationship.permissions,
                    'relationship_id': str(relationship.id)
                }
        except Exception:
            pass
        return None

    def get_bookings_details(self, obj):
        serializers_booking = []
        user_id = self.context.get('user_id')
        if user_id is not None:
            try:
                user_id = self.context.get('user_id')
                user_auth = User.objects.get(id=user_id)
                
                # Get permissions from relationship
                from apps.relationships.models import Relationship
                relationship = Relationship.objects.filter(
                    initiator__user_id=obj.user_auth_id.id,
                    target=user_auth,
                    relationship_type='FAMILY',
                    status='ACCEPTED'
                ).first()
                
                obj_booking = []
                all_bookings = []
                
                # Check if user has booking view permissions
                if relationship and relationship.permissions.get('bookings.view', False):
                    all_bookings = Booking.objects.filter(
                        property_id=obj.property_id.id, 
                        user_auth_id=obj.user_auth_id.id
                    ).exclude(booking_status=0).exclude(booking_status=4)
                    
                    for item in all_bookings:
                        obj_booking.append(item)
                    
                    serializers_booking = BookingSerializers(obj_booking, many=True).data
            except Exception as e:
                pass
        else:
            bookings = Booking.objects.filter(
                property_id=obj.property_id.id, user=obj.user
            ).exclude(booking_status=0).exclude(booking_status=4)
            serializers_booking = BookingSerializers(bookings, many=True).data
        
        return serializers_booking


class CountryGetSerializers(serializers.ModelSerializer):
    forexrate_exchange_rate = serializers.SerializerMethodField()

    class Meta:
        model = Country
        fields = "__all__"

    def get_forexrate_exchange_rate(self, obj):
        forex_rates = ForexRate.objects.filter(base_currency=obj.id)
        forex_rates_data = ForexRateSerializer(forex_rates, many=True).data
        return forex_rates_data


class PropertyDetailsBookingSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="city_id.country_id.name")
    state_name = serializers.CharField(read_only=True, source="city_id.state_id.state_name")
    city = serializers.CharField(read_only=True, source="city_id.city_name")
    property_type = serializers.CharField(read_only=True, source="property_type_id.name")
    property_specification = serializers.SerializerMethodField()
    property_ribbons = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = "__all__"

    def get_property_specification(self, obj):
        property_specifications = PropertySpecification.objects.filter(property_id=obj.id)
        property_specifications_data = PropertySpecificationSerializer(property_specifications, many=True).data
        return property_specifications_data

    def get_property_ribbons(self, obj):
        property_ribbons = PropertyRibbon.objects.filter(property_id=obj.id)
        property_ribbons_data = PropertyRibbonSerializers(property_ribbons, many=True).data
        return property_ribbons_data


class PropertyManagerSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyManager
        fields = "__all__"


class BookingGetSerializer(serializers.ModelSerializer):
    property_details = serializers.SerializerMethodField()
    property_ribbons = serializers.SerializerMethodField()
    property_manager = serializers.SerializerMethodField()
    property_specification = serializers.SerializerMethodField()
    family_member_data = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = "__all__"

    def get_property_details(self, obj):
        property = Property.objects.get(id=obj.property_id.id)
        property_data = PropertyAllSerializers(property).data
        return property_data

    def get_property_ribbons(self, obj):
        property_ribbons = PropertyRibbon.objects.filter(property_id=obj.property_id.id)
        property_ribbons_data = PropertyRibbonSerializers(property_ribbons, many=True).data
        return property_ribbons_data

    def get_property_manager(self, obj):
        property_managers = PropertyManager.objects.filter(property_id=obj.property_id.id)
        property_managers_data = PropertyManagerSerializer(property_managers, many=True).data
        return property_managers_data

    def get_property_specification(self, obj):
        property_specifications = PropertySpecification.objects.filter(property_id=obj.property_id.id)
        property_specifications_data = PropertySpecificationSerializer(property_specifications, many=True).data
        return property_specifications_data

    def get_family_member_data(self, obj):
        if obj.family_member is not None:
            profile_table = UserProfileDetail.objects.get(user=obj.family_member.id)
            profile_table_data = UserProfileDetailSerializer(profile_table).data
            return profile_table_data
        return None

