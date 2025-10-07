from django.core.files.uploadedfile import InMemoryUploadedFile
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyManager
from apps.properties.serializers import PropertyManagerSerializerWithProperty, PropertyManagerWriteSerializer


class PropertyManagerView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            property_manager_id = request.query_params.get('property_manager_id')
            if property_manager_id:
                prop_mgr = PropertyManager.objects.get(id=property_manager_id)
                serializer = PropertyManagerSerializerWithProperty(prop_mgr)
            else:
                prop_mgrs = PropertyManager.objects.all().order_by('-id')
                serializer = PropertyManagerSerializerWithProperty(prop_mgrs, many=True)

            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def post(self, request,):
        try:
            if PropertyManager.objects.filter(property_id=request.data.get("property_id")).exists():
                return Response(util.error(self, 'PropertyManager for this property already exists.'), status=400)

            serializer = PropertyManagerWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'PropertyManager created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            property_manager_id = request.query_params.get('property_manager_id')
            if not property_manager_id:
                raise Exception('Required query-param: property_manager_id.')

            data = request.data.copy()
            if not isinstance(data.get('profile_image'), InMemoryUploadedFile):
                data.pop('profile_image', None)

            prop_mgr = PropertyManager.objects.get(id=property_manager_id)
            serializer = PropertyManagerWriteSerializer(data=data, instance=prop_mgr, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'PropertyManager updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except PropertyManager.DoesNotExist:
            return Response(util.error(self, "PropertyManager does not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            property_manager_id = request.query_params.get('property_manager_id')
            if not property_manager_id:
                raise Exception('Required query-param: property_manager_id.')

            PropertyManager.objects.get(id=property_manager_id).delete()
            return Response(util.success(self, "Property Manager deleted successfully."))
        except PropertyManager.DoesNotExist:
            return Response(util.error(self, "PropertyManager does not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
