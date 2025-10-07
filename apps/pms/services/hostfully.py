from django.db import transaction

from ..helpers.decorator import save_received_event
from ..webhook.hostfully.webhook_actions import WebHookActions
from ...common.helpers.response import CustomResponse
from ...common.helpers.CloudWatch.formatters import CustomLogger
from ...common.helpers.custom_exception import CustomAPIException
from ..serializers.pms_system import PmsSystemSerializer


class HostfullyWebhookActions:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()
    create_pms_system_serializer_class = PmsSystemSerializer

    def __init__(self, _request):
        self._request = _request

    @save_received_event(event_action="property_create", pms_system_name="Hostfully")
    def create_new_property(self):
        try:
            data = self._request.data
            print(data)
            return HostfullyWebhookActions.cust_response.success_response(data, "property added", 201)


        except CustomAPIException as ce:
            return HostfullyWebhookActions.cust_response.error_response({}, ce.detail["message"], ce.status_code)

        except Exception as e:
            HostfullyWebhookActions.custom_logger.log_error(self._request, e, service_name="PartmentRental")
            return HostfullyWebhookActions.cust_response.error_response({}, str(e), 500)