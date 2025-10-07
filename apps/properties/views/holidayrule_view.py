from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import HolidayPlan
from apps.master import util
from apps.master.models import City
from apps.properties.models import PropertyHolidayRule
from apps.properties.serializers import CityGetSerializer, PropertyHolidayRuleSerializer


class PropertyHolidayView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request):
        try:
            city_ids = HolidayPlan.objects.order_by().values_list('city_id', flat=True).distinct()
            cities = City.objects.filter(id__in=city_ids)
            cities_data = CityGetSerializer(cities, many=True).data
            return Response(util.success(self, cities_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = PropertyHolidayRuleSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "PropertyHolidayRule created successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def put(self, request):
        try:
            property_id = request.query_params.get('property_id')
            if not property_id:
                raise Exception('Required query-param: property_id.')

            phr = PropertyHolidayRule.objects.get(property_id=property_id)
            serializer = PropertyHolidayRuleSerializer(data=request.data, instance=phr, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "PropertyHolidayRule updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)
