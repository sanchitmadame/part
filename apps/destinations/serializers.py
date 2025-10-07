from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from apps.destinations.models import (
    ThingsToDoTag, WeatherType, TransportationType, LuxuryDestination, LuxuryDestinationProperty,
    LuxuryDestinationTransport, AllAboutDestination, CityGallery, EssentialThingsToDo, EssentialThingsTags,
    RealEstateIndex, AverageRentalYield, PropertyAppreciation, PriceToRentRatio,
)
from apps.master.models import City, Country, State
from apps.properties.models import Property


class ThingsToDoTagSerializer(serializers.ModelSerializer):

    class Meta:
        model = ThingsToDoTag
        exclude = ('last_updated_date', 'created_date')


class WeatherTypeSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('icon'), UploadedFile):
            data.pop('icon', None)

        return super().to_internal_value(data)

    class Meta:
        model = WeatherType
        exclude = ('last_updated_date', 'created_date')


class TransportationTypeSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('icon'), UploadedFile):
            data.pop('icon', None)

        return super().to_internal_value(data)

    class Meta:
        model = TransportationType
        exclude = ('last_updated_date', 'created_date')


class LuxuryDestinationSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('card_image'), UploadedFile):
            data.pop('card_image', None)

        if not isinstance(data.get('main_image'), UploadedFile):
            data.pop('main_image', None)

        return super().to_internal_value(data)

    class Meta:
        model = LuxuryDestination
        exclude = ('last_updated_date', 'created_date')


class LuxuryDestinationPropertySerializer(serializers.ModelSerializer):

    class Meta:
        model = LuxuryDestinationProperty
        exclude = ('last_updated_date', 'created_date')


class LuxuryDestinationTransportSerializer(serializers.ModelSerializer):

    class Meta:
        model = LuxuryDestinationTransport
        exclude = ('last_updated_date', 'created_date')


class AllAboutDestinationSerializer(serializers.ModelSerializer):

    class Meta:
        model = AllAboutDestination
        exclude = ('last_updated_date', 'created_date')


class CityGallerySerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('image'), UploadedFile):
            data.pop('image', None)

        return super().to_internal_value(data)

    class Meta:
        model = CityGallery
        exclude = ('last_updated_date', 'created_date')


class EssentialThingsToDoSerializer(serializers.ModelSerializer):

    tags = serializers.ListField(default=[])

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        tag_ids = data.pop('tags', [])
        if len(tag_ids):
            data['tags'] = [i.strip() for i in tag_ids[0].split(',') if i]
        else:
            data['tags'] = []

        if not isinstance(data.get('image'), UploadedFile):
            data.pop('image', None)

        return super().to_internal_value(data)

    class Meta:
        model = EssentialThingsToDo
        exclude = ('last_updated_date', 'created_date')

    def create(self, validated_data):
        tags_ids = validated_data.pop('tags', [])
        tags_ids = tags_ids[0] if len(tags_ids) else tags_ids
        tags = ThingsToDoTag.objects.filter(pk__in=tags_ids)
        obj = EssentialThingsToDo.objects.create(**validated_data)

        for tag in tags:
            if not EssentialThingsTags.objects.filter(things_to_do_tag=tag, essential_things_to_do=obj).exists():
                EssentialThingsTags.objects.create(things_to_do_tag=tag, essential_things_to_do=obj)

        return obj

    def update(self, instance, validated_data):
        obj = super().update(instance=instance, validated_data=validated_data)
        tags_ids = validated_data.pop('tags', [])
        tags_ids = tags_ids[0] if len(tags_ids) else tags_ids
        if tags_ids:
            EssentialThingsTags.objects.filter(essential_things_to_do=instance).delete()

            tags = ThingsToDoTag.objects.filter(pk__in=tags_ids)
            for tag in tags:
                EssentialThingsTags.objects.create(things_to_do_tag=tag, essential_things_to_do=instance)

        return obj


class EssentialThingsTagsSerializer(serializers.ModelSerializer):

    class Meta:
        model = EssentialThingsTags
        exclude = ('last_updated_date', 'created_date')


class RealEstateIndexSerializer(serializers.ModelSerializer):
    class Meta:
        model = RealEstateIndex
        exclude = ('last_updated_date', 'created_date')


class AverageRentalYieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = AverageRentalYield
        exclude = ('last_updated_date', 'created_date')


class PropertyAppreciationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyAppreciation
        exclude = ('last_updated_date', 'created_date')


class PriceToRentRatioSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceToRentRatio
        exclude = ('last_updated_date', 'created_date')


# Readonly Serializers
class CountryReadOnlySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        exclude = ('created_date', 'last_updated_date')


