from rest_framework.response import Response
from rest_framework.views import APIView

from apps.master import util
from apps.properties.models import BidNow
from apps.properties.serializers import BidNowViewSerializer, BidNowWriteSerializer


class BidnowView(APIView):

    def post(self, request):
        try:
            bid_now = BidNow.objects.filter(user_id=request.data['user_id'], property_id=request.data['property_id']).first()
            if bid_now:
                bid_now.bedding_amount = request.data.get('bedding_amount', bid_now.bedding_amount)
                bid_now.save()
                return Response(util.success(self, "Your bid is successfully submitted."))
            else:
                serializer = BidNowWriteSerializer(data=request.data)
                if serializer.is_valid():
                    serializer.save()
                    return Response(util.success(self, "Your bid is successfully submitted."))
                else:
                    errors = util.format_serializer_errors(ser_errors=serializer.errors)
                    return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

    def get(self, request):
        try:
            bid_nows = BidNow.objects.all().order_by('-id')
            bid_nows_data = BidNowViewSerializer(bid_nows, many=True).data
            return Response(util.success(self, bid_nows_data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
