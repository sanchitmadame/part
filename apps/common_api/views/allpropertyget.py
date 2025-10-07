import ast
import random

from django.conf import settings
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import HolidayPlan, BookingRule, QuotaManagement
from apps.common_api.serializers import AllPropertySerializers, QuotaManagementSerializer
from apps.marketplace.models import ResaleProperty

from apps.master import util
from apps.master.models import Country, City, State, Specification
from apps.master.serializers import StateSerializers, CountrySerializers, CitySerializers
from apps.properties.models import (
    Property, PropertyAmenity, PropertySpecification, PropertyOtherImage,
    PropertyFloorImage, PropertyRealImage, PropertyShare, PropertyPricing, PropertyHolidayRule, PropertyPurchaseLead,
    MaintenanceDays, PropertyType, WishList
)
from apps.properties.serializers import (
    HolidayPlanSerializer, AllPropertyDetailsSerializer,
    PropertyOtherImageDetailsSerializer, PropertyFloorImageDetailsSerializer, PropertyRealImageSerializer,
    PropertyShareDetailsSerializer, PropertyAmenitySerializer, PropertySpecificationSerializer,
    PropertyPricingSerializers, PropertyGetImageSerializers, PropertyOtherImageSerializers,
    PropertyPurchaseLeadSerializer, MaintainainceDaysSerializer, PropertyTypeSerializers
)
from apps.forex.models import DailyExchangeRate
from apps.users.models import UserAuth


