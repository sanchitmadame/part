from rest_framework.views import APIView
from rest_framework.response import Response

from apps.master import util
from apps.master.models import Country, State, City
from apps.master.serializers import StateSerializers, CitySerializers
from apps.common_api.serializers import CountryGetSerializers


class CountryGetView(APIView):

    def get(self, request):
        try:
            countries = Country.objects.filter(is_active=True).order_by('name')
            countries_data = CountryGetSerializers(countries, many=True).data
            return Response(util.success(self, countries_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class StateViewAllGetAPI(APIView):
    def get(self, request, slug=None):
        try:
            if not slug:
                raise Exception("slug is required")

            country = Country.objects.get(slug=slug)
            if country.is_state_available:
                states = State.objects.filter(country_id=country).exclude(is_active=False)
                states_data = StateSerializers(states, many=True).data
                return Response(util.success(self, states_data))
            else:
                return Response(util.error(self, "is state available is False"), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CityGetAPI(APIView):
    def get(self, request, countryslug=None, stateslug=None):
        try:
            if countryslug and stateslug:
                country = Country.objects.get(slug=countryslug)
                state = State.objects.get(slug=stateslug, country_id=country)
                cities = City.objects.filter(state_id=state, country_id=country).exclude(is_active=False)
                cities_data = CitySerializers(cities, many=True).data
                return Response(util.success(self, cities_data))
            else:
                return Response(util.error(self, "Invalid search criteria"), status=400)
        except Country.DoesNotExist:
            return Response(util.error(self, 'Country not found'), status=404)
        except State.DoesNotExist:
            return Response(util.error(self, 'State not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryCityGetAPI(APIView):
    def get(self, request, countryslug=None):
        try:
            if not countryslug:
                raise Exception('countryslug is required')
            obj_country = Country.objects.get(slug=countryslug)

            if obj_country.is_state_available is False:
                cities = City.objects.filter(country_id=obj_country)
                cities_data = CitySerializers(cities, many=True).data
                return Response(util.success(self, cities_data))
            else:
                return Response(util.error(self, "Is state available is True"), status=400)
        except Country.DoesNotExist:
            return Response(util.error(self, 'Country not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
