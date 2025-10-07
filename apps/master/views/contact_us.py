from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master.models import ContUsQueType, ContactUs
from apps.master.serializers import ContactUsSerializer, ContUsQueTypeSerializer
from apps.master import util
from apps.master.util import hubspot_contact_creation


class ContUsQueTypeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        try:
            if pk:
                contact_us = ContUsQueType.objects.get(pk=pk)
                data = ContUsQueTypeSerializer(contact_us).data
            else:
                contact_uss = ContUsQueType.objects.all().order_by('-id')
                data = ContUsQueTypeSerializer(contact_uss, many=True).data
            return Response(util.success(self, data))
        except ContUsQueType.DoesNotExist:
            return Response(util.error(self, 'ContUsQueType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = ContUsQueTypeSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'ContUsQueType created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def put(self, request, pk=None):
        try:
            contact_us = ContUsQueType.objects.get(pk=pk)
            serializer = ContUsQueTypeSerializer(data=request.data, instance=contact_us, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'ContUsQueType updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request, pk=None):
        return self.put(request, pk)

    def delete(self, request, pk=None):
        try:
            contact_us = ContUsQueType.objects.get(pk=pk)
            contact_us.delete()
            return Response(util.success(self, 'ContUsQueType deleted successfully'))
        except ContUsQueType.DoesNotExist:
            return Response(util.error(self, 'ContUsQueType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


class ContUsQueTypeGetAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk=None):
        try:
            contact_uss = ContUsQueType.objects.filter(is_active=True).order_by('-id')
            data = ContUsQueTypeSerializer(contact_uss, many=True).data
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


class ContactUsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk=None):
        try:
            if pk:
                contact_us = ContactUs.objects.get(pk=pk)
                data = ContactUsSerializer(contact_us).data
            else:
                contact_uss = ContactUs.objects.all().order_by('-id')
                data = ContactUsSerializer(contact_uss, many=True).data
            return Response(util.success(self, data))
        except ContactUs.DoesNotExist:
            return Response(util.error(self, 'ContactUs does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            response_data = {
                "message": "Thanks for your Query.",
                "hubspot_response_status": None, "hubspot_response": None
            }

            serializer = ContactUsSerializer(data=request.data)
            if serializer.is_valid():

                contact_us = serializer.save()
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

            hubspot_response, hubspot_msg = hubspot_contact_creation(record=contact_us, creation_type=3)

            if hubspot_response is not None:
                response_data['hubspot_response_status'] = hubspot_response.status_code
                if hubspot_response.status_code == 200:
                    response_data['hubspot_response'] = hubspot_response.json()
                else:
                    response_data['hubspot_response'] = hubspot_msg
            else:
                response_data['hubspot_response'] = hubspot_msg

            return Response(util.success(self, response_data))

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)
