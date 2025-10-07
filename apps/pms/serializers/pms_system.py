import uuid

from rest_framework import serializers
from ..models.pms_system import PmsSystem
from ...common.helpers.custom_exception import CustomAPIException


class PmsSystemSerializer(serializers.ModelSerializer):

    class Meta:
        model = PmsSystem
        fields = [
            'name',
            'api_base_url',
            'authentication_type',
            'adapter_configuration_details'
        ]

    def validate_name(self, value):
        pms = PmsSystem.objects.filter(name=value).exists()
        if pms:
            raise CustomAPIException(f"{value} pms system is already exists", 400)
        return value


    def create(self, validated_data):
        """
        Custom create method to handle PMS system registration
        with additional validation and processing
        """
        auth_type = validated_data.get('authentication_type')
        config_details = validated_data.get('adapter_configuration_details', {})

        if auth_type == 'OAUTH2':
            if not config_details.get('client_id'):
                raise serializers.ValidationError({
                    'adapter_configuration_details': 'client_id is required for OAuth2'
                })

        elif auth_type == 'API_KEY':
            if not config_details.get('api_key'):
                raise serializers.ValidationError({
                    'adapter_configuration_details': 'api_key is required for API_KEY auth'
                })

        pms_system = PmsSystem.objects.create(
            pms_system_id=uuid.uuid4(),
            **validated_data
        )

        return pms_system

    def to_representation(self, instance):
        """
        Customize the response format
        """
        representation = super().to_representation(instance)
        representation['id'] = str(instance.id)  # Convert UUID to string
        return representation