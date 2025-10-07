from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.master import util
from apps.master.models import Country, State, City
from apps.master.serializers import CountrySerializers, StateSerializers, CitySerializers


class CountryView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def get(self, request, slug=None):
        try:
            if slug is None:
                search_query = request.query_params.get('search', None)
                if search_query:
                    countries = Country.objects.filter(Q(name__icontains=search_query)).order_by('name')
                else:
                    countries = Country.objects.all().order_by('name')
                countries_data = CountrySerializers(countries, many=True).data
                return Response(util.success(self, countries_data))
            else:
                try:
                    country = Country.objects.get(slug=slug)
                    return Response(util.success(self, CountrySerializers(country).data))
                except Country.DoesNotExist as e:
                    return Response(util.error(self, 'Country not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = CountrySerializers(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Country created successfully.'))
            else:
                error = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def put(self, request, slug=None):
        try:
            country = Country.objects.get(slug=slug)
            serializer = CountrySerializers(data=request.data, instance=country, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Country updated successfully.'))
            else:
                error = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Country.DoesNotExist:
            return Response(util.error(self, "Country Not Found"), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def patch(self, request, slug=None):
        return self.put(request, slug)

    def delete(self, request, slug=None):
        try:
            country = Country.objects.get(slug=slug)
            if country.state_set.all().exists():
                return Response(util.error(self, 'Cannot delete this country as it has associated states.'), status=400)
            if country.city_set.all().exists():
                return Response(util.error(self, 'Cannot delete this country as it has associated cities.'), status=400)
            else:
                country.delete()
                return Response(util.success(self, 'Country deleted successfully.'))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryStateView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, msg=str(e), errmsg='country-slug and state-slug are required'), status=400)

    # search api
    def get(self, request, slug=None):  # get country
        try:
            if not slug:
                return Response(util.error(self, "slug is required"), status=400)

            country = Country.objects.get(slug=slug)
            if not country.is_state_available:
                return Response(util.error(self, "is-state-available is False"))

            search_query = request.query_params.get('search', None)
            if search_query:
                states = country.state_set.filter(Q(country__name__icontains=search_query) | Q(state_name__icontains=search_query))
            else:
                states = country.state_set.all()
            state_serializer = StateSerializers(states, many=True)
            return Response(util.success(self, state_serializer.data))
        except Country.DoesNotExist as e:
            return Response(util.error(self, "Country not found!", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def post(self, request, slug=None):
        try:
            if slug is None:
                return Response(util.error(self, 'country-slug is required.'), status=400)

            country = Country.objects.get(slug=slug)
            if not country.is_state_available:
                return Response(util.error(self, 'is-state-available is False'), status=400)

            data = request.data
            data['country_id'] = country.id
            serializer = StateSerializers(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'State created successfully'))
            else:
                error = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=error), status=400)
        except Country.DoesNotExist as e:
            return Response(util.error(self, "Country not found", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def put(self, request, countryslug=None, stateslug=None):
        try:
            if not (countryslug and stateslug):
                return Response(util.error(self, 'country-slug and state-slug are required'), status=400)

            state = State.objects.get(slug=stateslug, country_id__slug=countryslug)
            serializer = StateSerializers(data=request.data, instance=state, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'State updated successfully.'))
            else:
                errors = util.format_serializer_errors(serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except State.DoesNotExist as e:
            return Response(util.error(self, "State not found", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request, countryslug=None, stateslug=None):
        return self.put(request, countryslug, stateslug)

    def delete(self, request, countryslug=None, stateslug=None):
        try:
            if not (countryslug and stateslug):
                return Response(util.error(self, 'country-slug and state-slug are required'), status=400)

            state = State.objects.get(slug=stateslug, country_id__slug=countryslug)
            if state.city_set.exists():
                return Response(util.error(self, 'Cannot delete this state, as cities associated with it.'), status=400)
            else:
                state.delete()
                return Response(util.success(self, 'State is successfully deleted'))
        except State.DoesNotExist as e:
            return Response(util.error(self, "State not found", str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class StateCityView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, msg=str(e), errmsg='country-slug and state-slug are required'), status=400)

    def get(self, request, countryslug=None, stateslug=None):  #
        try:
            if "search" in request.query_params:
                # Search query is provided
                search = request.query_params.get('search')
                q_object = Q(city_name__icontains=search) | Q(state_id__state_name__icontains=search) | Q(state_id__country_id__name__icontains=search)
                cities = City.objects.filter(q_object)
                cities_data = CitySerializers(cities, many=True).data
                return Response(util.success(self, cities_data))
            elif countryslug and stateslug:
                # Filter cities by country and state slugs
                cities = City.objects.filter(state_id__slug=stateslug, country_id__slug=countryslug)
                city_serializer = CitySerializers(cities, many=True).data
                return Response(util.success(self, city_serializer))
            else:
                return Response(util.error(self, "Invalid search criteria"), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request, countryslug=None, stateslug=None):
        try:
            if not(countryslug and stateslug):
                return Response(util.error(self, "country-slug and state-slug are required"), status=400)
            data = request.data
            state = State.objects.get(slug=stateslug, country_id__slug=countryslug)
            data['country_id'] = state.country_id.id
            data['state_id'] = state.id
            serializer = CitySerializers(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "City Created Under State"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except State.DoesNotExist:
            return Response(util.error(self, 'State not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def put(self, request, countryslug=None, stateslug=None, cityslug=None):
        try:
            if not(countryslug and cityslug and stateslug):
                return Response(util.error(self, 'country-slug, state-slug and city-slug are required'), status=400)

            city = City.objects.get(slug=cityslug, state_id__slug=stateslug, country_id__slug=countryslug)
            serializer = CitySerializers(data=request.data, instance=city, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'City updated successfully.'))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except City.DoesNotExist as e:
            return Response(util.error(self, 'City not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request, countryslug=None, stateslug=None, cityslug=None):
        return self.put(request, countryslug, stateslug, cityslug)

    def delete(self, request, countryslug=None, stateslug=None, cityslug=None):
        try:
            if not(countryslug and cityslug and stateslug):
                return Response(util.error(self, 'country-slug, state-slug and city-slug are required'), status=400)

            city = City.objects.get(slug=cityslug, state_id__slug=stateslug, country_id__slug=countryslug)
            if city.property_set.exists():
                return Response(util.error(self, "This City cannot be deleted as it is allocated to some Property."), status=400)
            else:
                city.delete()
                return Response(util.success(self, 'City deleted successfully.'))
        except City.DoesNotExist:
            return Response(util.error(self, 'City not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryCityView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, msg=str(e), errmsg='country-slug and state-slug are required'), status=400)

    def get(self, request, countryslug=None):
        try:
            if not countryslug:
                return Response(util.error(self, "country-slug is required"), status=400)
            cities = City.objects.filter(country_id__slug=countryslug)
            serializer = CitySerializers(cities, many=True)
            return Response(util.success(self, serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def post(self, request, countryslug=None):
        try:
            if not countryslug:
                return Response(util.error(self, "country-slug is required"), status=400)

            country = Country.objects.get(slug=countryslug)

            if country.is_state_available:
                return Response(util.error(self, "is-state-available is True"))

            data = request.data
            data['country_id'] = country.id
            serializer = CitySerializers(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "City Created Under Country"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except Country.DoesNotExist as e:
            return Response(util.error(self, 'Country not found'), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)

    def put(self, request, countryslug=None, cityslug=None):
        try:
            if not (countryslug and cityslug):
                return Response(util.error(self, "country-slug and city-slug are required"), status=400)

            city = City.objects.get(slug=cityslug, country_id__slug=countryslug)
            serializer = CitySerializers(data=request.data, instance=city, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "City updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except City.DoesNotExist as e:
            return Response(util.error(self, 'City not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)))

    def patch(self, request, countryslug=None, cityslug=None):
        return self.put(request, countryslug, cityslug)

    def delete(self, request, countryslug=None, cityslug=None):
        try:
            if not (countryslug and cityslug):
                return Response(util.error(self, "country-slug and city-slug are required"))
            city = City.objects.get(slug=cityslug, country_id__slug=countryslug)
            if city.property_set.exists():
                return Response(util.error(self, "Cannot delete this city as some Properties allocated to it."), status=400)
            else:
                city.delete()
                return Response(util.success(self, 'City deleted successfully.'))
        except City.DoesNotExist:
            return Response(util.error(self, 'City not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug=None):
        try:
            if not slug:
                return Response(util.error(self, 'slug is required'), status=400)

            obj_country = Country.objects.get(slug=slug)
            obj_country.is_active = not obj_country.is_active
            obj_country.save()
            return Response(util.success(self, 'Country updated'))
        except Country.DoesNotExist as e:
            return Response(util.error(self, 'country not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class StateStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug=None):
        try:
            if not slug:
                return Response(util.error(self, 'slug is required'), status=400)

            state = State.objects.get(slug=slug)
            state.is_active = not state.is_active
            state.save()
            return Response(util.success(self, 'State updated'))
        except State.DoesNotExist as e:
            return Response(util.error(self, 'State not found.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CityStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug=None):
        try:
            if not slug:
                return Response(util.error(self, 'slug is required'), status=400)
            city = City.objects.get(slug=slug)
            city.is_active = not city.is_active
            city.save()
            return Response(util.success(self, 'City updated'))
        except City.DoesNotExist:
            return Response(util.error(self, 'City not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            countries = Country.objects.all().exclude(is_active=False)
            countries_data = CountrySerializers(countries, many=True).data
            return Response(util.success(self, countries_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryStateGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug=None):
        try:
            if not slug:
                return Response(util.error(self, 'slug is required'), status=400)
            country = Country.objects.get(slug=slug)
            if country.is_state_available:
                states = country.state_set.filter(is_active=True)
                states_serializer = StateSerializers(states, many=True)
                return Response(util.success(self, states_serializer.data))
            else:
                return Response(util.error(self, "is state available is False"), status=400)
        except Country.DoesNotExist:
            return Response(util.error(self, 'Country not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class StateCityGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, countryslug=None, stateslug=None):
        try:
            if not(countryslug and stateslug):
                return Response(util.error(self, "country-slug and state-slug are required."), status=400)
            cities = City.objects.filter(state_id__slug=stateslug, country_id__slug=countryslug, is_active=True)
            cities_data = CitySerializers(cities, many=True).data
            return Response(util.success(self, cities_data))
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class CountryCityGetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, countryslug=None):
        try:
            if not countryslug:
                return Response(util.error(self, "country-slug is required"), status=400)

            country = Country.objects.get(slug=countryslug)
            if country.is_state_available is False:
                cities = country.city_set.filter(is_active=True)
                serializer = CitySerializers(cities, many=True)
                return Response(util.success(self, serializer.data))
            else:
                return Response(util.error(self, "is-state-available is True"), status=400)
        except Country.DoesNotExist as e:
            return Response(util.error(self, 'Country not found'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)
