from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.destinations.models import ThingsToDoTag, WeatherType, TransportationType
from apps.destinations.serializers import (
    ThingsToDoTagSerializer, WeatherTypeSerializer, TransportationTypeSerializer
)
from apps.destinations.views.commons import get_api_response
from apps.master import util


class ThingsToDoTagAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, ThingsToDoTag, ThingsToDoTagSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except ThingsToDoTag.DoesNotExist:
            return Response(util.error(self, 'things to do tag does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = ThingsToDoTagSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'things to do tag created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            things_to_do_tag = ThingsToDoTag.objects.get(pk=pk)
            serializer = ThingsToDoTagSerializer(data=request.data, instance=things_to_do_tag, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'things to do tag updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except ThingsToDoTag.DoesNotExist:
            return Response(util.error(self, 'things to do tag does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            things_to_do_tag = ThingsToDoTag.objects.get(pk=pk)
            things_to_do_tag.delete()
            return Response(util.success(self, 'things to do tag deleted successfully.'.title()))

        except ThingsToDoTag.DoesNotExist:
            return Response(util.error(self, 'things to do tag does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class ThingsToDoTagCSVAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        try:
            things_to_do = ThingsToDoTag.objects.all().reverse()
            serializer = ThingsToDoTagSerializer(things_to_do, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class WeatherTypeAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, WeatherType, WeatherTypeSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except WeatherType.DoesNotExist:
            return Response(util.error(self, 'weather type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = WeatherTypeSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'weather type created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            weather_type = WeatherType.objects.get(pk=pk)
            serializer = WeatherTypeSerializer(data=request.data, instance=weather_type, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'weather type updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except WeatherType.DoesNotExist:
            return Response(util.error(self, 'weather type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            weather_type = WeatherType.objects.get(pk=pk)
            weather_type.delete()
            return Response(util.success(self, 'weather type deleted successfully.'.title()))

        except ThingsToDoTag.DoesNotExist:
            return Response(util.error(self, 'weather type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class WeatherTypeCSVAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        try:
            weather_type = WeatherType.objects.all().reverse()
            serializer = WeatherTypeSerializer(weather_type, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class TransportationTypeAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, TransportationType, TransportationTypeSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except TransportationType.DoesNotExist:
            return Response(util.error(self, 'transportation type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = TransportationTypeSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'transportation type created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            transportation_type = TransportationType.objects.get(pk=pk)
            serializer = TransportationTypeSerializer(data=request.data, instance=transportation_type, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'transportation type updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except TransportationType.DoesNotExist:
            return Response(util.error(self, 'transportation type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            transportation_type = TransportationType.objects.get(pk=pk)
            transportation_type.delete()
            return Response(util.success(self, 'transportation type deleted successfully.'.title()))

        except TransportationType.DoesNotExist:
            return Response(util.error(self, 'transportation type does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


class TransportationTypeCSVAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        try:
            transportation_type = TransportationType.objects.all().reverse()
            serializer = TransportationTypeSerializer(transportation_type, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)
