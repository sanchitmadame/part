from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_api.serializers import AllPropertySerializers
from apps.destinations.models import (
    LuxuryDestination, LuxuryDestinationProperty, LuxuryDestinationTransport, AllAboutDestination, CityGallery,
    EssentialThingsToDo, EssentialThingsTags
)
from apps.destinations.serializers import (
    LuxuryDestinationSerializer, LuxuryDestinationPropertySerializer, LuxuryDestinationTransportSerializer,
    AllAboutDestinationSerializer, CityGallerySerializer, EssentialThingsToDoSerializer, EssentialThingsTagsSerializer,
    LuxuryDestinationReadOnlySerializer, EssentialThingsToDoReadOnlySerializer,
    LuxuryDestinationPropertyReadOnlySerializer, LuxuryDestinationTransportReadOnlySerializer
)
from apps.destinations.views.commons import get_api_response
from apps.master import util
from apps.master.models import Country
from apps.master.util import is_unique_err_message


class LuxuryDestinationAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None, slug=None):
        try:
            return get_api_response(
                request, LuxuryDestination, LuxuryDestinationReadOnlySerializer, pk=pk, slug=slug
                # with_pagination=True, page_size=10
            )
        except LuxuryDestination.DoesNotExist:
            return Response(util.error(self, 'luxury destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = LuxuryDestinationSerializer(data=request.data)

            if serializer.is_valid():
                luxury_destination = serializer.save()
                resp_data = {
                    'data': LuxuryDestinationSerializer(luxury_destination).data,
                    'message': 'luxury destination created successfully'.title()
                }
                return Response(util.success(self, resp_data))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "luxury destination already exists.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong'.title(), e), status=400)

    def put(self, request, pk=None, slug=None):
        try:
            if pk:
                luxury_destination = LuxuryDestination.objects.get(pk=pk)
            elif slug:
                luxury_destination = LuxuryDestination.objects.get(slug=slug)

            serializer = LuxuryDestinationSerializer(data=request.data, instance=luxury_destination, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'luxury destination updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except LuxuryDestination.DoesNotExist:
            return Response(util.error(self, 'luxury destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk=None, slug=None):
        return self.put(request, pk, slug)

    def delete(self, request, pk=None, slug=None):
        try:
            if pk:
                luxury_destination = LuxuryDestination.objects.get(pk=pk)
            elif slug:
                luxury_destination = LuxuryDestination.objects.get(slug=slug)

            luxury_destination.delete()
            return Response(util.success(self, 'luxury destination deleted successfully.'.title()))
        except LuxuryDestination.DoesNotExist:
            return Response(util.error(self, 'luxury destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong'.title(), str(e)), status=400)


class LuxuryDestinationCSVAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        try:
            luxury_destination = LuxuryDestination.objects.all().reverse()
            serializer = LuxuryDestinationReadOnlySerializer(luxury_destination, many=True).data
            return Response(util.success(self, serializer))
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class LuxuryDestinationPropertyAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, LuxuryDestinationProperty, LuxuryDestinationPropertyReadOnlySerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except LuxuryDestinationProperty.DoesNotExist:
            return Response(util.error(self, 'luxury destination property does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            data = []
            properties = request.data.get('property')
            if not isinstance(properties, list):
                raise Exception('property should be array.'.title())

            for prop in properties:
                data.append({'luxury_destination': request.data.get('luxury_destination'), 'property': prop})

            serializer = LuxuryDestinationPropertySerializer(data=data, many=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'luxury destination property created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this property is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            luxury_destination_property = LuxuryDestinationProperty.objects.get(pk=pk)
            serializer = LuxuryDestinationPropertySerializer(data=request.data, instance=luxury_destination_property, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'luxury destination property updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except LuxuryDestinationProperty.DoesNotExist:
            return Response(util.error(self, 'luxury destination property does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            luxury_destination_property = LuxuryDestinationProperty.objects.get(pk=pk)
            luxury_destination_property.delete()
            return Response(util.success(self, 'luxury destination property deleted successfully.'.title()))
        except LuxuryDestinationProperty.DoesNotExist:
            return Response(util.error(self, 'luxury destination property does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class LuxuryDestinationTransportAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, LuxuryDestinationTransport, LuxuryDestinationTransportReadOnlySerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except LuxuryDestinationTransport.DoesNotExist:
            return Response(util.error(self, 'luxury destination transport does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            data = []
            transportation_types = request.data.get('transportation_type')
            if not isinstance(transportation_types, list):
                raise Exception('transportation_type should be array.'.title())

            for transportation_type in transportation_types:
                data.append({
                    'luxury_destination': request.data.get('luxury_destination'),
                    'transportation_type': transportation_type
                })

            serializer = LuxuryDestinationTransportSerializer(data=data, many=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'luxury destination transport created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this transport type is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            luxury_destination_transport = LuxuryDestinationTransport.objects.get(pk=pk)
            serializer = LuxuryDestinationTransportSerializer(data=request.data, instance=luxury_destination_transport, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'luxury destination transport updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except LuxuryDestinationTransport.DoesNotExist:
            return Response(util.error(self, 'luxury destination transport does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            luxury_destination_transport = LuxuryDestinationTransport.objects.get(pk=pk)
            luxury_destination_transport.delete()
            return Response(util.success(self, 'luxury destination transport deleted successfully.'.title()))
        except LuxuryDestinationTransport.DoesNotExist:
            return Response(util.error(self, 'luxury destination transport does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class AllAboutDestinationAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, AllAboutDestination, AllAboutDestinationSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except AllAboutDestination.DoesNotExist:
            return Response(util.error(self, 'all about destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = AllAboutDestinationSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'all about destination created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            all_about_destination = AllAboutDestination.objects.get(pk=pk)
            serializer = AllAboutDestinationSerializer(data=request.data, instance=all_about_destination, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'all about destination updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except AllAboutDestination.DoesNotExist:
            return Response(util.error(self, 'all about destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            all_about_destination = AllAboutDestination.objects.get(pk=pk)
            all_about_destination.delete()
            return Response(util.success(self, 'all about destination deleted successfully.'.title()))
        except AllAboutDestination.DoesNotExist:
            return Response(util.error(self, 'all about destination does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class CityGalleryAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, CityGallery, CityGallerySerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except CityGallery.DoesNotExist:
            return Response(util.error(self, 'city gallery does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            images = request.data.getlist('image')
            data = []
            for image in images:
                data.append({
                    'image': image,
                    'luxury_destination': request.data.get('luxury_destination'),
                    'is_active': request.data.get('is_active', False)
                })

            serializer = CityGallerySerializer(data=data, many=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'city gallery created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            city_gallery = CityGallery.objects.get(pk=pk)
            serializer = CityGallerySerializer(data=request.data, instance=city_gallery, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'city gallery updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except CityGallery.DoesNotExist:
            return Response(util.error(self, 'city gallery does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            city_gallery = CityGallery.objects.get(pk=pk)
            city_gallery.delete()
            return Response(util.success(self, 'city gallery deleted successfully.'.title()))
        except CityGallery.DoesNotExist:
            return Response(util.error(self, 'city gallery does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class EssentialThingsToDoAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, EssentialThingsToDo, EssentialThingsToDoReadOnlySerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except EssentialThingsToDo.DoesNotExist:
            return Response(util.error(self, 'essential things to do does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = EssentialThingsToDoSerializer(data=request.data)

            if serializer.is_valid():
                things_to_do = serializer.save()
                resp_data = {
                    'data': EssentialThingsToDoReadOnlySerializer(things_to_do).data,
                    'message': 'essential things to do created successfully'.title()
                }
                return Response(util.success(self, resp_data))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(
                    util.error(self, "this essential things to do is already assigned to given luxury destination.".title(), ""),status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            essential_things_to_do = EssentialThingsToDo.objects.get(pk=pk)
            serializer = EssentialThingsToDoSerializer(data=request.data, instance=essential_things_to_do, partial=True)

            if serializer.is_valid():
                things_to_do = serializer.save()
                resp_data = {
                    'data': EssentialThingsToDoReadOnlySerializer(things_to_do).data,
                    'message': 'essential things to do updated successfully.'.title()
                }
                return Response(util.success(self, resp_data))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except EssentialThingsToDo.DoesNotExist:
            return Response(util.error(self, 'essential things to do does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            essential_things_to_do = EssentialThingsToDo.objects.get(pk=pk)
            essential_things_to_do.delete()
            return Response(util.success(self, 'essential things to do deleted successfully.'.title()))
        except EssentialThingsToDo.DoesNotExist:
            return Response(util.error(self, 'essential things to do does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class EssentialThingsTagsAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, EssentialThingsTags, EssentialThingsTagsSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except EssentialThingsTags.DoesNotExist:
            return Response(util.error(self, 'essential things tags does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = EssentialThingsTagsSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'essential things tags created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this essential things tag is already assigned to given essential things to do.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            essential_things_tag = EssentialThingsTags.objects.get(pk=pk)
            serializer = EssentialThingsTagsSerializer(data=request.data, instance=essential_things_tag, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'essential things tags updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except EssentialThingsTags.DoesNotExist:
            return Response(util.error(self, 'essential things tags does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            essential_things_tag = EssentialThingsTags.objects.get(pk=pk)
            essential_things_tag.delete()
            return Response(util.success(self, 'essential things tags deleted successfully.'.title()))
        except EssentialThingsTags.DoesNotExist:
            return Response(util.error(self, 'essential things tags does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class GetLuxuryDestinationProperties(APIView):

    def get(self, request, luxury_dest_id):
        user_id = request.query_params.get('user_id', None)
        cur_id = request.query_params.get('cur_id')
        try:
            queryset = LuxuryDestinationProperty.objects.select_related('property').filter(luxury_destination_id=luxury_dest_id)
            properties = [i.property for i in queryset]

            if cur_id:
                country = Country.objects.get(id=cur_id)
                properties_data = AllPropertySerializers(
                    properties, many=True, context={'target_currency_country_id': country.id, 'user_id': user_id}
                ).data
            else:
                country = Country.objects.get(currency='EGP')
                properties_data = AllPropertySerializers(
                    properties, many=True, context={'target_currency_country_id': country.id, 'user_id': user_id}
                ).data

            return Response(util.success(None, properties_data))
        except Exception as e:
            return Response(util.error(None, 'something went wrong.'.title(), str(e)), status=400)
