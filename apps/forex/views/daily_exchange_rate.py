import requests
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.forex.models import DailyExchangeRate
from apps.forex.serializers import DailyExchangeRateSerializer
from apps.master import util
from apps.master.models import Country


class DailyExchangeRateView(APIView):

    def get(self, request):
        try:
            base_currency = request.query_params.get('base_currency')
            if not base_currency:
                raise Exception('Required query-param: base_currency.')

            daily_exchange_rate = DailyExchangeRate.objects.get(base_currency=base_currency)
            serializer = DailyExchangeRateSerializer(daily_exchange_rate)
            return Response(util.success(self, serializer.data))
        except DailyExchangeRate.DoesNotExist:
            return Response(util.error(self, 'DailyExchangeRate does not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def post(self, request):
        obj_country = Country.objects.all()
        for item in obj_country:
            try:
                if DailyExchangeRate.objects.filter(base_currency=item.currency).exists():
                    obj_dailyexchangerate = DailyExchangeRate.objects.get(base_currency=item.currency)

                    today_date = timezone.now().date()
                    if today_date != obj_dailyexchangerate.date:
                        api_url = f'https://v6.exchangerate-api.com/v6/9116db9f685cbc7314b59594/latest/{item.currency}'
                        response = requests.get(api_url)
                        data = response.json()
                        obj_dailyexchangerate.conversion_rates = data
                        obj_dailyexchangerate.save()
                else:
                    api_url = f'https://v6.exchangerate-api.com/v6/9116db9f685cbc7314b59594/latest/{item.currency}'

                    response = requests.get(api_url)
                    data = response.json()
                    DailyExchangeRate.objects.create(
                        date=timezone.now().date(), base_currency=item.currency, conversion_rates=data
                    )
            except Exception as e:
                return Response(util.error(self, "Something went wrong!", str(e)), status=400)

        return Response(util.success(self, 'Conversion Rate Added'))
