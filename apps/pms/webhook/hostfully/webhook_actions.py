import requests
from apps.pms.config import dev as DEV
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException
from apps.pms.models import PmsSystem
from apps.pms.serializers.webhook import PmsWebhookRegistrationSerializer

ENV = DEV
webhook_url = ENV.WEBHOOK_URL


class WebHookActions:

    cust_response = CustomResponse()
    custom_logger = CustomLogger()


    @staticmethod
    def create_webhook(payload):
        try:
            payload = {
                "agencyUid": ENV.AGENCY_UID,
                "webhookType": "POST_JSON",
                "eventType": payload.get('eventType'),
                "callbackUrl": payload.get('callbackUrl'),
                "objectUid": payload.get('objectUid'),
                "creatorIdentifier": payload.get('creatorIdentifier')
            }
            headers = {
                "accept": "*/*",
                "content-type": "application/json",
                "X-HOSTFULLY-APIKEY": ENV.HOSTFULLY_API_KEY

            }

            response = requests.post(webhook_url, json=payload, headers=headers)
            response = response.json()
            hostfully_pms = PmsSystem.objects.filter(name="Hostfully").first()
            if response.get('webhook'):
                data = {
                    "pms_system": str(hostfully_pms.pms_system_id),
                    "target_url": response['webhook'].get('callbackUrl'),
                    "subscribed_events": response['webhook'].get('eventType'),
                    "pms_webhook_id": response['webhook'].get('uid'),
                    "status": "active"
                }
                serializer = PmsWebhookRegistrationSerializer(data=data)
                if serializer.is_valid():
                    serializer.save()
                else:
                    print(serializer.errors)
        except Exception as e:
            WebHookActions.custom_logger.log_error(str(e), service_name="PartmentRentalWebhook")
            raise CustomAPIException("Something went wrong in Webhook Create", 500)
