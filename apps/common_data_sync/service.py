# Standard library imports
from django.db import transaction
from rest_framework import serializers

from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException
from apps.common.helpers.response import CustomResponse
from apps.common_data_sync.models import (
    ExternalSystem,
    ExternalSystemStatus,
    ExternalSystemWebhookEvent,
)
from apps.common_data_sync.serializers import (
    ExternalSystemInputSerializer,
    ExternalSystemSerializer,
    ExternalSystemWebhookEventInputSerializer,
    ExternalSystemWebhookEventSerializer,
)


class ExternalSystemViewActions:

    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, _request):
        self._request = _request

    def create_external_system(self):
        try:
            input_serializer = ExternalSystemInputSerializer(data=self._request.data)
            input_serializer.is_valid(raise_exception=True)

            serializer = ExternalSystemSerializer(data=self._request.data)
            if serializer.is_valid():
                with transaction.atomic():
                    serializer.save()

                return ExternalSystemViewActions.cust_response.success_response(
                    {}, "External system created successfully", status_code=201
                )
            return ExternalSystemViewActions.cust_response.error_response(
                {}, serializer.errors, status_code=400
            )
        except serializers.ValidationError as ve:
            # Handle validation errors from serializer
            return ExternalSystemViewActions.cust_response.error_response(
                {}, ve.detail, status_code=400
            )

        except CustomAPIException as ce:
            return ExternalSystemViewActions.cust_response.error_response(
                {}, ce.detail["message"], status_code=500
            )

        except Exception as e:
            ExternalSystemViewActions.custom_logger.log_error(
                e, service_name="ExternalSystem"
            )
            return ExternalSystemViewActions.cust_response.error_response(
                {}, str(e), status_code=500
            )


class GenericWebhookIngressViewAction:
    __slots__ = ["_request", "_adapter_name"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, request, adapter_name):
        self._request = request
        self._adapter_name = adapter_name

    def incoming_webhook(self):

        # 1. Identify the External System
        try:
            ExternalSystem.objects.get(
                adapter_name__iexact=self._adapter_name, is_active=True
            )
        except ExternalSystem.DoesNotExist:
            return GenericWebhookIngressViewAction.cust_response.error_response(
                {}, "External system not found or inactive", status_code=404
            )

        # 2. Extract Data and Log the Event
        try:
            # Prepare data for the webhook event
            payload = self._request.data.get("payload", {})

            input_serializer = ExternalSystemWebhookEventInputSerializer(
                data=self._request.data
            )
            input_serializer.is_valid(raise_exception=True)

            webhook_data = {
                "external_system": self._request.data.get("external_system"),
                "registration": self._request.data.get("registration"),
                "payload": payload,
                "event_type_detected": payload.get("event_type"),
                "entity_reference_id": payload.get("property_uid"),
                "deduplication_key": self._request.data.get("deduplication_key"),
                "is_signature_verified": self._request.data.get(
                    "is_signature_verified", False
                ),
                "processing_notes": self._request.data.get("processing_notes", ""),
            }
            serializer = ExternalSystemWebhookEventSerializer(data=webhook_data)
            if serializer.is_valid():

                with transaction.atomic():
                    serializer.save()

                return GenericWebhookIngressViewAction.cust_response.success_response(
                    {}, "Webhook received and queued for processing", status_code=200
                )
            return GenericWebhookIngressViewAction.cust_response.error_response(
                {}, serializer.errors, status_code=400
            )
        except serializers.ValidationError as ve:
            return GenericWebhookIngressViewAction.cust_response.error_response(
                {}, ve.detail, status_code=400
            )
        except Exception as e:
            GenericWebhookIngressViewAction.custom_logger.log_error(
                e, service_name="GenericWebhookIngress"
            )
            return GenericWebhookIngressViewAction.cust_response.error_response(
                {}, str(e), status_code=500
            )
