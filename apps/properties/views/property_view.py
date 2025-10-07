import random
import string

from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.permissions.decorators import has_permission

from apps.booking.models import HolidayPlan
from apps.master import util
from apps.master.models import City, Country, State
from apps.master.serializers import StateSerializers, CountrySerializers, CitySerializers
from apps.properties.models import (
    PropertyShare, PropertyType, Property, PropertyOtherImage, PropertyFloorImage, PropertyAmenity,
    PropertySpecification, PropertyPricing, PropertyHolidayRule, PropertyRealImage
)
from apps.properties.paginetor import MyPagination
from apps.properties.serializers import (
    PropertyShareSerializers, PropertySerializers, PropertyGetSerializers, PropertyGetImageSerializers,
    PropertyOtherImageSerializers, PropertyAmenitySerializer, HolidayPlanSerializer, AllPropertyDetailsSerializer,
    PropertyOtherImageDetailsSerializer, PropertyFloorImageDetailsSerializer, PropertyShareDetailsSerializer,
    PropertySpecificationSerializer, PropertyPricingSerializers, PropertyRealImageSerializer,
    PropertyHomePageListingViewSerializer
)


# search api
class SearchPropertyShareView(APIView):
    def get(self, request):
        search = request.query_params.get('search')
        if search:
            multiple_q = Q(
                Q(original_sold_share__icontains=search) |
                Q(original_available_share__icontains=search) |
                Q(total_share__icontains=search)
            )
            property_shares = PropertyShare.objects.filter(multiple_q)
        else:
            property_shares = PropertyShare.objects.all()

        serializer = PropertyShareSerializers(property_shares, many=True)
        return Response(util.success(self, serializer.data))


# Property View

class PropertyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        try:
            property_id = request.POST.get("property_id")
            i_property_type_id = request.POST.get('property_type_id')  # #
            i_city_id = request.POST.get('city_id')  #
            s_title = request.POST.get('title')  #
            s_description = request.POST.get('description')  #
            s_slug = request.POST.get('slug')  #
            img_main_image = request.FILES.get('main_image')  #
            link_video_link = request.POST.get('video_link', None)
            video_link_3D = request.POST.get('video_link_3D', None)
            img_main_floor_image = request.FILES.get('main_floor_image', None)
            s_unit_number = request.POST.get('unit_number', None)
            s_address_line_1 = request.POST.get('address_line_1')  #
            s_address_line_2 = request.POST.get('address_line_2', None)
            s_region = request.POST.get('region', None)
            f_latitude = request.POST.get('latitude')  #
            f_longitude = request.POST.get('longitude')  #
            b_is_nearby_airport = request.POST.get('is_nearby_airport', False)
            b_is_nearby_port = request.POST.get('is_nearby_port', False)
            f_sqmeter = request.POST.get('sqmeter')  #
            f_rate_of_interest = request.POST.get('rate_of_interest', None)
            s_zipcode = request.POST.get('zipcode')  #
            img_image = request.FILES.getlist('other_image', None)
            img_floor_image = request.FILES.getlist('floor_image', None)
            i_total_share = request.POST.get('total_share')  #
            compound = request.POST.get('compound', None)  #
            unit = request.POST.get('unit', None)  #
            is_property_add = request.POST.get('is_property_add')  #

            if int(is_property_add):
                obj_propertytype = PropertyType.objects.get(id=i_property_type_id)
                obj_city = City.objects.get(slug=i_city_id)

                obj_property = Property.objects.create(
                    property_type_id=obj_propertytype,
                    country_id=obj_city.country_id,
                    state_id=obj_city.state_id,
                    city_id=obj_city,
                    title=s_title,
                    description=s_description,
                    slug=s_slug,
                    unit_number=s_unit_number,
                    region=s_region,
                    latitude=f_latitude,
                    longitude=f_longitude,
                    is_nearby_airport=b_is_nearby_airport,
                    is_nearby_port=b_is_nearby_port,
                    sqmeter=f_sqmeter,
                    main_image=img_main_image,
                    video_link=link_video_link,
                    video_link_3D=video_link_3D,
                    main_floor_image=img_main_floor_image,
                    rate_of_interest=f_rate_of_interest,
                    address_line_1=s_address_line_1,
                    address_line_2=s_address_line_2,
                    zipcode=s_zipcode,
                    compound=compound,
                    unit=unit,
                    is_property_status=False,
                )

                if img_image:
                    for i in img_image:
                        PropertyOtherImage.objects.create(
                            property_id=obj_property, image=i
                        )

                if img_floor_image:
                    for i in img_floor_image:
                        PropertyFloorImage.objects.create(
                            property_id=obj_property, floor_image=i
                        )

                if i_total_share:
                    obj_propertyshare = PropertyShare.objects.create(property_id=obj_property,
                                                                     total_share=i_total_share, sold_share=0,
                                                                     available_share=i_total_share,
                                                                     original_sold_share=0,
                                                                     original_available_share=i_total_share)

                obj_shareserializers = PropertyShareSerializers(obj_propertyshare).data
                # obj_shareserializers = AllPropertyDetailsSerializer(obj_property).data
                return Response(util.success(self, obj_shareserializers))
            else:
                data = request.data
                obj_property = Property.objects.get(id=property_id)
                obj_propertyshare = PropertyShare.objects.get(property_id=obj_property)

                if i_property_type_id != None:
                    obj_propertytype = PropertyType.objects.get(id=i_property_type_id)
                    obj_property.property_type_id = obj_propertytype

                if i_city_id != None:
                    obj_city = City.objects.get(slug=i_city_id)
                    obj_property.city_id = obj_city
                    obj_property.country_id = obj_city.country_id
                    obj_property.state_id = obj_city.state_id

                if s_title != None:
                    obj_property.title = s_title

                if compound != None:
                    obj_property.compound = compound

                if unit != None:
                    obj_property.unit = unit

                if s_description != None:
                    obj_property.description = s_description

                if s_unit_number != None:
                    obj_property.unit_number = s_unit_number

                if s_region != None:
                    obj_property.region = s_region

                if f_latitude != None:
                    obj_property.latitude = f_latitude

                if f_longitude != None:
                    obj_property.longitude = f_longitude

                if b_is_nearby_airport != None:
                    obj_property.is_nearby_airport = b_is_nearby_airport

                if b_is_nearby_port != None:
                    obj_property.is_nearby_port = b_is_nearby_port

                if f_sqmeter != None:
                    obj_property.sqmeter = f_sqmeter

                if img_main_image != None:
                    obj_property.main_image = img_main_image

                if link_video_link != None:
                    obj_property.video_link = link_video_link

                if video_link_3D != None:
                    obj_property.video_link_3D = video_link_3D

                if img_main_floor_image != None:
                    obj_property.main_floor_image = img_main_floor_image

                if f_rate_of_interest != None:
                    obj_property.rate_of_interest = f_rate_of_interest

                if s_address_line_1 != None:
                    obj_property.address_line_1 = s_address_line_1

                if s_address_line_2 != None:
                    obj_property.address_line_2 = s_address_line_2

                if s_zipcode != None:
                    obj_property.zipcode = s_zipcode

                if s_slug != None:
                    obj_property.slug = s_slug

                obj_property.save()

                if i_total_share != None:
                    obj_propertyshare.total_share = i_total_share
                    obj_propertyshare.original_available_share = i_total_share
                    obj_propertyshare.available_share = i_total_share
                    obj_propertyshare.save()

                if 'other_image' in data:
                    PropertyOtherImage.objects.filter(property_id=obj_property).delete()
                    img_image = request.FILES.getlist('other_image')
                    for i in img_image:
                        PropertyOtherImage.objects.create(
                            property_id=obj_property, image=i
                        )
                if 'floor_image' in data:
                    PropertyFloorImage.objects.filter(property_id=obj_property).delete()
                    img_floor_image = request.FILES.getlist('floor_image')
                    for i in img_floor_image:
                        PropertyFloorImage.objects.create(
                            property_id=obj_property, floor_image=i
                        )

                obj_shareserializers = PropertyShareSerializers(obj_propertyshare).data
                return Response(util.success(self, obj_shareserializers))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def get(self, request):
        try:
            search = request.query_params.get('search')
            slug = request.query_params.get('slug')

            if slug:
                obj_property = Property.objects.get(slug=slug)
                obj_serializers = PropertySerializers(obj_property).data
                return Response(util.success(self, obj_serializers))

            elif search:
                q_object = Q(title__icontains=search) | Q(propertyshare__total_share__icontains=search) | Q(
                    propertyshare__available_share__icontains=search)
                obj_property = Property.objects.filter(q_object).distinct()
                mypagination = MyPagination()
                paginated_queryset = mypagination.paginate_queryset(obj_property, request)
                obj_serializers = PropertySerializers(paginated_queryset, many=True).data
                return Response(util.success(self, obj_serializers))

            else:
                obj_property = Property.objects.all().order_by('id').reverse()
                # mypagination = MyPagination()
                # paginated_queryset = mypagination.paginate_queryset(obj_property, request)
                obj_serializers = PropertySerializers(obj_property, many=True).data
                return Response(util.success(self, obj_serializers))

        except Property.DoesNotExist:
            return Response(util.error(self, 'Property slug not match'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def put(self, request):
        try:
            slug = request.query_params.get('slug')
            obj_propertyshare = None
            if slug is not None:
                data = request.data

                obj_property = Property.objects.get(slug=slug)
                obj_propertyshare = PropertyShare.objects.filter(property_id=obj_property).first()

                i_property_type_id = request.POST.get('property_type_id')
                i_city_id = request.POST.get('city_id')
                s_title = request.POST.get('title')
                s_slug = request.POST.get('slug')  #
                s_description = request.POST.get('description')
                img_main_image = request.FILES.get('main_image')
                link_video_link = request.POST.get('video_link', None)
                video_link_3D = request.POST.get('video_link_3D', None)
                img_main_floor_image = request.FILES.get('main_floor_image')
                s_unit_number = request.POST.get('unit_number')
                s_address_line_1 = request.POST.get('address_line_1')
                s_address_line_2 = request.POST.get('address_line_2', None)
                s_region = request.POST.get('region')
                f_latitude = request.POST.get('latitude')
                f_longitude = request.POST.get('longitude')
                b_is_nearby_airport = request.POST.get('is_nearby_airport')
                b_is_nearby_port = request.POST.get('is_nearby_port')
                f_sqmeter = request.POST.get('sqmeter')
                f_rate_of_interest = request.POST.get('rate_of_interest', None)
                s_zipcode = request.POST.get('zipcode')
                i_total_share = request.POST.get('total_share')
                compound = request.POST.get('compound', None)  #
                unit = request.POST.get('unit', None)

                if i_property_type_id != None:
                    obj_propertytype = PropertyType.objects.get(id=i_property_type_id)
                    obj_property.property_type_id = obj_propertytype

                if i_city_id != None:
                    obj_city = City.objects.get(slug=i_city_id)
                    obj_property.city_id = obj_city

                if s_slug != None:
                    obj_property.slug = s_slug

                if s_title != None:
                    obj_property.title = s_title

                if compound != None:
                    obj_property.compound = compound

                if unit != None:
                    obj_property.unit = unit

                if s_description != None:
                    obj_property.description = s_description

                if s_unit_number != None:
                    obj_property.unit_number = s_unit_number

                if s_region != None:
                    obj_property.region = s_region

                if f_latitude != None:
                    obj_property.latitude = f_latitude

                if f_longitude != None:
                    obj_property.longitude = f_longitude

                if b_is_nearby_airport != None:
                    obj_property.is_nearby_airport = b_is_nearby_airport

                if b_is_nearby_port != None:
                    obj_property.is_nearby_port = b_is_nearby_port

                if f_sqmeter != None:
                    obj_property.sqmeter = f_sqmeter

                if img_main_image != None:
                    obj_property.main_image = img_main_image

                if link_video_link != None:
                    obj_property.video_link = link_video_link

                if video_link_3D != None:
                    obj_property.video_link_3D = video_link_3D

                if img_main_floor_image != None:
                    obj_property.main_floor_image = img_main_floor_image

                if f_rate_of_interest != None:
                    obj_property.rate_of_interest = f_rate_of_interest

                if s_address_line_1 != None:
                    obj_property.address_line_1 = s_address_line_1

                if s_address_line_2 != None:
                    obj_property.address_line_2 = s_address_line_2

                if s_zipcode != None:
                    obj_property.zipcode = s_zipcode

                obj_property.save()

                if i_total_share != None:
                    obj_propertyshare.total_share = i_total_share
                    obj_propertyshare.available_share = i_total_share - obj_propertyshare.sold_share
                    obj_propertyshare.original_available_share = i_total_share - obj_propertyshare.original_sold_share
                    obj_propertyshare.save()

                if 'other_image' in data:
                    img_image = request.FILES.getlist('other_image')
                    for i in img_image:
                        PropertyOtherImage.objects.create(
                            property_id=obj_property, image=i
                        )

                if 'floor_image' in data:
                    img_floor_image = request.FILES.getlist('floor_image')
                    for i in img_floor_image:
                        PropertyFloorImage.objects.create(
                            property_id=obj_property, floor_image=i
                        )

                return Response(util.success(self, 'Property updated successfully'))
            else:
                return Response(util.error(self, 'Slug is required'))

        except Property.DoesNotExist:
            return Response(util.error(self, 'Property not found'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def delete(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                property_name = request.data.get('property_name')
                if obj_property.title == property_name:
                    obj_property.delete()
                    return Response(util.success(self, "Property deleted successfully"))
                else:
                    return Response(util.success(self, "Invalid property name"))
            else:
                return Response(util.error(self, 'Invalid data'))
        except Property.DoesNotExist:
            return Response(util.error(self, 'Property not found'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# property update status

class PropertyStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            slug = request.query_params.get('slug')
            if slug is not None:
                obj_property = Property.objects.get(slug=slug)
                obj_property.is_active = not obj_property.is_active
                obj_property.save()
                return Response(util.success(self, 'Property updated'))
            else:
                return Response(util.error(self, 'slug is required'))
        except Property.DoesNotExist:
            return Response(util.error(self, 'Property not found'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# delete property other image

class PropertyOtherImageView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        try:
            propertyimage_id = request.query_params.get('propertyimage_id')
            if propertyimage_id is not None:
                obj_image = PropertyOtherImage.objects.get(id=propertyimage_id).delete()
                return Response(util.success(self, 'Property image is successfully deleted'))
            else:
                return Response(util.error(self, 'Enter property image id'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# delete property floor image

class PropertyFloorImageView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        try:
            propertyfloorimage_id = request.query_params.get('propertyfloorimage_id')
            if propertyfloorimage_id is not None:
                obj_image = PropertyFloorImage.objects.get(id=propertyfloorimage_id).delete()
                return Response(util.success(self, 'Property floor image is successfully deleted'))
            else:
                return Response(util.error(self, 'Enter property floor image id'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get all properties only names

class AllPropertyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q_objects = Q()
        for k, v in request.query_params.items():
            k = k + '__iexact'
            q_objects.add(Q(**{k: v}), Q.AND)

        try:
            if q_objects:
                properties = Property.objects.filter(q_objects).order_by("-id")
            else:
                properties = Property.objects.all().order_by("-id")

            properties_data = PropertyGetSerializers(properties, many=True).data
            return Response(util.success(self, properties_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Property amenity and Property img and other images checked

class GetAllPropertyImagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.GET.get("property_id")
            if property_id:
                obj_property = Property.objects.get(id=property_id)
                obj_otherimage = PropertyOtherImage.objects.filter(property_id=obj_property)
                serializer_main_image = PropertyGetImageSerializers(obj_property)
                serializer_other_image = PropertyOtherImageSerializers(obj_otherimage, many=True)

                serializer_other_image_list = serializer_other_image.data
                serializer_other_image_list.append(serializer_main_image.data)

                return Response(util.success(self, serializer_other_image_list))
            else:
                return Response(util.error(self, 'Enter property id'))
        except Property.DoesNotExist:
            return Response(util.error(self, 'Property does not exist'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def post(self, request):
        try:
            data = request.data
            if 'property_id' in data and 'other_image' in data and 'amenity_id' in data:

                i_property_id = data['property_id']
                img_other_image = data['other_image']
                i_amenity_id = data['amenity_id']

                if not isinstance(img_other_image, list):
                    img_other_image = [img_other_image]

                if not isinstance(i_amenity_id, list):
                    i_amenity_id = [i_amenity_id]

                PropertyOtherImage.objects.filter(property_id=i_property_id).update(is_visible_slider=False)
                obj_propertyotherimage = PropertyOtherImage.objects.filter(property_id=i_property_id,
                                                                           id__in=img_other_image)

                for item in obj_propertyotherimage:
                    item.is_visible_slider = True
                    item.save()

                PropertyAmenity.objects.filter(property=i_property_id).update(is_visible_slider=False)
                obj_propertyamenity = PropertyAmenity.objects.filter(property=i_property_id, amenities__in=i_amenity_id)

                for item in obj_propertyamenity:
                    item.is_visible_slider = True
                    item.save()

                serializers_propertyimage = PropertyOtherImageSerializers(obj_propertyotherimage, many=True).data
                serializers_propertyamenity = PropertyAmenitySerializer(obj_propertyamenity, many=True).data

                # all_data = {
                #     "property_image": serializers_propertyimage,
                #     "property_amenity": serializers_propertyamenity
                # }

                return Response(util.success(self, "property image and property amenity update successfully"))
            else:
                return Response(util.error(self, 'Invalid data'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get api for all details show of property

class PropertyDetailsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            id = request.query_params.get("property_id")
            if id is not None:
                obj_property = Property.objects.get(id=id)
                obj_city = City.objects.get(id=obj_property.city_id.id)
                obj_country = Country.objects.get(id=obj_city.country_id.id)

                if obj_city.state_id == None:
                    serializers_state = {}
                else:
                    obj_state = State.objects.get(id=obj_city.state_id.id)
                    serializers_state = StateSerializers(obj_state).data

                obj_otherimages = PropertyOtherImage.objects.filter(property_id=obj_property)
                obj_floorimages = PropertyFloorImage.objects.filter(property_id=obj_property)
                obj_propertyshare = PropertyShare.objects.filter(property_id=obj_property).first()
                obj_propertyamenity = PropertyAmenity.objects.filter(property=obj_property)
                obj_propertyspecification = PropertySpecification.objects.filter(property_id=obj_property)
                obj_propertyprice = PropertyPricing.objects.filter(property_id=obj_property)

                obj_property_holiday = PropertyHolidayRule.objects.filter(property_id=obj_property).first()
                if obj_property_holiday:
                    obj_holiday = HolidayPlan.objects.filter(city_id=obj_property_holiday.city_id)
                    serializer_property_holiday = HolidayPlanSerializer(obj_holiday, many=True).data
                else:
                    serializer_property_holiday = None

                serializers_property = AllPropertyDetailsSerializer(obj_property).data
                serializers_country = CountrySerializers(obj_country).data
                serializers_city = CitySerializers(obj_city).data
                serializers_otherimage = PropertyOtherImageDetailsSerializer(obj_otherimages, many=True).data
                serializers_floorimage = PropertyFloorImageDetailsSerializer(obj_floorimages, many=True).data
                serializers_propertyshare = PropertyShareDetailsSerializer(obj_propertyshare).data
                serializers_propertyamenity = PropertyAmenitySerializer(obj_propertyamenity, many=True).data
                serializers_propertyspecification = PropertySpecificationSerializer(obj_propertyspecification,
                                                                                    many=True).data
                serializers_propertyprice = PropertyPricingSerializers(obj_propertyprice, many=True).data
                serializer_main_image = PropertyGetImageSerializers(obj_property)
                serializer_other_image = PropertyOtherImageSerializers(obj_otherimages, many=True)
                serializer_other_image_list = serializer_other_image.data
                serializer_other_image_list.append(serializer_main_image.data)

                all_data = {
                    "property": serializers_property,
                    "country": serializers_country,
                    "state": serializers_state,
                    "city": serializers_city,
                    "other_image": serializers_otherimage,
                    "floor_image": serializers_floorimage,
                    "share": serializers_propertyshare,
                    "amenity": serializers_propertyamenity,
                    "property_specification": serializers_propertyspecification,
                    "property_price": serializers_propertyprice,
                    "property_image_check": serializer_other_image_list,
                    "property_holiday": serializer_property_holiday,
                    "bedroomcount": 0,
                    "bedroomicon": f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bedroom']}",
                    "bathroomcount": 0,
                    "bathroomicon": f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/specification_icon/{settings.ICONS['bathroom']}"
                }

                return Response(util.success(self, all_data))
            else:
                return Response(util.error(self, "Enter Property Id"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get api for property edit

class PropertyGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            id = request.query_params.get('property_id')
            if id is not None:
                obj_property = Property.objects.get(id=id)
                obj_otherimages = PropertyOtherImage.objects.filter(property_id=obj_property)
                obj_floorimages = PropertyFloorImage.objects.filter(property_id=obj_property)
                obj_realimages = PropertyRealImage.objects.filter(property_id=obj_property)
                obj_propertyshare = PropertyShare.objects.filter(property_id=obj_property).first()
                obj_city = City.objects.get(id=obj_property.city_id.id)
                obj_country = Country.objects.get(id=obj_city.country_id.id)

                if obj_city.state_id == None:
                    serializers_state = {}
                else:
                    obj_state = State.objects.get(id=obj_city.state_id.id)
                    serializers_state = StateSerializers(obj_state).data

                serializers_property = AllPropertyDetailsSerializer(obj_property).data
                serializers_otherimage = PropertyOtherImageSerializers(obj_otherimages, many=True).data
                serializers_floorimage = PropertyFloorImageDetailsSerializer(obj_floorimages, many=True).data
                serializers_realimage = PropertyRealImageSerializer(obj_realimages, many=True).data
                serializers_propertyshare = PropertyShareDetailsSerializer(obj_propertyshare).data
                serializers_country = CountrySerializers(obj_country).data
                serializers_city = CitySerializers(obj_city).data

                all_data = {
                    "property": serializers_property,
                    "other_image": serializers_otherimage,
                    "floor_image": serializers_floorimage,
                    "real_image": serializers_realimage,
                    "share": serializers_propertyshare,
                    "country": serializers_country,
                    "state": serializers_state,
                    "city": serializers_city
                }

                return Response(util.success(self, all_data))
            else:
                return Response(util.error(self, "Enter Property Id"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Property archive
class PropertyArchiveView(APIView):
    permission_classes = [IsAuthenticated]

    @has_permission('property_archive')
    def get(self, request):
        try:
            property_id = request.GET.get('property_id')
            if property_id != None:
                obj_property = Property.objects.get(id=property_id)

                obj_property.is_property_archive = not obj_property.is_property_archive

                if obj_property.is_property_archive == False:
                    obj_property.is_allow_booking = True
                    obj_property.is_property_status = False
                # else:
                #     obj_property.is_allow_booking = False
                #     obj_property.is_property_status = False

                obj_property.save()

                return Response(util.success(self, "status changed"))
            else:
                return Response(util.error(self, "Enter property id"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Property Booking Status update

class PropertyBookingStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                return Response(util.error(self, "Required query-param: property_id"))

            obj_property = Property.objects.get(id=property_id)
            obj_property.is_allow_booking = not obj_property.is_allow_booking

            if not obj_property.is_allow_booking:
                obj_property.is_property_status = False

            obj_property.save()
            return Response(util.success(self, "Status changed"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Property Show Status Update

class PropertyIsStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if property_id != None:
                obj_property = Property.objects.get(id=property_id)
                obj_property.is_property_status = not obj_property.is_property_status
                # if ((PropertyPricing.objects.filter(property_id= obj_property).filter(base_currency = True).exists())) and obj_property.add_currency_status == True and obj_property.add_amenity_status == True and obj_property.add_specification_status == True and obj_property.add_image_and_amenities_status == True and obj_property.add_holiday_status == True :
                if (PropertyPricing.objects.filter(property_id=obj_property).filter(base_currency=True).exists()):

                    # if obj_property.is_property_archive == False and obj_property.is_allow_booking == True :
                    #     obj_property.save()

                    if obj_property.is_allow_booking == True:
                        obj_property.save()

                    return Response(util.success(self, "Status changed"))
                else:
                    return Response(util.error(self, "Please add 'Base Currency' Price For this Property"))
            else:
                return Response(util.error(self, "Invalid data !"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# Property Show price status update

class PropertyShowPriceStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: property_id'), status=400)

            obj_property = Property.objects.get(id=property_id)
            obj_property.is_show_share_price = not obj_property.is_show_share_price
            obj_property.save()
            return Response(util.success(self, 'Status change'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# property duplication

class DuplicatePropertyView(APIView):
    def post(self, request):
        property_id = request.query_params.get('property_id')
        if not property_id:
            return Response(util.error(self, 'Required query-param: property_id'), status=400)

        try:
            original_property = Property.objects.get(id=property_id)
            random_string_length = 4
            random_string = ''.join(random.choices(string.ascii_letters + string.digits, k=random_string_length))
            duplicated_title = f"{original_property.title}_{random_string}"
            duplicated_slug = f"{original_property.slug}_{random_string}"

            # new_title = request.data.get('new_title')
            # new_slug = request.data.get('new_slug')
            # if not new_title:
            #     return Response(util.error(self, 'New title is required.'))

            duplicated_property = Property.objects.create(
                title=duplicated_title,
                # title=new_title,
                # slug=new_slug,
                property_type_id=original_property.property_type_id,
                city_id=original_property.city_id,
                description=original_property.description,
                slug=duplicated_slug,
                unit_number=original_property.unit_number,
                region=original_property.region,
                latitude=original_property.latitude,
                longitude=original_property.longitude,
                is_nearby_airport=original_property.is_nearby_airport,
                is_nearby_port=original_property.is_nearby_port,
                sqmeter=original_property.sqmeter,
                main_image=original_property.main_image,
                video_link=original_property.video_link,
                video_link_3D=original_property.video_link_3D,
                main_floor_image=original_property.main_floor_image,
                rate_of_interest=original_property.rate_of_interest,
                is_buy_now_pay_later=original_property.is_buy_now_pay_later,
                is_owner_can_rent_it=original_property.is_owner_can_rent_it,
                is_show_share_price=original_property.is_show_share_price,
                is_allow_booking=original_property.is_allow_booking,
                is_property_status=original_property.is_property_status,
                is_property_archive=original_property.is_property_archive,
                address_line_1=original_property.address_line_1,
                address_line_2=original_property.address_line_2,
                zipcode=original_property.zipcode,
                compound=original_property.compound,
                unit=original_property.unit

            )

            amenities = PropertyAmenity.objects.filter(property=property_id)
            for amenity in amenities:
                PropertyAmenity.objects.create(
                    property=duplicated_property,
                    amenities=amenity.amenities,
                    quantity=amenity.quantity,
                    is_visible_slider=amenity.is_visible_slider,
                    is_checked=amenity.is_checked
                )

            specifications = PropertySpecification.objects.filter(property_id=property_id)
            for specification in specifications:
                PropertySpecification.objects.create(
                    property_id=duplicated_property,
                    specification_id=specification.specification_id,
                    is_checked=specification.is_checked,
                    quantity=specification.quantity,
                    is_visible_slider=specification.is_visible_slider
                )

            images = PropertyOtherImage.objects.filter(property_id=property_id)
            for image in images:
                PropertyOtherImage.objects.create(
                    property_id=duplicated_property,
                    image=image.image,
                    is_visible_slider=image.is_visible_slider
                )

            floor_images = PropertyFloorImage.objects.filter(property_id=property_id)
            for floor_image in floor_images:
                PropertyFloorImage.objects.create(
                    property_id=duplicated_property,
                    floor_image=floor_image.floor_image
                )
            property_pricings = PropertyPricing.objects.filter(property_id=property_id)
            for property_pricing in property_pricings:
                PropertyPricing.objects.create(
                    property_id=duplicated_property,
                    country_id=property_pricing.country_id,
                    amount=property_pricing.amount,
                    per_share_amount=property_pricing.per_share_amount,
                    maintenance_fee=property_pricing.maintenance_fee,
                    platform_fee=property_pricing.platform_fee,
                    monthly_subscription_fee=property_pricing.monthly_subscription_fee,
                )
            property_shares = PropertyShare.objects.filter(property_id=property_id)
            for property_share in property_shares:
                PropertyShare.objects.create(
                    property_id=duplicated_property,
                    total_share=property_share.total_share,
                    sold_share=property_share.sold_share,
                    available_share=property_share.available_share,
                    original_sold_share=property_share.original_sold_share,
                    original_available_share=property_share.original_available_share
                )

            propertyholidayrules = PropertyHolidayRule.objects.filter(property_id=property_id)
            for propertyholidayrule in propertyholidayrules:
                PropertyHolidayRule.objects.create(
                    property_id=duplicated_property,
                    city_id=propertyholidayrule.city_id
                )

            return Response(util.success(self, 'Property duplicated successfully'))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class PropertyHomePageListingView(APIView):
    def post(self, request):
        try:
            data = request.data
            i_property_id = data.get('property_id')
            i_home_page_listing_position = data.get('home_page_listing_position')

            obj_property = Property.objects.get(id=i_property_id)

            if i_home_page_listing_position == 0:
                obj_property.home_page_listing_position = 0
                obj_property.home_page_listing = False
                obj_property.save()
                return Response(util.success(self, " Property home page listing successfully"))

            elif Property.objects.filter(home_page_listing_position=i_home_page_listing_position).exists():
                return Response(util.error(self, "Position already taken"))

            else:
                obj_property.home_page_listing_position = i_home_page_listing_position
                obj_property.home_page_listing = True
                obj_property.save()
                return Response(util.success(self, " Property home page listing successfully"))

            # serializers_property = PropertyHomePageListingViewSerializer(obj_property).data
            # return Response(util.success(self, serializers_property ))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class CountryPropertiesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            country_slug = request.query_params.get('country_slug')
            try:
                country = get_object_or_404(Country, slug=country_slug)
            except Exception as e:
                return Response(util.error(self, "Country not exists."))
            properties = Property.objects.filter(country_id=country)
            if properties:
                obj_serializers = PropertyGetSerializers(properties, many=True).data
                return Response(util.success(self, obj_serializers))
            else:
                return Response(util.error(self, "Property not found."))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class AdminProperty(APIView):
    def get(self, request):
        propertyobj = Property.objects.all()
        propertyserializer = PropertyGetSerializers(propertyobj, many=True).data
        return Response(util.success(self, propertyserializer.data))


class PropertyRealImageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            property_real_images = request.FILES.getlist('property_real_image', None)
            property_id = request.POST.get('property_id')
            if property_id and property_real_images:
                property_obj = Property.objects.get(id=property_id)
                property_real_images_objects = [
                    PropertyRealImage(property_id=property_obj, image=image)
                    for image in property_real_images
                ]
                PropertyRealImage.objects.bulk_create(property_real_images_objects)
                return Response(util.success(self, "Image stored!"))
            else:
                return Response(util.error(self, "Invalid data!"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class GetPropertyRealImageView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                return Response(util.error(self, 'Required query-param: property_id'), status=400)

            property_obj = Property.objects.get(id=property_id)
            property_real_img_obj = PropertyRealImage.objects.filter(property_id=property_obj)
            propertyrealimage_searializer = PropertyRealImageSerializer(property_real_img_obj, many=True)
            return Response(util.success(self, propertyrealimage_searializer.data))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class DeletePropertyRealImageView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        try:
            propertyreal_img_id = request.query_params.get('propertyrealimg_id')
            if not propertyreal_img_id:
                return Response(util.error(self, 'Required query-param: propertyrealimg_id'), status=400)

            PropertyRealImage.objects.get(id=propertyreal_img_id).delete()
            return Response(util.success(self, "Image deleted!"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class PropertyAllView(APIView):
    def get(self, request):
        # propertyobj = Property.objects.all()
        obj_active_property = Property.objects.exclude(
            propertyshare__original_available_share=0
        ).exclude(
            home_page_listing_position=0
        ).exclude(
            is_property_status=False
        ).exclude(
            propertypricing__property_id__isnull=True
        ).order_by("home_page_listing_position")

        obj_sold_property = Property.objects.filter(
            propertyshare__original_available_share=0
        ).exclude(
            home_page_listing_position=0
        ).exclude(
            is_property_status=False
        ).order_by("home_page_listing_position")

        propertyobj = obj_active_property.union(obj_sold_property)

        propertyserializer = PropertyHomePageListingViewSerializer(propertyobj, many=True).data
        return Response(util.success(self, propertyserializer))
