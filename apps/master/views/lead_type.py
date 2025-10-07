from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.master.models import LeadType, WebsiteLead
from apps.master.serializers import LeadTypeSerializer, WebsiteLeadSerializer
from apps.master.util import hubspot_contact_creation


class LeadTypeAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        try:
            if pk:
                lead_type = LeadType.objects.get(pk=pk)
                data = LeadTypeSerializer(lead_type).data
            else:
                lead_types = LeadType.objects.all().order_by('-id')
                data = LeadTypeSerializer(lead_types, many=True).data
            return Response(util.success(self, data))
        except LeadType.DoesNotExist:
            return Response(util.error(self, 'LeadType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = LeadTypeSerializer(data=request.data)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'LeadType created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def put(self, request, pk=None):
        try:
            lead_type = LeadType.objects.get(pk=pk)
            serializer = LeadTypeSerializer(data=request.data, instance=lead_type, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'LeadType updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request, pk=None):
        return self.put(request, pk)

    def delete(self, request, pk=None):
        try:
            lead_type = LeadType.objects.get(pk=pk)
            lead_type.delete()
            return Response(util.success(self, 'LeadType deleted successfully'))
        except LeadType.DoesNotExist:
            return Response(util.error(self, 'LeadType does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)


class WebsiteLeadAPIView(APIView):

    def get(self, request, pk=None):
        try:
            if pk:
                website_lead = WebsiteLead.objects.get(pk=pk)
                data = WebsiteLeadSerializer(website_lead).data
            else:
                website_leads = WebsiteLead.objects.all().order_by('-id')
                data = WebsiteLeadSerializer(website_leads, many=True).data
            return Response(util.success(self, data))
        except WebsiteLead.DoesNotExist:
            return Response(util.error(self, 'WebsiteLead does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            WebsiteLeadSerializer.is_record_exists(request.data['email'])
            response_data = {
                "message": 'Subscribed successfully.'.title(),
                "hubspot_response_status": None, "hubspot_response": None
            }
            data = request.data.copy()
            data['lead_type'] = LeadType.objects.get(title__iexact=data['lead_type']).id
            serializer = WebsiteLeadSerializer(data=data)

            if serializer.is_valid():
                website_lead = serializer.save()
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

            hubspot_response, hubspot_msg = hubspot_contact_creation(record=website_lead, creation_type=2)

            if hubspot_response is not None:
                response_data['hubspot_response_status'] = hubspot_response.status_code
                if hubspot_response.status_code == 200:
                    response_data['hubspot_response'] = hubspot_response.json()
                else:
                    response_data['hubspot_response'] = hubspot_msg
            else:
                response_data['hubspot_response'] = hubspot_msg

            return Response(util.success(self, response_data))

        except LeadType.DoesNotExist:
            titles = list(LeadType.objects.values_list('title', flat=True).filter())
            msg = f"Invalid Lead Type: {request.data.get('lead_type')}, valid value can be any item of the given list: {titles}"
            return Response(util.error(self, msg), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def put(self, request, pk=None):
        try:
            website_lead = WebsiteLead.objects.get(pk=pk)
            serializer = WebsiteLeadSerializer(data=request.data, instance=website_lead, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'WebsiteLead updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request, pk=None):
        return self.put(request, pk)

    def delete(self, request, pk=None):
        try:
            website_lead = WebsiteLead.objects.get(pk=pk)
            website_lead.delete()
            return Response(util.success(self, 'WebsiteLead deleted successfully'))
        except WebsiteLead.DoesNotExist:
            return Response(util.error(self, 'WebsiteLead does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)
