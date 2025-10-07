from django.db import transaction

from ..webhook.hostfully.webhook_actions import WebHookActions
from ...common.helpers.response import CustomResponse
from ...common.helpers.CloudWatch.formatters import CustomLogger
from ...common.helpers.custom_exception import CustomAPIException
from ..serializers.pms_system import PmsSystemSerializer
from apps.pms.config import dev as DEV

class PmsSystemActions:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()
    create_pms_system_serializer_class = PmsSystemSerializer

    def __init__(self, _request):
        self._request = _request


    def register_pms_system(self):
        try:
            data = self._request.data
            with transaction.atomic():  # Start database transaction
                serializer = PmsSystemSerializer(data=data)
                if not serializer.is_valid():
                    return PmsSystemActions.cust_response.error_response({}, serializer.errors, 400)
                pms_system = serializer.save()
                payload = {
                    "agencyUid": "2da5f9fe-4bfc-4367-a30c-28aaad9f1a7c",
                    "webhookType": "POST_JSON",
                    "eventType": "NEW_PROPERTY",
                    "callbackUrl": f"{DEV.NGROK}/api/v3/pms/hostfully/create-property/",
                    "objectUid": "2da5f9fe-4bfc-4367-a30c-28aaad9f1a7c",
                    "creatorIdentifier": "creating event by ravi for rental app testing property add"
                }
                pms_system.save()
                WebHookActions.create_webhook(payload)
            return PmsSystemActions.cust_response.success_response({}, "Pms System Registered Successfully", 201)

        except CustomAPIException as ce:
            return PmsSystemActions.cust_response.error_response({}, ce.detail["message"], ce.status_code)

        except Exception as e:
            PmsSystemActions.custom_logger.log_error(self._request, e, service_name="PartmentRental")
            return PmsSystemActions.cust_response.error_response({}, str(e), 500)