class FourePropertyAPI(APIView):
    def get(self, request):
        cur_id = request.query_params.get('cur_id')
        user_id = request.query_params.get('user_id', None)
        try:

            properties = Property.objects.exclude(
                home_page_listing_position=0
            ).exclude(
                is_property_status=False
            ).order_by("home_page_listing_position")[:4]

            if cur_id:
                country = Country.objects.get(id=cur_id)
                properties_data = AllPropertySerializers(
                    properties, many=True, context={'target_currency_country_id': country.id,'user_id': user_id}
                ).data
            else:
                country = Country.objects.get(currency='EGP')
                properties_data = AllPropertySerializers(
                    properties, many=True, context={'target_currency_country_id': country.id, 'user_id': user_id}
                ).data

            return Response(util.success(self, properties_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


# property show with pagination 6 proeprty show last
class AllPropertyGetAPI(APIView):
    def get(self, request):
        try:
            cur_id = request.query_params.get('cur_id')
            items_per_page = 6

            properties = Property.objects.filter(
                is_active=True, is_property_status=True
            ).order_by("home_page_listing_position")
            total_number_of_property = properties.count()

            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            paginated_queryset = paginator.paginate_queryset(properties, request)

            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True, context={'target_currency_country_id': country_obj.id}
                ).data
            else:
                country_obj = Country.objects.get(currency='EGP')
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True, context={'target_currency_country_id': country_obj.id}
                ).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": int(total_number_of_property)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class SearchAPI(APIView):
    def post(self, request):
        try:
            sProperty = Property.objects.filter(is_active=True, is_property_status=True)
            cur_id = request.query_params.get('cur_id')

            data = request.data
            if data:
                if 'search_text' in data:
                    st = data.get('search_text')
                    sProperty = sProperty.filter(
                        Q(city_id__country_id__name__icontains=st) | Q(city_id__state_id__state_name__icontains=st) |
                        Q(city_id__city_name__icontains=st) | Q(title__icontains=st) |
                        Q(property_type_id__name__icontains=st) | Q(is_nearby_port__icontains=st) |
                        Q(is_nearby_airport__icontains=st)
                    )

                if 'amount' in data:
                    val = data.get('amount').split('-')
                    max_budget = val[1]
                    min_budget = val[0]
                    # sProperty = sProperty.filter(total_amnt__range=(min_budget,max_budget))
                    sProperty = sProperty.filter(propertypricing__amount__range=(min_budget, max_budget))

                if 'property_type' in data:
                    pType = data.get('property_type')
                    sProperty = sProperty.filter(property_type_id__name__icontains=pType)

                if 'country' in data:
                    country = data.get('country')
                    sProperty = sProperty.filter(country_id__name__icontains=country)

                if 'state' in data:
                    state = data.get('state')
                    sProperty = sProperty.filter(state_id__state_name__icontains=state)

                if 'city' in data:
                    city = data.get('city')
                    sProperty = sProperty.filter(city_id__city_name__icontains=city)

                if 'near_by_airport' in data:
                    near_by_airport = data.get('near_by_airport')
                    sProperty = sProperty.filter(is_nearby_airport=near_by_airport)

                if 'near_by_port' in data:
                    near_by_port = data.get('near_by_port')
                    sProperty = sProperty.filter(is_nearby_port=near_by_port)

                res = []
                if 'amenities' in data:
                    queryset = sProperty.select_related()
                    for i in queryset:
                        relAmenities = PropertyAmenity.objects.filter(property_id=i.id)
                        for amen in data.get('amenities'):
                            relAmenities = relAmenities.filter(
                                amenities_id__name__icontains=amen.get('amenities'),
                                quantity__icontains=amen.get('quantity')
                            )
                        if relAmenities.count() > 0:
                            res.append(i)
                    sProperty = res

                res = []
                if 'specification' in data:
                    queryset = sProperty.select_related()
                    for i in queryset:
                        relAmenities = PropertySpecification.objects.filter(property_id=i.id)
                        for amen in data.get('specification'):
                            relAmenities = relAmenities.filter(
                                specification_id__specification_name__icontains=amen.get('specification'),
                                quantity__icontains=amen.get('quantity')
                            )
                        if relAmenities.count() > 0:
                            res.append(i)
                    sProperty = res

                if cur_id:
                    country_obj = Country.objects.get(id=cur_id)
                    serializer_property = AllPropertySerializers(
                        sProperty, many=True, context={'target_currency_country_id': country_obj.id}
                    ).data
                else:
                    country_obj = Country.objects.get(currency='EGP')
                    serializer_property = AllPropertySerializers(
                        sProperty, many=True, context={ 'target_currency_country_id': country_obj.id}
                    ).data
                return Response(util.success(self, serializer_property))
            else:
                if cur_id:
                    country_obj = Country.objects.get(id=cur_id)
                    serializer_property = AllPropertySerializers(
                        sProperty, many=True, context={'target_currency_country_id': country_obj.id}
                    ).data
                else:
                    country_obj = Country.objects.get(currency='EGP')
                    serializer_property = AllPropertySerializers(
                        sProperty, many=True, context={'target_currency_country_id': country_obj.id}
                    ).data

                return Response(util.success(self, serializer_property))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class PropertyAllDetailsView(APIView):

    def get(self, request):
        try:
            propertyslug = request.query_params.get("propertyslug")
            cur_id = request.query_params.get("cur_id")
            user_id = request.query_params.get("user_id", None)

            if propertyslug is not None:
                obj_property = Property.objects.get(slug=propertyslug)
                obj_city = City.objects.get(id=obj_property.city_id.id)
                obj_country = Country.objects.get(id=obj_city.country_id.id)
                if user_id :
                    user = UserAuth.objects.get(id=user_id)
                    wishlist_status = True if WishList.objects.filter(property_id=obj_property.id, user_id=user_id).first() else False
                else:
                    wishlist_status = None

                if obj_city.state_id is None:
                    serializers_state = {}
                else:
                    obj_state = State.objects.get(id=obj_city.state_id.id)
                    serializers_state = StateSerializers(obj_state).data

                obj_otherimages = PropertyOtherImage.objects.filter(property_id=obj_property)
                obj_floorimages = PropertyFloorImage.objects.filter(property_id=obj_property)
                obj_realimages = PropertyRealImage.objects.filter(property_id=obj_property)
                obj_propertyshare = PropertyShare.objects.filter(property_id=obj_property).first()
                obj_propertyamenity = PropertyAmenity.objects.filter(property=obj_property)
                obj_propertyspecification = PropertySpecification.objects.filter(property_id=obj_property)
                obj_propertyprice = PropertyPricing.objects.filter(property_id=obj_property)
                obj_property_base_currency = obj_propertyprice.filter(base_currency=True).first()
                obj_property_holiday = PropertyHolidayRule.objects.filter(property_id=obj_property).first()
                if obj_property_holiday:
                    obj_holiday = HolidayPlan.objects.filter(city_id=obj_property_holiday.city_id)
                    obj_star_night = obj_holiday.filter(is_start_night=True)
                    serializer_property_holiday = HolidayPlanSerializer(obj_holiday, many=True).data
                    serializer_property_star_night = HolidayPlanSerializer(obj_star_night, many=True).data
                else:
                    serializer_property_holiday = None
                    serializer_property_star_night = None

                obj_bookingrule = BookingRule.objects.get(city_id=obj_property.city_id)

                obj_quotamanagement = QuotaManagement.objects.filter(
                    sharepattern=obj_propertyshare.total_share, bookingrule_id=obj_bookingrule
                )

                obj_property_purchase_lead = PropertyPurchaseLead.objects.filter(property_id=obj_property)
                obj_maintenance_day = MaintenanceDays.objects.filter(property_id=obj_property)

                obj_specification_bedroom = Specification.objects.filter(specification_name="Bedroom").first()
                if obj_specification_bedroom:
                    propertyspecification = PropertySpecification.objects.filter(
                        property_id=obj_property,
                        specification_id=obj_specification_bedroom
                    ).first()
                    if propertyspecification:
                        bedroomcount = propertyspecification.quantity
                    else:
                        bedroomcount = 0
                else:
                    bedroomcount = 0

                obj_specification_bathroom = Specification.objects.filter(specification_name="Bathroom").first()
                if obj_specification_bathroom:
                    propertyspecification = PropertySpecification.objects.filter(
                        property_id=obj_property, specification_id=obj_specification_bathroom
                    ).first()

                    if propertyspecification:
                        bathroomcount = propertyspecification.quantity
                    else:
                        bathroomcount = 0
                else:
                    bathroomcount = 0
                if cur_id:
                    country_obj = Country.objects.get(id=cur_id)
                else:
                    country_obj = Country.objects.get(currency='EGP')

                serializers_property = AllPropertyDetailsSerializer(
                    obj_property, context={'target_currency_country_id': country_obj.id}
                ).data
                serializers_country = CountrySerializers(obj_country).data
                serializers_city = CitySerializers(obj_city).data
                serializers_otherimage = PropertyOtherImageDetailsSerializer(obj_otherimages, many=True).data
                serializers_floorimage = PropertyFloorImageDetailsSerializer(obj_floorimages, many=True).data
                serializers_realimage = PropertyRealImageSerializer(obj_realimages, many=True).data
                serializers_propertyshare = PropertyShareDetailsSerializer(obj_propertyshare).data
                serializers_propertyamenity = PropertyAmenitySerializer(obj_propertyamenity, many=True).data
                serializers_propertyspecification = PropertySpecificationSerializer(obj_propertyspecification, many=True).data
                serializers_propertyprice = PropertyPricingSerializers(obj_propertyprice, many=True).data
                serializer_main_image = PropertyGetImageSerializers(obj_property)
                serializer_other_image = PropertyOtherImageSerializers(obj_otherimages, many=True)
                serializer_other_image_list = serializer_other_image.data
                serializer_other_image_list.append(serializer_main_image.data)
                serializer_quotamanagement = QuotaManagementSerializer(obj_quotamanagement, many=True).data
                serializers_property_purchase_lead = PropertyPurchaseLeadSerializer(obj_property_purchase_lead, many=True).data
                serializer_maintenance_day = MaintainainceDaysSerializer(obj_maintenance_day, many=True).data
                if obj_property_base_currency :
                    serializers_property_base_currency = PropertyPricingSerializers(obj_property_base_currency).data
                else:
                    serializers_property_base_currency = None

                all_data = {
                    "property": serializers_property,
                    "country": serializers_country,
                    "state": serializers_state,
                    "city": serializers_city,
                    "other_image": serializers_otherimage,
                    "floor_image": serializers_floorimage,
                    "real_image": serializers_realimage,
                    "share": serializers_propertyshare,
                    "amenity": serializers_propertyamenity,
                    "property_specification": serializers_propertyspecification,
                    "property_price": serializers_propertyprice,
                    "property_base_currency": serializers_property_base_currency,
                    "property_image_check": serializer_other_image_list,
                    "property_holiday": serializer_property_holiday,
                    "allocated_star_nights": serializer_property_star_night,
                    "property_quota_management": serializer_quotamanagement,
                    "property_purchase_lead": serializers_property_purchase_lead,
                    "property_maintenance_day": serializer_maintenance_day,
                    "bedroomcount": bedroomcount,
                    "bedroomicon": f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bedroom']}",
                    "bathroomcount": bathroomcount,
                    "bathroomicon": f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bathroom']}",
                    "wishlist_status": wishlist_status
                }

                return Response(util.success(self, all_data))
            else:
                return Response(util.error(self, "Invalid data"))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# property type get api withouth    IsAuthenticated
