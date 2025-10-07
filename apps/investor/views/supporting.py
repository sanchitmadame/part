from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investor.custom_permissions import IsAdminOrReadOnly
from apps.investor.models import ProfileStatus
from apps.investor.serializers.masters import ProfileStatusReadSerializer, PropertySharePriceAndPurchaseLimitSerializer
from apps.master import util
from apps.master.models import Country
from apps.properties.models import Property, PropertyRibbon
from apps.accounts.models import User


class CurrencyListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = Country.objects.values_list('currency', flat=True).distinct()
            data = util.success(self, data)
        except Exception as e:
            data = util.error(self, 'Something Went Wrong!', str(e))
        return Response(data)


class UsersListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        users = User.objects.filter(is_staff=False)
        data = [{'user_id': user.user_id, 'primary_email': user.primary_email} for user in users]
        return Response(util.success(self, msg=data))


class PropertiesListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        investment_only_property_ids = PropertyRibbon.objects.values_list('property_id', flat=True).filter(
            discount_and_offers1__iexact='Investment only'
        )
        properties = Property.objects.filter(pk__in=investment_only_property_ids)
        data = [{'id': p.id, 'title': p.title, 'slug': p.slug} for p in properties]
        return Response(util.success(self, msg=data))


class PropertySharePriceAndPurchaseLimitAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request, property_id):
        try:
            property = Property.objects.get(pk=property_id)

            investment_only_property_ids = PropertyRibbon.objects.values_list('property_id', flat=True).filter(
                discount_and_offers1__iexact='Investment only', property_id=property_id
            )

            if not investment_only_property_ids.exists():
                return Response(util.error(self, 'Selected property not belongs to "Investment only"'.title()))

            data = PropertySharePriceAndPurchaseLimitSerializer(property).data
            data = util.success(self, msg=data)
            return Response(data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class AllProfileStatusesAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            page = int(request.query_params.get('page', 1)) - 1
            page_size = 10

            queryset = ProfileStatus.objects.filter()
            serializer = ProfileStatusReadSerializer(queryset, many=True)
            data = ProfileStatusReadSerializer.custom_response_data(serializer.data)

            start_index = page_size * page
            till_index = (page_size*page)+page_size

            paginated_data = data[start_index: till_index]

            try:
                total_pages = len(data) / page_size
                if queryset.count() % page_size:
                    total_pages += 1
                total_pages = int(total_pages)
            except:
                total_pages = 1

            paginated_data = util.success(self, msg=paginated_data)

            paginated_data.update({'current_page': page+1, 'page_size': page_size, 'total_pages': total_pages, 'total_records': len(data)})

            return Response(paginated_data)
        except Exception as e:
            return Response(util.error(self, 'Something Went Wrong', str(e)))


class AllProfileStatusesCSVAPIView(APIView):

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        try:
            queryset = ProfileStatus.objects.filter()
            serializer = ProfileStatusReadSerializer(queryset, many=True)
            data = ProfileStatusReadSerializer.custom_response_data(serializer.data)
            return Response(util.success(self, data))
        except Exception as e:
            return Response(util.error('Something Went Wrong!', str(e)))