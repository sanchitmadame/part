from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from ..serializers.pms_system import PmsSystemSerializer
from ..services.pms_system import PmsSystemActions


class PmsSystemView(viewsets.ModelViewSet):
    permission_classes = [AllowAny]

    def register_pms_system(self, request):
        """
        :param request:
        :return: json
        """
        pms_obj = PmsSystemActions(request)
        return pms_obj.register_pms_system()