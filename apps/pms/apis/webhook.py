from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from apps.common_data_sync.registry import get_adapter
from ..serializers.webhook import PmsWebhookRegistrationSerializer
from ..services.webhook_service import PmsWebhookActions



class PmsWebhookView(viewsets.ModelViewSet):
    # authentication_classes = [CustomJWTAuthentication]
    # permission_classes = [IsAuthenticated]


    def register_webhook(self, request):
        """
               :param request:
               :return: json
               """
        webhook_obj = PmsWebhookActions(request)
        return webhook_obj.register_webhook()






@method_decorator(csrf_exempt, name='dispatch')
class PmsWebhookViewSet(viewsets.GenericViewSet):


    """
    Webhook endpoints following the document's architecture
    """
    permission_classes = [AllowAny]
    webhook_register_serializer_class = PmsWebhookRegistrationSerializer


    def register(self, _request):
        """
        Webhook registration endpoint
        """
        try:
            adapter = get_adapter(_request.data.get('pms_system'))
            result = adapter.register_webhook(
                _request.data
            )
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )