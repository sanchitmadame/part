from rest_framework import serializers

from apps.booking.models import HolidayPlan, BookingRule
from apps.forex.models import DailyExchangeRate
from apps.marketplace.models import ResaleProperty
from apps.master.models import Country, City, State
from apps.master.serializers import CountrySerializers
from apps.properties.models import (
    PropertyShare, PropertyPricing, PropertyType, Property, PropertyOtherImage, PropertyFloorImage, PropertyAmenity,
    PropertySpecification, PropertyRealImage, PropertyRibbon, PropertyHolidayRule, UserPropertyAgreement,
    PropertyPurchaseLead, UserQuota, MaintenanceDays, PropertyQuoterlySharePricing, PropertyManager, WishList, BidNow
)
from apps.profiles.models import UserProfileDetail
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.accounts.models import User


class PropertyShareSerializers(serializers.ModelSerializer):
    class Meta:
        model = PropertyShare
        fields = ['property_id', 'total_share', 'sold_share', 'available_share', 'original_sold_share',
                  'original_available_share']


class PropertyPricingSerializers(serializers.ModelSerializer):
    currency = serializers.CharField(read_only=True, source="country_id.currency")

    class Meta:
        model = PropertyPricing
        fields = "__all__"

    @staticmethod
    def is_valid_creation(property_id, country_id, base_currency=None):
        if base_currency is not None:
            property_pricing = PropertyPricing.objects.filter(property_id=property_id, base_currency=True).exists()
            if property_pricing and base_currency:
                raise Exception('Base Currency already exists for this property.')

        if PropertyPricing.objects.filter(property_id=property_id, country_id=country_id).exists():
            raise Exception('Property Pricing already exists for this country.')

    @staticmethod
    def is_valid_updation(property_id, base_currency=None):
        if base_currency is not None:
            property_pricing = PropertyPricing.objects.filter(property_id=property_id, base_currency=True).exists()
            if property_pricing and base_currency:
                raise Exception('Base Currency already exists for this property.')


