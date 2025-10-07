from rest_framework import serializers
from apps.rental.models import ContactUsRentalDetails

class ContactUsDetailsSerializer(serializers.ModelSerializer):

    class Meta:
        model = ContactUsRentalDetails
        fields = '__all__'

