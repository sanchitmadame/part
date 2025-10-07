from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.serializers import AuthUserSerializer
from apps.master import util
from apps.properties.models import PropertyPurchaseLead
from apps.properties.serializers import PropertyAllSerializers
from django.contrib.auth import get_user_model

User = get_user_model()


class NewBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        try:
            obj_purchaselead = PropertyPurchaseLead.objects.exclude(purchase_status=0).exclude(purchase_status=1)
            obj_users = User.objects.filter(
                user_id__in=obj_purchaselead.values_list('user', flat=True).distinct())
            serializer_users = AuthUserSerializer(obj_users, many=True).data
            return Response(util.success(self, serializer_users))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request, format=None):
        try:
            data = request.data
            i_user_id = data.get("user_id")
            obj_properties = []
            obj_user = User.objects.get(user_id=i_user_id)
            obj_purchaselead = PropertyPurchaseLead.objects.filter(user=obj_user, purchase_status=2)
            for purchase_lead in obj_purchaselead:
                property_id = purchase_lead.property_id
                obj_properties.append(property_id)

            serializers_property = PropertyAllSerializers(obj_properties, many=True).data
            return Response(util.success(self, serializers_property))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))