class PropertyTypeSerializers(serializers.ModelSerializer):
    class Meta:
        model = PropertyType
        fields = "__all__"

    def create(self, validated_data):
        if PropertyType.objects.filter(name=validated_data['name']).exists():
            raise Exception('PropertyType already exists.')
        return super().create(validated_data=validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('name'):
            if PropertyType.objects.filter(name=validated_data['name']).exclude(pk=instance.id).exists():
                raise Exception('PropertyType already exists.')

        return super().update(instance=instance, validated_data=validated_data)


class PropertyPricingGetSerializers(serializers.ModelSerializer):
    currency = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPricing
        fields = "__all__"

    def get_currency(self, obj):
        try:
            obj_country = Country.objects.get(id=obj.country_id.id)
            serializer_country = CountrySerializers(obj_country).data
            return serializer_country
        except PropertyShare.DoesNotExist:
            return None


class PropertySerializers(serializers.ModelSerializer):
    property_share = serializers.SerializerMethodField()
    property_pricing = serializers.SerializerMethodField()
    property_holiday_exits = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = ['id', 'title', 'is_allow_booking', 'is_property_status', 'is_show_share_price', 'is_property_archive',
                  'home_page_listing', 'home_page_listing_position', 'property_share', 'property_pricing',
                  'property_holiday_exits']

    def get_property_share(self, obj):
        try:
            obj_propertyshare = PropertyShare.objects.get(property_id=obj.id)
            serializer_propertyshare = PropertyShareSerializers(obj_propertyshare).data
            return serializer_propertyshare
        except PropertyShare.DoesNotExist:
            return None

    def get_property_pricing(self, obj):
        obj_propertypricing = PropertyPricing.objects.filter(property_id=obj.id)
        serializers_propertypricing = PropertyPricingGetSerializers(obj_propertypricing, many=True).data
        return serializers_propertypricing

    def get_property_holiday_exits(self, obj):
        try:
            obj_propertyholiday = PropertyHolidayRule.objects.get(property_id=obj.id)
            return True
        except:
            return False


class PropertyOtherImageSerializers(serializers.ModelSerializer):
    class Meta:
        model = PropertyOtherImage
        fields = ['id', 'image', 'is_visible_slider']


class PropertyFloorImageSerializers(serializers.ModelSerializer):
    class Meta:
        model = PropertyFloorImage
        fields = ['id', 'floor_image']


class PropertyAmenitySerializer(serializers.ModelSerializer):
    name = serializers.CharField(read_only=True, source="amenities.name")
    amenities_input_type = serializers.CharField(read_only=True, source="amenities.amenities_input_type")
    amenities_features = serializers.CharField(read_only=True, source="amenities.is_features")
    amenities_icon = serializers.FileField(read_only=True, source="amenities.icon")

    class Meta:
        model = PropertyAmenity
        fields = '__all__'


class PropertySpecificationSerializer(serializers.ModelSerializer):
    specification_name = serializers.CharField(read_only=True, source="specification_id.specification_name")
    specification_input_type = serializers.CharField(read_only=True, source="specification_id.specification_input_type")
    specification_icon = serializers.FileField(read_only=True, source="specification_id.icon")
    specification_features = serializers.CharField(read_only=True, source="specification_id.is_features")

    class Meta:
        model = PropertySpecification
        fields = '__all__'


class PropertyGetSerializers(serializers.ModelSerializer):
    property_share = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = ['id', 'title', 'property_share']

    def get_property_share(self, obj):
        obj_propertyshare = PropertyShare.objects.get(property_id=obj.id)
        return obj_propertyshare.total_share


class PropertyAllSerializers(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="city_id.country_id.name")
    state_name = serializers.CharField(read_only=True, source="city_id.state_id.state_name")
    city = serializers.CharField(read_only=True, source="city_id.city_name")

    class Meta:
        model = Property
        fields = '__all__'


class PropertyGetImageSerializers(serializers.ModelSerializer):
    main_image = serializers.FileField(read_only=True)

    class Meta:
        model = Property
        fields = ['main_image']


class PropertyOtherImageDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyOtherImage
        fields = '__all__'


class PropertyFloorImageDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyFloorImage
        fields = '__all__'


class PropertyRealImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyRealImage
        fields = '__all__'


class PropertyShareDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyShare
        fields = '__all__'


class PropertyShareWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyShare
        fields = '__all__'


class AllPropertyDetailsSerializer(serializers.ModelSerializer):
    property_type = serializers.CharField(read_only=True, source="property_type_id.name")
    price_in_target_currency = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = '__all__'

    def get_price_in_target_currency(self, obj):
        try:
            target_currency = self.context.get('target_currency_country_id')
            propertyshareobj = PropertyShare.objects.get(property_id=obj.id)
            target_currency_country = Country.objects.get(id=target_currency)
            base_currency = PropertyPricing.objects.filter(property_id=obj.id, base_currency=True).first()
            property_price_obj = PropertyPricing.objects.filter(property_id=obj.id).first()

            obj_resaleproperty = ResaleProperty.objects.filter(property_id=obj.id, resale_request_status=2,
                                                               owner_action=2)
            if obj_resaleproperty.exists():
                min_resale_property = obj_resaleproperty.order_by('user_amount').first()
                if target_currency_country.id == obj.country_id.id:
                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': min_resale_property.user_amount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id,
                        'maintenance_fee': property_price_obj.maintenance_fee,
                        'platform_fee': property_price_obj.platform_fee,
                        'monthly_subscription_fee': property_price_obj.monthly_subscription_fee,
                    }
                    return context
                elif base_currency:
                    dailyexchangerateobj = DailyExchangeRate.objects.get(
                        base_currency=base_currency.country_id.currency)
                    conversion_rates = dailyexchangerateobj.conversion_rates
                    eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
                    exchangeamount = round(float(base_currency.per_share_amount) * eur_conversion_rate, 2)

                    maintenance_fee = round(float(property_price_obj.maintenance_fee) * eur_conversion_rate, 2)
                    platform_fee = round(float(property_price_obj.platform_fee) * eur_conversion_rate, 2)
                    monthly_subscription_fee = round(
                        float(property_price_obj.monthly_subscription_fee) * eur_conversion_rate, 2)

                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': exchangeamount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id,
                        'maintenance_fee': maintenance_fee,
                        'platform_fee': platform_fee,
                        'monthly_subscription_fee': monthly_subscription_fee,
                    }
                    return context
                else:
                    dailyexchangerateobj = DailyExchangeRate.objects.get(
                        base_currency=property_price_obj.country_id.currency)
                    conversion_rates = dailyexchangerateobj.conversion_rates
                    eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
                    exchangeamount = round(float(property_price_obj.per_share_amount) * eur_conversion_rate, 2)

                    maintenance_fee = round(float(property_price_obj.maintenance_fee) * eur_conversion_rate, 2)
                    platform_fee = round(float(property_price_obj.platform_fee) * eur_conversion_rate, 2)
                    monthly_subscription_fee = round(
                        float(property_price_obj.monthly_subscription_fee) * eur_conversion_rate, 2)

                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': exchangeamount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id,
                        'maintenance_fee': maintenance_fee,
                        'platform_fee': platform_fee,
                        'monthly_subscription_fee': monthly_subscription_fee,
                    }
                    return context

            else:
                price_in_target_currency = obj.calculate_price_in_currency_detail(target_currency)
                return price_in_target_currency

        except Exception as e:
            return None


