from rest_framework import serializers
from apps.pms.models.webhook import PmsWebhookRegistration, PmsWebhookEventsReceived


class PmsWebhookRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PmsWebhookRegistration
        fields = [
            'pms_system',
            'target_url',
            'subscribed_events',
            'pms_webhook_id',
            'status'
        ]

    def create(self, validated_data):
        """Custom create with automatic UID generation"""
        return super().create(validated_data)



class PmsWebhookEventsReceivedSerializer(serializers.ModelSerializer):
    class Meta:
        model = PmsWebhookEventsReceived
        fields = '__all__'
        read_only_fields = ['event_id', 'received_at']