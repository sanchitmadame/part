from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.accounts.authentication import CustomJWTAuthentication
from apps.common_data_sync.service import ExternalSystemViewActions, GenericWebhookIngressViewAction


class ExternalSystemView(viewsets.ModelViewSet):

    # authentication_classes = [CustomJWTAuthentication]
    # permission_classes = [IsAuthenticated]

    def register_pms_system(self, request):
        """
               :param request:
               :return: json
               """
        ext_sys = ExternalSystemViewActions(request)
        return ext_sys.create_external_system()


class GenericWebhookIngressView(viewsets.ModelViewSet):
    """
    A single, generic, and robust entry point for ALL incoming webhooks.
    Follows the same structure as other API views while maintaining webhook-specific functionality.
    """
    # authentication_classes = [CustomJWTAuthentication]
    # permission_classes = [IsAuthenticated]

    def webhook_ingress(self, request, adapter_name):
        print(f"Received webhook for adapter: {adapter_name}")
        print(f"Request data: {request.data}")
        """
        Handles incoming POST requests from external systems.
        Args:
            request: The Django request object
            adapter_name: The unique name of the adapter from URL (e.g., 'hostfully', 'stripe')
        """
        event_actions = GenericWebhookIngressViewAction(request, adapter_name)
        return event_actions.incoming_webhook()