class StateReadOnlySerializer(serializers.ModelSerializer):
    class Meta:
        model = State
        exclude = ('created_date', 'last_updated_date')


class CityReadOnlySerializer(serializers.ModelSerializer):
    country_id = CountryReadOnlySerializer(read_only=True)
    state_id = StateReadOnlySerializer(read_only=True)

    class Meta:
        model = City
        exclude = ('created_date', 'last_updated_date')


class EssentialThingsToDoReadOnlySerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = EssentialThingsToDo
        exclude = ('last_updated_date', 'created_date')

    def get_tags(self, obj):
        try:
            data = ThingsToDoTag.objects.filter(pk__in=obj.essentialthingstags_set.all().values_list('things_to_do_tag_id', flat=True))
            return ThingsToDoTagSerializer(data, many=True).data
        except:
            return []


class PropertyReadOnlySerializer(serializers.ModelSerializer):

    class Meta:
        model = Property
        fields = ('id', 'title', 'property_type_id')


class LuxuryDestinationPropertyReadOnlySerializer(serializers.ModelSerializer):

    property = PropertyReadOnlySerializer(read_only=True)

    class Meta:
        model = LuxuryDestinationProperty
        exclude = ('last_updated_date', 'created_date')


class LuxuryDestinationTransportReadOnlySerializer(serializers.ModelSerializer):
    transportation_type = TransportationTypeSerializer(read_only=True)

    class Meta:
        model = LuxuryDestinationTransport
        exclude = ('last_updated_date', 'created_date')


class EssentialThingsTagsReadOnlySerializer(serializers.ModelSerializer):
    things_to_do_tag = ThingsToDoTagSerializer(read_only=True)

    class Meta:
        model = EssentialThingsTags
        exclude = ('last_updated_date', 'created_date')


class LuxuryDestinationReadOnlySerializer(serializers.ModelSerializer):
    city_gallery_images_count = serializers.SerializerMethodField(read_only=True)
    city = CityReadOnlySerializer(read_only=True)
    weather_type = WeatherTypeSerializer(read_only=True)

    luxury_destination_properties = serializers.SerializerMethodField()
    luxury_destination_transport = serializers.SerializerMethodField()
    all_about_destination = serializers.SerializerMethodField()
    city_gallery = serializers.SerializerMethodField()
    essential_things_to_do = serializers.SerializerMethodField()
    essential_things_tags = serializers.SerializerMethodField()
    real_estate_index = serializers.SerializerMethodField()
    average_rental_yield = serializers.SerializerMethodField()
    property_appreciation = serializers.SerializerMethodField()
    price_to_rent_ratio = serializers.SerializerMethodField()

    class Meta:
        model = LuxuryDestination
        exclude = ('last_updated_date', 'created_date')

    def get_city_gallery_images_count(self, obj):
        return obj.citygallery_set.all().count()

    def get_luxury_destination_properties(self, obj):
        try:
            return LuxuryDestinationPropertyReadOnlySerializer(obj.luxurydestinationproperty_set.all(), many=True).data
        except:
            return []

    def get_luxury_destination_transport(self, obj):
        try:
            return LuxuryDestinationTransportReadOnlySerializer(obj.luxurydestinationtransport_set.all(), many=True).data
        except Exception:
            return []

    def get_all_about_destination(self, obj):
        try:
            return AllAboutDestinationSerializer(obj.allaboutdestination_set.all(), many=True).data
        except Exception as e:
            return []

    def get_city_gallery(self, obj):
        try:
            return CityGallerySerializer(obj.citygallery_set.all(), many=True).data
        except:
            return []

    def get_essential_things_to_do(self, obj):
        try:
            return EssentialThingsToDoReadOnlySerializer(obj.essentialthingstodo_set.all(), many=True).data
        except:
            return []

    def get_essential_things_tags(self, obj):
        try:
            data = EssentialThingsTags.objects.filter(essential_things_to_do__in=obj.essentialthingstodo_set.all())
            return EssentialThingsTagsReadOnlySerializer(data, many=True).data
        except:
            return []

    def get_real_estate_index(self, obj):
        try:
            return RealEstateIndexSerializer(obj.realestateindex_set.all(), many=True).data
        except:
            return []

    def get_average_rental_yield(self, obj):
        try:
            return AverageRentalYieldSerializer(obj.averagerentalyield_set.all(), many=True).data
        except:
            return []

    def get_property_appreciation(self, obj):
        try:
            return PropertyAppreciationSerializer(obj.propertyappreciation_set.all(), many=True).data
        except:
            return []

    def get_price_to_rent_ratio(self, obj):
        try:
            return PriceToRentRatioSerializer(obj.pricetorentratio_set.all(), many=True).data
        except:
            return []
