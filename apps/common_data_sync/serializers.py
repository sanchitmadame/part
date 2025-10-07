import json

from rest_framework import serializers

from apps.common_data_sync.models import ExternalSystem, ExternalSystemWebhookRegistration, ExternalSystemWebhookEvent, \
    SyncJob, SyncJobExecution, EntitySyncQueue, AdapterLog
from apps.common.crypto.fernet import fernet

class ExternalSystemInputSerializer(serializers.Serializer):
    system_name = serializers.CharField(required=True, max_length=100)
    system_type = serializers.CharField(required=True, max_length=50)
    adapter_name = serializers.CharField(required=True, max_length=100)
    configuration_details = serializers.DictField(required=True)
    
class ExternalSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalSystem
        fields = ['system_name', 'system_type', 'configuration_details','adapter_name',"capabilities"]
        read_only_fields = ['id', 'system_uuid']

    def validate_configuration_details(self, config_data):
        encrypted_data = fernet.encrypt(json.dumps(config_data))
        key_name = next(iter(config_data.keys()))
        return {
            key_name: encrypted_data
        }
    
    def create(self, validated_data):
        return  ExternalSystem.objects.create(**validated_data)
        

class ExternalSystemWebhookRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalSystemWebhookRegistration
        fields = [
            'external_system',
            'target_url',
            'subscribed_events',
            'external_webhook_id',
            'secret_key_digest',
            'status',
            'last_validated_at',
            'notes'
        ]
        read_only_fields = ['id', 'registration_uuid', 'status', 'last_validated_at']

    def create(self, validated_data):
        """
        Called when saving the webhook registration after successful external system registration.
        """
        return ExternalSystemWebhookRegistration.objects.create(**validated_data)


class ExternalSystemWebhookEventInputSerializer(serializers.Serializer):
    external_system = serializers.PrimaryKeyRelatedField(
        queryset=ExternalSystem.objects.all(),
        required=True,
        help_text="ID of the external system that sent this event"
    )
    registration = serializers.PrimaryKeyRelatedField(
        queryset=ExternalSystemWebhookRegistration.objects.all(),
        required=True,
        help_text="ID of the webhook registration this event belongs to"
    )
    payload = serializers.JSONField(
        required=True,
        help_text="The actual data payload of the webhook event"
    )

class ExternalSystemWebhookEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalSystemWebhookEvent
        fields = '__all__'
        read_only_fields = [
            'id',
            'event_uuid',
            'received_at',
            'processed_at',
            'retry_count',
        ]
            
    def create(self, validated_data):
        return ExternalSystemWebhookEvent.objects.create(**validated_data)


class SyncJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncJob
        fields = '__all__'
        read_only_fields = [
            'id',
            'job_uuid',
            'last_successful_run_at',
            'next_scheduled_run_at',
        ]


class SyncJobExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncJobExecution
        fields = '__all__'
        read_only_fields = [
            'id',
            'execution_uuid',
            'triggered_at',
        ]



class EntitySyncQueueSerializer(serializers.ModelSerializer):
    class Meta:
        model = EntitySyncQueue
        fields = '__all__'
        read_only_fields = [
            'id',
            'queue_item_uuid',
            'retry_count',
            'last_attempt_at',
            'created_at',
            'updated_at',
        ]



class AdapterLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdapterLog
        fields = '__all__'
        read_only_fields = [
            'id',
            'log_uuid',
            'timestamp',
            'created_at',
            'updated_at',
        ]
