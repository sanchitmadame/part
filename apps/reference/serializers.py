from apps.master.models import State, City
from rest_framework import serializers

from .models import Country, Currency, NotificationType, ConsentType, Persona, Profile, AccountRole

from .models import (
    AddressType,
)


class PersonaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Persona
        fields = "__all__"
        ref_name = "ReferencePersonaSerializer"


class ProfileSerializer(serializers.ModelSerializer):
    persona = PersonaSerializer(read_only=True)

    class Meta:
        model = Profile
        fields = "__all__"


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = "__all__"


class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = "__all__"


class AddressTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AddressType
        fields = "__all__"


class NotificationTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationType
        fields = "__all__"


class ConsentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentType
        fields = "__all__"

class AccountRoleSerializer(serializers.ModelSerializer):
    persona = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = AccountRole
        fields = ['account_role_id', 'display_name', 'description', 'persona', 'created_at', 'updated_at']
        ref_name = "ReferenceAccountRoleSerializer"


class StateSerializer(serializers.ModelSerializer):
    class Meta:
        model = State
        fields = '__all__'

class CitySerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = '__all__'