class PropertyRibbonSerializers(serializers.ModelSerializer):
    class Meta:
        model = PropertyRibbon
        fields = '__all__'


class HolidayPlanSerializer(serializers.ModelSerializer):
    season_name = serializers.CharField(read_only=True, source="property_season_id.season_name")
    season_calender_colour_code = serializers.CharField(read_only=True,
                                                        source="property_season_id.calender_colour_code")
    season_icon = serializers.FileField(read_only=True, source="property_season_id.icon")

    class Meta:
        model = HolidayPlan
        fields = '__all__'


class HolidayRuleSerializers(serializers.ModelSerializer):
    holiday_plans = serializers.SerializerMethodField()

    class Meta:
        model = PropertyHolidayRule
        fields = '__all__'

    # def get_holiday_plans(self, instance):
    #     city_id = instance.city_id
    #     related_holiday_plans = HolidayPlan.objects.filter(city_id=city_id).exclude(is_start_night = True)
    #     serializer = HolidayPlanSerializer(related_holiday_plans, many=True)
    #     return serializer.data


class UserPropertyAgreementSerializers(serializers.ModelSerializer):
    class Meta:
        model = UserPropertyAgreement
        fields = '__all__'


class PropertyPurchaseLeadSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    email = serializers.CharField(read_only=True, source="user_auth_id.email")
    userproperty_agreement_file = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = '__all__'

    def get_userproperty_agreement_file(self, obj):
        obj_property_agreement = UserPropertyAgreement.objects.filter(property_id=obj.property_id.id,
                                                                      user_auth_id=obj.user_auth_id.id)
        serializers_property_agreement = UserPropertyAgreementSerializers(obj_property_agreement, many=True).data
        return serializers_property_agreement


class CityGetSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="country_id.name")
    state_name = serializers.CharField(read_only=True, source="state_id.state_name")

    class Meta:
        model = City
        fields = '__all__'


class BookingRuleViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingRule
        fields = '__all__'


class PropertyCustomSerializer(serializers.ModelSerializer):
    country_name = serializers.CharField(read_only=True, source="city_id.country_id.name")
    state_name = serializers.CharField(read_only=True, source="city_id.state_id.state_name")
    city = serializers.CharField(read_only=True, source="city_id.city_name")
    property_type = serializers.CharField(read_only=True, source="property_type_id.name")
    property_specification = serializers.SerializerMethodField()
    property_pricing = serializers.SerializerMethodField()
    property_share = serializers.SerializerMethodField()
    property_ribbons = serializers.SerializerMethodField()

    # holiday_rules = HolidayRuleSerializers()
    # floor_image = PropertyFloorImageDetailsSerializer()
    # main_image = PropertyGetImageSerializers()
    # booking_rule = BookingRuleViewSerializer()
    # ribbons =PropertyRibbonSerializers()

    class Meta:
        model = Property
        fields = "__all__"

    def get_property_specification(self, obj):
        obj_propertyspecification = PropertySpecification.objects.filter(property_id=obj.id)
        serializers_propertyspecification = PropertySpecificationSerializer(obj_propertyspecification, many=True).data
        return serializers_propertyspecification

    def get_property_pricing(self, obj):
        obj_propertypricing = PropertyPricing.objects.filter(property_id=obj.id)
        serializers_propertypricing = PropertyPricingSerializers(obj_propertypricing, many=True).data
        return serializers_propertypricing

    def get_property_ribbons(self, obj):
        obj_propertyribbon = PropertyRibbon.objects.filter(property_id=obj.id)
        serializers_propertyribbon = PropertyRibbonSerializers(obj_propertyribbon, many=True).data
        return serializers_propertyribbon

    def get_property_share(self, obj):
        try:
            obj_propertyshare = PropertyShare.objects.get(property_id=obj.id)
            serializer_propertyshare = PropertyShareSerializers(obj_propertyshare).data
            return serializer_propertyshare
        except PropertyShare.DoesNotExist:
            return None


class PropertyHomePageListingViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = "__all__"


class UserQuotaSerializer(serializers.ModelSerializer):
    season_name = serializers.CharField(read_only=True, source="season_id.season_name")
    calender_colour_code = serializers.CharField(read_only=True, source="season_id.calender_colour_code")
    icon = serializers.FileField(read_only=True, source="season_id.icon")

    class Meta:
        model = UserQuota
        fields = "__all__"


class PropertyPurchaseLeadApprovedSerializer(serializers.ModelSerializer):
    property_details = serializers.SerializerMethodField()
    holiday_plan = serializers.SerializerMethodField()
    user_quotas = serializers.SerializerMethodField()
    allocated_star_nights = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = "__all__"

    def get_property_details(self, obj):
        obj_property = Property.objects.get(id=obj.property_id.id)
        serializers_property = PropertyCustomSerializer(obj_property).data
        return serializers_property

    def get_holiday_plan(self, obj):
        obj_property = Property.objects.get(id=obj.property_id.id)
        property_holiday_rule = PropertyHolidayRule.objects.get(property_id=obj_property)
        city_id = property_holiday_rule.city_id
        holidayplan_obj = HolidayPlan.objects.filter(city_id=city_id).exclude(is_start_night=True)
        serializers_holiday_plan = HolidayPlanSerializer(holidayplan_obj, many=True).data
        return serializers_holiday_plan

    def get_user_quotas(self, obj):
        obj_user_quota = UserQuota.objects.filter(propertypurchaselead_id=obj.id)
        serializers_user_quota = UserQuotaSerializer(obj_user_quota, many=True).data
        return serializers_user_quota

    def get_allocated_star_nights(self, obj):
        serializers_allocated_star_nights_ids_data = HolidayPlanSerializer(
            obj.allocated_star_nights_ids.all(), many=True
        ).data
        return serializers_allocated_star_nights_ids_data


class ViewPropertyQuotaViewSerializer(serializers.ModelSerializer):
    user_quota = serializers.SerializerMethodField()

    class Meta:
        model = UserQuota
        fields = "__all__"

    def get_(self, obj):
        obj_user = obj.propertypurchaselead_id.user
        serializers_user = UserProfileDetailSerializer(obj_user.userprofiledetail).data
        return serializers_user


class MaintainainceDaysSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceDays
        fields = '__all__'


