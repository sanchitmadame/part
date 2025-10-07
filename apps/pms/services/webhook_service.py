from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse
from apps.common_data_sync.models import ExternalSystem
from apps.common_data_sync.registry import get_adapter
from apps.common_data_sync.serializers import ExternalSystemWebhookRegistrationSerializer


class PmsWebhookActions:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()

    def __init__(self, request):
        self._request = request


    def register_webhook(self):
        try:
            pms_system = self._request.data.get("pms_system", "").lower()
            if not pms_system:
                return PmsWebhookActions.cust_response.error_response({}, "Missing 'pms_system'", 400)

            adapter = get_adapter(pms_system)
            webhook_response, success, handled = adapter.register_webhook_on_pms(self._request.data)

            if success and handled:
                return self._handle_success(pms_system, webhook_response)
            elif not success and handled:
                return webhook_response  # already formatted error_response
            else:
                return PmsWebhookActions.cust_response.error_response({}, str(webhook_response), 500)

        except Exception as e:
            PmsWebhookActions.custom_logger.log_error(self._request, e, service_name="CommonDataSync")
            return PmsWebhookActions.cust_response.error_response({}, str(e), 500)


    def _handle_success(self, pms_system, webhook_response_obj):
        webhook_response = webhook_response_obj.__dict__
        external_system = ExternalSystem.objects.filter(adapter_name=pms_system).first()

        if not external_system:
            return PmsWebhookActions.cust_response.error_response({}, f"No ExternalSystem found for {pms_system}", 400)

        data = {
            "external_system": external_system.id,
            "target_url": webhook_response.get("callback_url"),
            "external_webhook_id": webhook_response.get("uid"),
            "subscribed_events": webhook_response.get("event_type"),
            "secret_key_digest": webhook_response.get("secret_key_digest"),
            "notes": webhook_response.get("notes", "Registered via webhook create flow"),
            "status": webhook_response.get("status", "Pending_Verification"),
            "last_validated_at": None
        }

        serializer = ExternalSystemWebhookRegistrationSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return PmsWebhookActions.cust_response.success_response(
                webhook_response,
                "Webhook registered successfully",
                201
            )
        else:
            return PmsWebhookActions.cust_response.error_response({}, serializer.errors, 400)


