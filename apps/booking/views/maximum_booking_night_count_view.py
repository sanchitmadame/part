from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.booking.models import BookingType, MaximumBookingNightsCount, BookingRule
from apps.booking.serializers import MaximumBookingNightsCountSerializers
from apps.master import util


class MaximumBookingNightsCountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            data = request.data
            i_booking_type_id = data.get('booking_type_id')
            i_booking_rule_id = data.get('booking_rule_id')
            i_maximum_number_of_active_bookings = data.get(
                'maximum_number_of_active_bookings')
            if BookingType.objects.filter(id=i_booking_type_id).exists():
                bookingtypeobj = BookingType.objects.get(id=i_booking_type_id)
                if BookingRule.objects.filter(id=i_booking_rule_id).exists():
                    bookingrule = BookingRule.objects.get(id=i_booking_rule_id)
                    MaximumBookingNightsCount.objects.create(booking_type_id=bookingtypeobj, booking_rule_id=bookingrule,
                                                             maximum_number_of_active_bookings=i_maximum_number_of_active_bookings)
                    return Response(util.success(self, 'MaximumBooking NightsCount created successfully'))
                else:
                    return Response(util.error(self, 'BookingRule Id not found'))
            else:
                return Response(util.error(self, 'BookingType Id not found'))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def get(self, request, fromat=None, id=None):
        try:
            if id is None:
                obj = MaximumBookingNightsCount.objects.all()
                serializersobj = MaximumBookingNightsCountSerializers(
                    obj, many=True).data
                return Response(util.success(self, serializersobj))
            else:
                if MaximumBookingNightsCount.objects.filter(id=id).exists():
                    obj = MaximumBookingNightsCount.objects.get(id=id)
                    serializersobj = MaximumBookingNightsCountSerializers(
                        obj).data
                    return Response(util.success(self, serializersobj.data))
                else:
                    return Response(util.error(self, 'MaximumBookingNightsCount id not match'))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def put(self, request, format=None, id=None):
        try:
            if id is not None:
                if MaximumBookingNightsCount.objects.filter(id=id).exists():
                    obj = MaximumBookingNightsCount.objects.get(id=id)
                    data = request.data
                    i_booking_type_id = data.get('booking_type_id')
                    i_booking_rule_id = data.get('booking_rule_id')
                    i_maximum_number_of_active_bookings = data.get(
                        'maximum_number_of_active_bookings')

                    if BookingType.objects.filter(id=i_booking_type_id).exists():
                        bookingtypeobj = BookingType.objects.get(
                            id=i_booking_type_id)
                        obj.booking_type_id = bookingtypeobj

                    if BookingRule.objects.filter(id=i_booking_rule_id).exists():
                        bookingrule = BookingRule.objects.get(
                            id=i_booking_rule_id)
                        obj.booking_rule_id = bookingrule

                    obj.maximum_number_of_active_bookings = i_maximum_number_of_active_bookings
                    obj.save()

                    return Response(util.success(self, 'MaximumBookingNightsCount updated successfully'))
                else:
                    return Response(util.error(self, 'MaximumBookingNightsCount ID not found'))
            else:
                return Response(util.error(self, 'ID parameter is missing'))
        except Exception as e:
            return Response(util.error(self, str(e)))

    def delete(self, request, format=None, id=None):
        try:
            if id is not None:
                if MaximumBookingNightsCount.objects.filter(id=id):
                    MaximumBookingNightsCount.objects.get(id=id).delete()
                    return Response(util.success(self, 'MaximumBookingNightsCount is successfully deleted'))
                else:
                    return Response(util.error(self, "MaximumBookingNightsCount Id Not Match"))
            else:
                return Response(util.success(self, 'MaximumBookingNightsCount id is invalid'))
        except Exception as e:
            return Response(util.error(self, str(e)))