class PropertyQuoterlySharePricingSerializer(serializers.ModelSerializer):
    currency_id = serializers.CharField(read_only=True, source="currency_id.id")

    class Meta:
        model = PropertyQuoterlySharePricing
        fields = ['id', 'property_id', 'currency_id', 'year', 'quarter1_per_share_amount', 'quarter2_per_share_amount',
                  'quarter3_per_share_amount', 'quarter4_per_share_amount']


class PropertyQuoterlySharePricingWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyQuoterlySharePricing
        fields = '__all__'


class PropertyManagerSerializerWithProperty(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")

    class Meta:
        model = PropertyManager
        fields = "__all__"


class PropertyManagerWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyManager
        fields = "__all__"


class WishListSerializers(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    profile = serializers.SerializerMethodField()

    class Meta:
        model = WishList
        fields = "__all__"

    def get_profile(self, obj):
        try:
            profile_obj = UserProfileDetail.objects.get(user=obj.user)
            profile_serializer = UserProfileDetailSerializer(profile_obj)
            return profile_serializer.data
        except UserProfileDetail.DoesNotExist:
            return None


class WishListWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = WishList
        fields = "__all__"


class BidNowViewSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    user_email = serializers.EmailField(read_only=True, source="user_id.email")
    country_name = serializers.CharField(read_only=True, source="country_id.name")

    class Meta:
        model = BidNow
        fields = "__all__"


class BidNowWriteSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        try:
            prop = Property.objects.get(id=data.get("property_id"))
            prop_pricing = prop.propertypricing_set.filter(base_currency=True).first()
            data['country_id'] = prop_pricing.country_id.id if prop_pricing else prop.country_id.id
        except:
            data['country_id'] = None
        data = super().to_internal_value(data)
        return data

    class Meta:
        model = BidNow
        fields = "__all__"


class PropertyPurchaseLeadActiveCoownerSerializer(serializers.ModelSerializer):
    property_name = serializers.CharField(read_only=True, source="property_id.title")
    user_email = serializers.EmailField(read_only=True, source="user.primary_email")
    user_data = serializers.SerializerMethodField()
    user_quotas = serializers.SerializerMethodField()

    class Meta:
        model = PropertyPurchaseLead
        fields = "__all__"

    def get_user_quotas(self, obj):
        year = self.context.get('year')
        obj_user_quota = UserQuota.objects.filter(propertypurchaselead_id=obj.id, year=year)
        serializers_user_quota = UserQuotaSerializer(obj_user_quota, many=True).data
        return serializers_user_quota

    def get_user_data(self, obj):
        obj_profile_data = UserProfileDetail.objects.get(user=obj.user)
        serializers_profile = UserProfileDetailSerializer(obj_profile_data).data
        return serializers_profile


class PropertyCoOwnerSerializers(serializers.ModelSerializer):
    property_co_owner_count = serializers.SerializerMethodField()

    class Meta:
        model = Property
        fields = ['id', 'title', 'property_co_owner_count']

    def get_property_co_owner_count(self, obj):
        obj_property_purchase_lead = PropertyPurchaseLead.objects.filter(
            property_id=obj.id, purchase_status=2, is_active_co_owner=True
        )
        property_purchase_lead_count = obj_property_purchase_lead.count()
        return property_purchase_lead_count


class PropertyHolidayRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyHolidayRule
        fields = '__all__'


class PropertyPurchaseLeadWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyPurchaseLead
        fields = '__all__'

    def create(self, validated_data):
        prop_share = PropertyShare.objects.get(property_id=validated_data['property_id'])

        if prop_share.total_share == prop_share.original_sold_share:
            raise Exception("Property already sold")

        if int(validated_data['number_of_shares']) > prop_share.original_available_share:
            raise Exception(f" Only {prop_share.original_available_share} shares available for that property")

        if validated_data['is_fully_interested']:
            validated_data['number_of_shares'] = prop_share.total_share

        return super().create(validated_data=validated_data)