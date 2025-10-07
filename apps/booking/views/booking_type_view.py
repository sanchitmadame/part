from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import BookingType
from apps.booking.serializers import BookingTypeSerializers
from apps.master import util


class BookingTypeView(APIView):
    permission_classes = [IsAuthenticated]

    # Get search
    def get(self, request, id=None):
        try:
            search_query = request.GET.get('search', None)
            if id:
                booking_type = BookingType.objects.get(id=id)
                serializerobj = BookingTypeSerializers(booking_type).data
                return Response(util.success(self, serializerobj))
            else:
                booking_types = BookingType.objects.all()
                if search_query:
                    booking_types = booking_types.filter(Q(booking_type_name__icontains=search_query))
                serializer = BookingTypeSerializers(booking_types, many=True)
                return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)

    def post(self, request):
        try:
            serializer = BookingTypeSerializers(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'BookingType created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except BookingType.DoesNotExist:
            return Response(util.error(self, 'BookingType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

    def put(self, request, id=None):
        try:
            booking_type = BookingType.objects.get(id=id)
            serializer = BookingTypeSerializers(data=request.data, instance=booking_type, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'BookingType updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except BookingType.DoesNotExist:
            return Response(util.error(self, 'BookingType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)

    def patch(self, request, id=None):
        return self.put(request, id)

    def delete(self, request, id=None):
        try:
            booking_type = BookingType.objects.get(id=id)
            booking_type.delete()
            return Response(util.success(self, 'BookingType deleted successfully'))
        except BookingType.DoesNotExist:
            return Response(util.error(self, 'BookingType not found'), status=404)
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)
