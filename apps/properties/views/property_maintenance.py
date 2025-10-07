from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import Property, MaintenanceDays
from apps.properties.serializers import MaintainainceDaysSerializer


class PropertyMaintenanceDaysView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            property_id = request.query_params.get('property_id')
            maintainance_days_id = request.query_params.get('maintainance_days_id')

            if property_id:
                mds = MaintenanceDays.objects.filter(property_id=property_id)
                serializer = MaintainainceDaysSerializer(mds, many=True)
                return Response(util.success(self, serializer.data))
            elif maintainance_days_id:
                md = MaintenanceDays.objects.get(id=maintainance_days_id)
                serializer = MaintainainceDaysSerializer(md)
                return Response(util.success(self, serializer.data))
            else:
                return Response(util.error(self, 'Required any one query-param: property_id or maintainance_days_id.'), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def post(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            prop = Property.objects.get(id=property_id)

            overlapping_maintenancedays = MaintenanceDays.objects.filter(
                Q(property_id=prop, start_date__lte=request.data['start_date'], end_date__gte=request.data['start_date']) |
                Q(property_id=prop, start_date__gte=request.data['start_date'], end_date__lte=request.data['end_date']) |
                Q(property_id=prop, start_date__lte=request.data['start_date'], end_date__gte=request.data['end_date'])
            )

            if overlapping_maintenancedays.exists():
                return Response(util.error(self, "Overlapping MaintenanceDays. Please select a another date."), status=400)

            serializer = MaintainainceDaysSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Maintenance days created successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Property.DoesNotExist:
            return Response(util.error(self, 'Property does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            maintainance_days_id = request.query_params.get('maintainance_days_id')
            if not maintainance_days_id:
                raise Exception('Required query-param: maintainance_days_id.')

            md = MaintenanceDays.objects.get(id=maintainance_days_id)
            serializer = MaintainainceDaysSerializer(data=request.data, instance=md, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Maintenance days updated successfully"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except MaintenanceDays.DoesNotExist:
            return Response(util.error(self, 'MaintenanceDays does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def delete(self, request):
        try:
            maintainance_days_id = request.query_params.get('maintainance_days_id')
            if not maintainance_days_id:
                raise Exception('Required query-param: maintainance_days_id.')

            MaintenanceDays.objects.get(id=maintainance_days_id).delete()
            return Response(util.success(self, "maintainance days deleted successfully"))
        except MaintenanceDays.DoesNotExist:
            return Response(util.error(self, 'MaintenanceDays does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)
