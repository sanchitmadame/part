from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.destinations.models import (
    RealEstateIndex, AverageRentalYield, PropertyAppreciation, PriceToRentRatio
)
from apps.destinations.serializers import (
    RealEstateIndexSerializer, AverageRentalYieldSerializer, PropertyAppreciationSerializer, PriceToRentRatioSerializer
)
from apps.destinations.views.commons import get_api_response
from apps.master import util
from apps.master.util import is_unique_err_message


class RealEstateIndexAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, RealEstateIndex, RealEstateIndexSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except RealEstateIndex.DoesNotExist:
            return Response(util.error(self, 'real estate index does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = RealEstateIndexSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'real estate index created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)
        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this real estate index is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            record = RealEstateIndex.objects.get(pk=pk)
            serializer = RealEstateIndexSerializer(data=request.data, instance=record, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'real estate index updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)

        except RealEstateIndex.DoesNotExist:
            return Response(util.error(self, 'real estate index does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            record = RealEstateIndex.objects.get(pk=pk)
            record.delete()
            return Response(util.success(self, 'real estate index deleted successfully.'.title()))
        except RealEstateIndex.DoesNotExist:
            return Response(util.error(self, 'real estate index does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class AverageRentalYieldAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, AverageRentalYield, AverageRentalYieldSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except AverageRentalYield.DoesNotExist:
            return Response(util.error(self, 'average rental yield does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = AverageRentalYieldSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'average rental yield created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)
        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this average rental yield is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            record = AverageRentalYield.objects.get(pk=pk)
            serializer = AverageRentalYieldSerializer(data=request.data, instance=record, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'average rental yield updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)

        except AverageRentalYield.DoesNotExist:
            return Response(util.error(self, 'average rental yield does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            record = AverageRentalYield.objects.get(pk=pk)
            record.delete()
            return Response(util.success(self, 'average rental yield deleted successfully.'.title()))
        except AverageRentalYield.DoesNotExist:
            return Response(util.error(self, 'average rental yield does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class PropertyAppreciationAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, PropertyAppreciation, PropertyAppreciationSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except PropertyAppreciation.DoesNotExist:
            return Response(util.error(self, 'property appreciation does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = PropertyAppreciationSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'property appreciation created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)
        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this property appreciation is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            record = PropertyAppreciation.objects.get(pk=pk)
            serializer = PropertyAppreciationSerializer(data=request.data, instance=record, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'property appreciation updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)

        except PropertyAppreciation.DoesNotExist:
            return Response(util.error(self, 'property appreciation does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            record = PropertyAppreciation.objects.get(pk=pk)
            record.delete()
            return Response(util.success(self, 'property appreciation deleted successfully.'.title()))
        except PropertyAppreciation.DoesNotExist:
            return Response(util.error(self, 'property appreciation does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class PriceToRentRatioAPIView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, pk=None):
        try:
            return get_api_response(
                request, PriceToRentRatio, PriceToRentRatioSerializer, pk=pk,
                # with_pagination=True, page_size=10
            )
        except PriceToRentRatio.DoesNotExist:
            return Response(util.error(self, 'price to rent ratio does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def post(self, request):
        try:
            serializer = PriceToRentRatioSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'price to rent ratio created successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)
        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this price to rent ratio is already assigned to given luxury destination.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def put(self, request, pk):
        try:
            record = PriceToRentRatio.objects.get(pk=pk)
            serializer = PriceToRentRatioSerializer(data=request.data, instance=record, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'price to rent ratio updated successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise Exception(errors)

        except PriceToRentRatio.DoesNotExist:
            return Response(util.error(self, 'price to rent ratio does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        try:
            record = PriceToRentRatio.objects.get(pk=pk)
            record.delete()
            return Response(util.success(self, 'price to rent ratio deleted successfully.'.title()))
        except PriceToRentRatio.DoesNotExist:
            return Response(util.error(self, 'price to rent ratio does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)
