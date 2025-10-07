
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master.models import OfficeAddressMaster
from apps.master.serializers import OfficeAddressMasterSerializer
from apps.master import util


class OfficeAddressMasterAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        try:
            if pk:
                office_address_master = OfficeAddressMaster.objects.get(pk=pk)
                data = OfficeAddressMasterSerializer(office_address_master).data
            else:
                office_address_masters = OfficeAddressMaster.objects.all().order_by('-id')
                data = OfficeAddressMasterSerializer(office_address_masters, many=True).data
            return Response(util.success(self, data))
        except OfficeAddressMaster.DoesNotExist:
            return Response(util.error(self, 'OfficeAddressMaster does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = OfficeAddressMasterSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'OfficeAddressMaster created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def put(self, request, pk=None):
        try:
            office_address_master = OfficeAddressMaster.objects.get(pk=pk)
            serializer = OfficeAddressMasterSerializer(data=request.data, instance=office_address_master, partial=True)

            if serializer.is_valid():
                if request.data.get('is_headquarter', False):
                    OfficeAddressMaster.objects.filter(is_headquarter=True).update(is_headquarter=False)
                serializer.save()
                return Response(util.success(self, 'OfficeAddressMaster updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request, pk=None):
        return self.put(request, pk)

    def delete(self, request, pk=None):
        try:
            office_address_master = OfficeAddressMaster.objects.get(pk=pk)
            office_address_master.delete()
            return Response(util.success(self, 'OfficeAddressMaster deleted successfully'))
        except OfficeAddressMaster.DoesNotExist:
            return Response(util.error(self, 'OfficeAddressMaster does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


class OfficeAddressMasterGetAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            office_address_masters = OfficeAddressMaster.objects.filter(is_active=True).order_by('-id')
            data = OfficeAddressMasterSerializer(office_address_masters, many=True).data
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

class OfficeAddressMasterStatusAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        try:
            if pk:
                office_address_master = OfficeAddressMaster.objects.get(pk=pk)
                office_address_master.is_headquarter = not office_address_master.is_headquarter
                office_address_master.save()
                if office_address_master.is_headquarter:
                    OfficeAddressMaster.objects.exclude(pk=pk).update(is_headquarter=False)
                return Response(util.success(self, 'OfficeAddressMaster updated successfully'))
            else:
                return Response(util.error(self, 'pk_required'))
        except OfficeAddressMaster.DoesNotExist:
            return Response(util.error(self, 'OfficeAddressMaster does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)