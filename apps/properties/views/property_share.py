from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyShare
from apps.properties.serializers import PropertyShareDetailsSerializer, PropertyShareWriteSerializer


class PropertyShareView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            property_share = PropertyShare.objects.get(property_id=property_id)
            property_share_data = PropertyShareDetailsSerializer(property_share).data
            return Response(util.success(self, property_share_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            prop_share = PropertyShare.objects.get(property_id=property_id)
            serializer = PropertyShareWriteSerializer(data=request.data, instance=prop_share, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "PropertyShare updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except PropertyShare.DoesNotExist:
            return Response(util.error(self, "PropertyShare does not exist."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
