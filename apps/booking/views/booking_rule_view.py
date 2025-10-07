from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import BookingRule
from apps.booking.serializers import BookingRuleSerializer, BookingRuleWriteSerializer
from apps.master import util
from apps.master.util import is_unique_err_message


class BookingRuleView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            booking_rules = BookingRule.objects.all().select_related('city_id')
            booking_rules_data = BookingRuleSerializer(booking_rules, many=True).data
            return Response(util.success(self, booking_rules_data))
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)

    def post(self, request):
        try:
            serializer = BookingRuleWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'BookingRule created successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if is_unique_err_message(errors):
                    return Response(util.error(self, "Booking Rule already exists.".title(), ""), status=400)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

    def put(self, request, id):
        try:
            booking_rule = BookingRule.objects.get(id=id)
            serializer = BookingRuleWriteSerializer(data=request.data, instance=booking_rule, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'BookingRule updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                if is_unique_err_message(errors):
                    return Response(util.error(self, "Booking Rule already exists.".title(), ""), status=400)
                return Response(util.error(self, errors), status=400)
        except BookingRule.DoesNotExist:
            return Response(util.error(self, 'BookingRule does not found.'), status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)

    def patch(self, request, id):
        return self.put(request, id)

    def delete(self, request, id):
        try:
            obj_bookingrule = BookingRule.objects.get(id=id)
            obj_bookingrule.delete()
            return Response(util.success(self, 'Booking rule deleted successfully'))
        except BookingRule.DoesNotExist:
            return Response(util.success(self, 'Booking rule With given id does not exist'), status=404)
        except Exception as e:
            return Response(util.error(self, str(e)), status=400)


class BookingRuleUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            bookingrule_id = request.query_params.get('bookingrule_id')
            if not bookingrule_id:
                raise Exception("Required query-param: bookingrule_id.")

            booking_rule = BookingRule.objects.get(id=bookingrule_id)
            serializer = BookingRuleSerializer(booking_rule)
            return Response(util.success(self, serializer.data))
        except BookingRule.DoesNotExist:
            return Response(util.error(self, "Booking rule does not exist"), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)
