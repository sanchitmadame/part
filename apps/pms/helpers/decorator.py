from functools import wraps
from django.utils.timezone import now
from rest_framework.response import Response

from apps.pms.models.pms_system import PmsSystem
from apps.pms.models.webhook import PmsWebhookEventsReceived, PmsWebhookRegistration
from apps.pms.serializers.webhook import PmsWebhookEventsReceivedSerializer


def save_received_event(event_action: str, pms_system_name: str = None):
    """
    A reusable decorator to log PMS webhook events.
    Params:
        - event_action: str (e.g., 'property_create', 'booking_cancel')
        - pms_system_name: Optional str (e.g., 'Hostfully', 'Guesty')
    """

    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            response = func(self, *args, **kwargs)

            try:
                data = self._request.data
                status_code = getattr(response, 'status_code', 500)

                # Get FK references dynamically
                pms_system,webhook_register = None, None

                if pms_system_name:
                    pms_system = PmsSystem.objects.get(name=pms_system_name).pms_system_id
                    webhook_register = PmsWebhookRegistration.objects.get(pms_system = pms_system, subscribed_events=data.get('event_type')).registration_id

                serializer = PmsWebhookEventsReceivedSerializer(data={
                    "pms_system": pms_system.id,  # or instance if using nested serializer
                    "registration": webhook_register.id,
                    "payload": data,
                    "event_type_detected": data.get("event_type"),
                    "status": "success" if 200 <= status_code < 300 else "failed",
                    "entity_reference_id": data.get("property_uid")
                })

                serializer.is_valid(raise_exception=True)
                serializer.save()
            except Exception as e:
                pass

            return response

        return wrapper
    return decorator


