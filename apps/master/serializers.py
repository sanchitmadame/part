import base64
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from apps.master.image_compress import compress_image
from apps.master.models import (
    Country, State, City, Amenities, Specification, UtilityCategory, FAQCategory, FAQAnswer, Banner,
    RoleMasterCategory, RoleMaster, SharePattern, Occasion, RelationShip, HomeBanner, InvestorsLogo, LeadType,
    WebsiteLead, ContUsQueType, ContactUs, OfficeAddressMaster
)



class CountrySerializers(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = "__all__"


class StateSerializers(serializers.ModelSerializer):
    country_slug = serializers.CharField(read_only=True, source="country_id.slug")

    class Meta:
        model = State
        fields = "__all__"


class CitySerializers(serializers.ModelSerializer):
    country_slug = serializers.CharField(read_only=True, source="country_id.slug")
    state_slug = serializers.CharField(read_only=True, source="state_id.slug")

    class Meta:
        model = City
        fields = "__all__"


class AmenitiesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenities
        fields = '__all__'

    def to_internal_value(self, data):
        new_data = data.copy()
        try:
            img_icon = new_data['icon']
            img_format, img_str = img_icon.split(';base64,')
            ext = img_format.split('/')[-1]
            new_data['icon'] = ContentFile(base64.b64decode(img_str), name=f'{data.get("name")}_icon.{ext}')
        except Exception as e:
            pass
        return super().to_internal_value(new_data)


class SpecificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specification
        fields = '__all__'

    def to_internal_value(self, data):
        new_data = data.copy()
        try:
            img_icon = new_data['icon']
            img_format, img_str = img_icon.split(';base64,')
            ext = img_format.split('/')[-1]
            if self.instance:
                file_name = f'{self.instance.specification_name}_icon.{ext}'
            else:
                file_name = f'{new_data["specification_name"]}_icon.{ext}'
            new_data['icon'] = ContentFile(base64.b64decode(img_str), name=file_name)
        except Exception as e:
            new_data.pop('icon', None)
        return super().to_internal_value(new_data)


class UtilityCategorySerializers(serializers.ModelSerializer):
    class Meta:
        model = UtilityCategory
        fields = '__all__'


class FAQCategorySerializer(serializers.ModelSerializer):
    fans = serializers.SerializerMethodField()
    qua_ans = serializers.SerializerMethodField()

    class Meta:
        model = FAQCategory
        fields = '__all__'

    @staticmethod
    def get_fans(obj):
        fans = obj.faqanswer_set.filter(is_display=True,is_active=True).order_by('position')[:4]
        serializer = FAQAnswerSerializer(fans,many=True).data
        return serializer

    @staticmethod
    def get_qua_ans(obj):
        fans = obj.faqanswer_set.filter(is_active=True).order_by('position')
        serializer = FAQAnswerSerializer(fans, many=True).data
        return serializer

class FAQAnswerSerializer(serializers.ModelSerializer):
    category_status = serializers.CharField(read_only=True, source="category_id.is_active")

    class Meta:
        model = FAQAnswer
        fields = '__all__'

    @staticmethod
    def is_valid_position(position, category, faq_ans_id=None):
        if position:
            if faq_ans_id:
                if FAQAnswer.objects.filter(category_id=category, position=position).exclude(id=faq_ans_id).exists():
                    raise Exception('Position is already used.')
            else:
                if FAQAnswer.objects.filter(category_id=category, position=position):
                    raise Exception('Position is already used.')


class BannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banner
        fields = '__all__'


class RoleMasterCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RoleMasterCategory
        fields = '__all__'


class RoleMasterSerializer(serializers.ModelSerializer):
    role_master_category_name = serializers.CharField(read_only=True,
                                                      source="role_master_category_id.role_master_category_name")

    class Meta:
        model = RoleMaster
        fields = '__all__'


class SharePatternSerializer(serializers.ModelSerializer):
    class Meta:
        model = SharePattern
        fields = '__all__'


class OccasionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Occasion
        fields = "__all__"

    # def validate_occasion_name(self, value):
    #     if Occasion.objects.filter(occasion_name=value).exists():
    #         raise serializers.ValidationError("Occasion name already exists.")
    #     return value

    def create(self, validated_data):
        if Occasion.objects.filter(occasion_name__iexact=validated_data['occasion_name'].strip()):
            raise serializers.ValidationError({"occasion_name": "Occasion name already exists."})
        validated_data['occasion_name'] = validated_data['occasion_name'].strip().title()
        return Occasion.objects.create(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('occasion_name'):
            if Occasion.objects.filter(occasion_name__iexact=validated_data['occasion_name'].strip()).exclude(pk=instance.id):
                raise serializers.ValidationError({"occasion_name": "Occasion name already exists."})
            else:
                validated_data['occasion_name'] = validated_data['occasion_name'].strip().title()

        return super().update(instance=instance, validated_data=validated_data)


class RelationShipSerializer(serializers.ModelSerializer):
    class Meta:
        model = RelationShip
        fields = '__all__'

    def create(self, validated_data):
        if RelationShip.objects.filter(relationship_name=validated_data['relationship_name']).exists():
            raise serializers.ValidationError({"relationship_name": "Relationship name already exists."})

        return RelationShip.objects.create(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('relationship_name'):
            if RelationShip.objects.filter(relationship_name__iexact=validated_data['relationship_name'].strip()).exclude(pk=instance.id):
                raise serializers.ValidationError({"relationship_name": "Relationship name already exists."})
            else:
                validated_data['relationship_name'] = validated_data['relationship_name'].strip().title()

        return super().update(instance=instance, validated_data=validated_data)


class HomeBannerSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('file'), UploadedFile):
            data.pop('file', None)

        return super().to_internal_value(data)

    class Meta:
        model = HomeBanner
        fields = '__all__'


class InvestorsLogoSerializer(serializers.ModelSerializer):

    def to_internal_value(self, data):
        if hasattr(data, '_mutable'):
            data._mutable = True

        if not isinstance(data.get('icon'), UploadedFile):
            data.pop('icon', None)

        return super().to_internal_value(data)

    # def create(self, validated_data):
    #     icon_file = validated_data.get('icon')
    #
    #     # Compress the icon image if it exists
    #     if icon_file:
    #         compressed_image = compress_image(icon_file)
    #         if compressed_image:
    #             # Replace the original image with the compressed one
    #             validated_data['icon'] = ContentFile(compressed_image, name=icon_file.name)
    #
    #     return super().create(validated_data)

    class Meta:
        model = InvestorsLogo
        fields = '__all__'


class LeadTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = LeadType
        fields = '__all__'


class WebsiteLeadSerializer(serializers.ModelSerializer):
    lead_type_name = serializers.CharField(read_only=True, source="lead_type.title")
    class Meta:
        model = WebsiteLead
        fields = '__all__'

    @staticmethod
    def is_record_exists(email):
        if WebsiteLead.objects.filter(email=email).exists():
            raise Exception("already exists.".title())


class ContUsQueTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = ContUsQueType
        fields = '__all__'


class ContactUsSerializer(serializers.ModelSerializer):
    que_type = serializers.CharField(read_only=True, source="cont_us_que_type.title")

    class Meta:
        model = ContactUs
        fields = '__all__'


class OfficeAddressMasterSerializer(serializers.ModelSerializer):

    class Meta:
        model = OfficeAddressMaster
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        try:
            data['longitude'] = str(Decimal(repr(instance.longitude)))
            data['latitude'] = str(Decimal(repr(instance.latitude)))
        except:
            pass
        return data
