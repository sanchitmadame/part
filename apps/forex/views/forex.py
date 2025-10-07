from rest_framework.response import Response
from rest_framework.views import APIView

from apps.forex.models import ForexRate
from apps.forex.serializers import ForexRateSerializer, ForexRateWriteSerializer
from apps.master import util


class ForexRateAPIView(APIView):

    def get(self, request):
        try:
            forexrate_id = request.GET.get('forexrate_id')

            if forexrate_id:
                forex_rate = ForexRate.objects.get(id=forexrate_id)
                serializer = ForexRateSerializer(forex_rate)
            else:
                forex_rates = ForexRate.objects.all().order_by('id')
                serializer = ForexRateSerializer(forex_rates, many=True)

            return Response(util.success(self, serializer.data))
        except ForexRate.DoesNotExist:
            return Response(util.error(self, "ForexRate does not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request):
        try:
            serializer = ForexRateWriteSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'ForexRate created successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong!', str(e)), status=400)

    def put(self, request):
        try:
            forexrate_id = request.query_params.get('forexrate_id')
            if not forexrate_id:
                raise Exception('Required query-param: forexrate_id')

            forex_rate = ForexRate.objects.get(id=forexrate_id)
            serializer = ForexRateWriteSerializer(data=request.data, instance=forex_rate, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'ForexRate updated successfully'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except ForexRate.DoesNotExist:
            return Response(util.error(self, "ForexRate does not found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    # def delete(self, request):
    #     try:
    #         forexrate_id = request.query_params.get('forexrate_id')
    #         if not forexrate_id:
    #             raise Exception('Required query-param: forexrate_id')
    #         forex_rate = ForexRate.objects.get(id=forexrate_id)
    #         forex_rate.delete()
    #         return Response(util.success(self, 'ForexRate updated successfully'))
    #     except ForexRate.DoesNotExist:
    #         return Response(util.error(self, "ForexRate does not found"), status=404)
    #     except Exception as e:
    #         return Response(util.error(self, "Something went wrong!", str(e)), status=400)