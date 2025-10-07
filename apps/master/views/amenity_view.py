from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import Amenities
from apps.master.serializers import AmenitiesSerializer
from apps.master.util import format_serializer_errors


class AmenitiesView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request, id=None):
        try:
            search_query = request.query_params.get('search', None)

            if search_query:
                obj_amenities = Amenities.objects.filter(Q(name__icontains=search_query))
                obj_serializers = AmenitiesSerializer(obj_amenities, many=True).data
                return Response(util.success(self, obj_serializers))
            elif id:
                amenities = Amenities.objects.get(id=id)
                obj_serializer = AmenitiesSerializer(amenities)
                return Response(util.success(self, obj_serializer.data))
            else:
                amenities = Amenities.objects.all().order_by('id').reverse()
                obj_serializer = AmenitiesSerializer(amenities, many=True)
                return Response(util.success(self, obj_serializer.data))
        except Amenities.DoesNotExist as e:
            return Response(util.error(self, "Amenity not found.", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong.", str(e)), status=400)

    def post(self, request):
        try:
            serializer = AmenitiesSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Amenity created successfully'))
            else:
                error = format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request, id=None):
        try:
            amenities = Amenities.objects.get(id=id)
            serializer = AmenitiesSerializer(data=request.data, instance=amenities, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Amenity Update successfully'))
            else:
                error = format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request, id=None):
        return self.put(request, id)

    def delete(self, request, id=None):
        try:
            amenity = Amenities.objects.get(id=id)
            if amenity.propertyamenity_set.all().exists():
                return Response(util.error(self, 'Amenity is allocated to properties.'))
            else:
                amenity.delete()
                return Response(util.success(self, 'Amenity deleted successfully'))
        except Amenities.DoesNotExist:
            return Response(util.error(self, 'Amenity not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))


# for user side api amenities
class AmenitiesUserSide(APIView):
    def get(self, request, id=None):
        try:
            search_query = request.query_params.get('search', None)
            if search_query:
                amenities = Amenities.objects.filter(Q(name__icontains=search_query))
                amenities_data = AmenitiesSerializer(amenities, many=True).data
                return Response(util.success(self, amenities_data))
            elif id:
                amenity = Amenities.objects.get(id=id)
                serializer = AmenitiesSerializer(amenity)
                return Response(util.success(self, serializer.data))
            else:
                amenities = Amenities.objects.all().order_by('id').reverse()
                serializer = AmenitiesSerializer(amenities, many=True)
                return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class AmenitiesStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id=None):
        try:
            amenity = Amenities.objects.get(pk=id)
            amenity.is_active = not amenity.is_active
            amenity.save()
            return Response(util.success(self, 'Amenities Status updated.'))
        except Amenities.DoesNotExist as e:
            return Response(util.error(self, 'Amenity not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class AmenitiesGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            amenities = Amenities.objects.filter(is_active=True)
            serializer = AmenitiesSerializer(amenities, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
