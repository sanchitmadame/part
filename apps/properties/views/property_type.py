from django.core.files.uploadedfile import InMemoryUploadedFile
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import PropertyType
from apps.properties.serializers import PropertyTypeSerializers


class PropertyTypeView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

    def get(self, request, id=None):

        try:
            search = request.query_params.get('search')
            if id:
                property_type = PropertyType.objects.get(id=id)
                serializer = PropertyTypeSerializers(property_type)
            elif search:
                property_types = PropertyType.objects.filter(name__icontains=search)
                serializer = PropertyTypeSerializers(property_types, many=True)
            else:
                property_types = PropertyType.objects.all().order_by('id').reverse()
                serializer = PropertyTypeSerializers(property_types, many=True)
            return Response(util.success(self, serializer.data))
        except PropertyType.DoesNotExist:
            return Response(util.error(self, 'Property Type does not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = PropertyTypeSerializers(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'PropertyType created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request, id=None):
        try:
            data = request.data.copy()
            if not isinstance(data.get('icon'), InMemoryUploadedFile):
                data.pop('icon', None)

            property_type = PropertyType.objects.get(id=id)
            serializer = PropertyTypeSerializers(data=data, instance=property_type, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'PropertyType updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except PropertyType.DoesNotExist:
            return Response(util.error(self, "PropertyType does not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request, id=None):
        return self.put(request, id)

    def delete(self, request, id=None):
        try:
            property_type = PropertyType.objects.get(id=id)
            if property_type.property_set.all().exists():
                return Response(util.error(self, 'Cannot delete this PropertyType, as it is allocated to properties.'))

            property_type.delete()
            return Response(util.success(self, 'PropertyType is successfully deleted'))
        except PropertyType.DoesNotExist:
            return Response(util.error(self, "PropertyType does not found."), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# get api for only Property type true
class PropertyTypeGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_types = PropertyType.objects.filter(is_active=True)
            property_types_data = PropertyTypeSerializers(property_types, many=True).data
            return Response(util.success(self, property_types_data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)


class PropertyTypeStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id=None):
        try:
            property_type = PropertyType.objects.get(id=id)
            property_type.is_active = not property_type.is_active
            property_type.save()
            return Response(util.success(self, 'PropertyType updated successfully.'))
        except PropertyType.DoesNotExist:
            return Response(util.error(self, 'PropertyType does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)