class PropertyTypeGetapiView(APIView):
    def get(self, request, id=None):
        try:
            search = request.query_params.get('search')
            if id is None:
                obj_propertytype = PropertyType.objects.all().order_by('id').reverse()
                obj_serializers = PropertyTypeSerializers(obj_propertytype, many=True).data
                return Response(util.success(self, obj_serializers))
            elif search:
                multiple_q = Q(Q(name__icontains=search))
                obj_propetry = PropertyType.objects.filter(multiple_q)
                serializer = PropertyTypeSerializers(obj_propetry, many=True)
                return Response(util.success(self, serializer.data))
            else:
                try:
                    obj_propertytype = PropertyType.objects.get(id=id)
                    obj_serializers = PropertyTypeSerializers(obj_propertytype).data
                    return Response(util.success(self, obj_serializers))
                except PropertyType.DoesNotExist:
                    return Response(util.error(self, 'Property Type does not found'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# Acive property
class AllActivePropertyGetApi(APIView):

    def get(self, request):
        
        try:
            cur_id = request.query_params.get('cur_id')
            user_id = request.query_params.get('user_id', None)

            property_name = request.query_params.get('property_name')
            min_price = str(request.query_params.get('min_price')).strip()
            max_price = str(request.query_params.get('max_price')).strip()
            property_type_id = request.query_params.get('property_type_id')
            specification_id_list = request.query_params.get('specification_id', [])
            country_id = request.query_params.get('country_id')
            state_id = request.query_params.get('state_id')
            city_id = request.query_params.get('city_id')
            amenity_ids = request.query_params.get('amenitiy_id')
            near_by_airport = request.query_params.get('near_by_airport')
            near_by_port = request.query_params.get('near_by_port')

            items_per_page = 11
            try:
                specification_id = ast.literal_eval(specification_id_list) 
            except :
                specification_id = []
            try:
                amenity_id = ast.literal_eval(amenity_ids) 
            except:
                amenity_id = []

            obj_property = Property.objects.exclude(
                propertyshare__original_available_share=0
            ).exclude(
                home_page_listing_position=0
            ).exclude(
                is_property_status=False
            ).exclude(
                propertypricing__property_id__isnull=True
            ).order_by("home_page_listing_position")

            if property_name:
                property_name_terms = property_name.split()
                multiple_q = Q()
                for term in property_name_terms:
                    multiple_q |= Q(title__icontains=term)
                obj_property = obj_property.filter(multiple_q)

            if property_type_id:
                obj_property = obj_property.filter(property_type_id=property_type_id)

            if country_id:
                obj_property = obj_property.filter(country_id=country_id)

            if state_id:
                obj_property = obj_property.filter(state_id=state_id)

            if city_id:
                obj_property = obj_property.filter(city_id=city_id)

            if near_by_airport == "0" or near_by_airport == "1":
                near_by_airport_bool = bool(int(near_by_airport))
                obj_property = obj_property.filter(is_nearby_airport=near_by_airport_bool)

            if near_by_port == "0" or near_by_port == "1":
                near_by_port_bool = bool(int(near_by_port))
                obj_property = obj_property.filter(is_nearby_port=near_by_port_bool)

            if amenity_id:
                obj_property = obj_property.filter(propertyamenity__amenities__id__in=amenity_id)

            if specification_id:
                obj_property = obj_property.filter(propertyspecification__specification_id__in=specification_id)

            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
            else:
                country_obj = Country.objects.get(currency='EGP')

            if min_price and max_price:
                min_price = float(min_price)
                max_price = float(max_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not (min_price <= context['per_share_amount'] <= max_price):
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            elif min_price and not max_price:
                min_price = float(min_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not min_price <= context['per_share_amount']:
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            elif max_price and not min_price:
                max_price = float(max_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not context['per_share_amount'] <= max_price:
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            obj_property = obj_property.distinct()

            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            paginated_queryset = paginator.paginate_queryset(obj_property, request)

            total_number_of_property = obj_property.count()

            if cur_id:
                serializers_property = AllPropertySerializers(paginated_queryset, many=True, context={
                    'target_currency_country_id': country_obj.id, 'user_id': user_id}).data
            else:
                serializers_property = AllPropertySerializers(paginated_queryset, many=True, context={
                    'target_currency_country_id': country_obj.id, 'user_id': user_id}).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": total_number_of_property,
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


#  Sold Property
class AllSoldPropertyGetApi(APIView):
    def get(self, request):
        try:
            cur_id = request.query_params.get('cur_id')
            user_id = request.query_params.get('user_id', None)

            property_name = request.query_params.get('property_name')
            min_price = str(request.query_params.get('min_price')).strip()
            max_price = str(request.query_params.get('max_price')).strip()
            property_type_id = request.query_params.get('property_type_id')
            specification_id_list = request.query_params.get('specification_id', [])
            country_id = request.query_params.get('country_id')
            state_id = request.query_params.get('state_id')
            city_id = request.query_params.get('city_id')
            amenity_ids = request.query_params.get('amenitiy_id')
            near_by_airport = request.query_params.get('near_by_airport')
            near_by_port = request.query_params.get('near_by_port')

            items_per_page = 12

            try:
                specification_id = ast.literal_eval(specification_id_list) 
            except :
                specification_id = []
            try:
                amenity_id = ast.literal_eval(amenity_ids) 
            except:
                amenity_id = []

            obj_property = Property.objects.filter(
                propertyshare__original_available_share=0
            ).exclude(
                home_page_listing_position=0
            ).exclude(
                is_property_status=False
            ).order_by("home_page_listing_position")

            if property_name:
                property_name_terms = property_name.split()
                multiple_q = Q()
                for term in property_name_terms:
                    multiple_q |= Q(title__icontains=term)
                obj_property = obj_property.filter(multiple_q)

            if property_type_id:
                obj_property = obj_property.filter(property_type_id=property_type_id)

            if country_id:
                obj_property = obj_property.filter(country_id=country_id)

            if state_id:
                obj_property = obj_property.filter(state_id=state_id)

            if city_id:
                obj_property = obj_property.filter(city_id=city_id)

            if near_by_airport == "0" or near_by_airport == "1":
                near_by_airport_bool = bool(int(near_by_airport))
                obj_property = obj_property.filter(is_nearby_airport=near_by_airport_bool)

            if near_by_port == "0" or near_by_port == "1":
                near_by_port_bool = bool(int(near_by_port))
                obj_property = obj_property.filter(is_nearby_port=near_by_port_bool)

            if amenity_id:
                obj_property = obj_property.filter(propertyamenity__amenities__id__in=amenity_id)

            if specification_id:
                obj_property = obj_property.filter(propertyspecification__specification_id__in=specification_id)
            
            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
            else:
                country_obj = Country.objects.get(currency='EGP')
            
            if min_price and max_price:
                min_price = float(min_price)
                max_price = float(max_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not (min_price <= context['per_share_amount'] <= max_price):
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            elif min_price and not max_price:
                min_price = float(min_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not min_price <= context['per_share_amount']:
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            elif max_price and not min_price:
                max_price = float(max_price)
                exclude_p_ids = []
                for i in obj_property:
                    context = get_price_in_target_currency(i, country_obj)
                    if isinstance(context, dict):
                        if not context['per_share_amount'] <= max_price:
                            exclude_p_ids.append(i.id)

                obj_property = obj_property.exclude(pk__in=exclude_p_ids)

            obj_property = obj_property.distinct()

            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            paginated_queryset = paginator.paginate_queryset(obj_property, request)

            total_number_of_property = obj_property.count()

            if cur_id:
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True,
                    context={'target_currency_country_id': country_obj.id, 'user_id': user_id}
                ).data
            else:
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True,
                    context={'target_currency_country_id': country_obj.id, 'user_id': user_id}
                ).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": int(total_number_of_property)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class AllResalePropertyGetApi(APIView):
    def get(self, request, format=None):
        try:
            cur_id = request.query_params.get('cur_id')
            items_per_page = 6
            resale_property = ResaleProperty.objects.filter(resale_request_status=2).distinct().values_list('property_id')
            properties_with_resale_shares = Property.objects.filter(id__in=resale_property)

            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            paginated_queryset = paginator.paginate_queryset(properties_with_resale_shares, request)

            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
                serializers_property = AllPropertySerializers(paginated_queryset, many=True, context={
                    'target_currency_country_id': country_obj.id}).data
            else:
                country_obj = Country.objects.get(currency='EGP')
                serializers_property = AllPropertySerializers(paginated_queryset, many=True, context={
                    'target_currency_country_id': country_obj.id}).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": resale_property.count()
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


class PropertyPurchaseLeadsDetailsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            purchaserequest_id = request.query_params.get("purchaserequest_id")
            try:
                obj_purchaselead = PropertyPurchaseLead.objects.get(id=purchaserequest_id)
            except PropertyPurchaseLead.DoesNotExist:
                return Response(util.error(self, "Purchase request not found"))
            serializers_propertypurchaselead = PropertyPurchaseLeadSerializer(obj_purchaselead).data

            return Response(util.success(self, serializers_propertypurchaselead))
        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)))


class SimilarPropertiesView(APIView):

    def get(self, request):
        try:
            cur_id = request.query_params.get('cur_id')
            property_id = request.query_params.get('property_id')
            user_id = request.query_params.get('user_id')

            try:
                propertyobj = Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                return Response(util.error(self, "Property does not exist"))

            obj_property = Property.objects.exclude(
                propertyshare__original_available_share=0
            ).exclude(
                home_page_listing_position=0
            ).exclude(
                is_property_status=False
            ).exclude(
                propertypricing__property_id__isnull=True
            ).exclude(
                id=propertyobj.id
            ).order_by("home_page_listing_position")

            obj_property = obj_property.distinct()

            properties_list = list(obj_property)
            if len(properties_list) >= 3:
                random_properties = random.sample(properties_list, 3)
            else:
                random_properties = []

            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
                serializers_property = AllPropertySerializers(random_properties, many=True, context={
                    'target_currency_country_id': country_obj.id, 'user_id': user_id}).data
            else:
                country_obj = Country.objects.get(currency='EGP')
                serializers_property = AllPropertySerializers(random_properties, many=True, context={
                    'target_currency_country_id': country_obj.id, 'user_id': user_id}).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": 0
            }
            return Response(util.success(self, context))

        except Exception as e:
            return Response(util.error(self, "Something went wrong ! ", str(e)))


def get_price_in_target_currency(obj_property, target_currency_country):
        try:
            base_currency = obj_property.propertypricing_set.filter(base_currency=True).first()

            property_price_obj = obj_property.propertypricing_set.filter().first()

            obj_resaleproperty = obj_property.resaleproperty_set.filter(resale_request_status=2, owner_action=2, is_sold_share=False)

            if obj_resaleproperty.exists():
                min_resale_property = obj_resaleproperty.order_by('user_amount').first()

                if target_currency_country.id == obj_property.country_id.id:
                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': min_resale_property.user_amount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj_property.country_id.id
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
                        'obj': obj_property.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id
                    }
                    return context
                else:
                    dailyexchangerateobj = DailyExchangeRate.objects.get(
                        base_currency=property_price_obj.country_id.currency
                    )
                    conversion_rates = dailyexchangerateobj.conversion_rates
                    eur_conversion_rate = conversion_rates.get('conversion_rates').get(target_currency_country.currency)
                    exchangeamount = round(float(property_price_obj.per_share_amount) * eur_conversion_rate, 2)

                    context = {
                        'currency': target_currency_country.currency,
                        'per_share_amount': exchangeamount,
                        'target_currency_country': target_currency_country.id,
                        'obj': obj_property.country_id.id,
                        'conversion_rates': conversion_rates,
                        'base_currency': base_currency.id
                    }
                    return context

            else:
                price_in_target_currency = obj_property.calculate_price_in_currency(target_currency_country.id)
                return price_in_target_currency

        except Exception as e:
            return str(f'Exception at get_price_in_target_currency(): {e}')
