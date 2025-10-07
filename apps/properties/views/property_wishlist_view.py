from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common_api.serializers import AllPropertySerializers
from apps.master import util
from apps.master.models import Country
from apps.properties.models import WishList, Property
from apps.properties.serializers import WishListSerializers, WishListWriteSerializer
from django.contrib.auth import get_user_model

User = get_user_model()


class WishlistView(APIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            wishlists = WishList.objects.all().order_by('-id')
            wishlist_serializer = WishListSerializers(wishlists, many=True)
            return Response(util.success(self, wishlist_serializer.data))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def post(self, request):
        try:
            serializer = WishListWriteSerializer(data=request.data)
            if serializer.is_valid():
                old = WishList.objects.filter(user_id=request.data['user_id'], property_id=request.data['property_id'])
                if old.exists():
                    old.delete()
                    return Response(util.success(self, "Removed from Wishlist."))
                else:
                    serializer.save()
                    return Response(util.success(self, "Added to Wishlist!"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def delete(self, request):
        try:
            serializer = WishListWriteSerializer(data=request.data)
            if serializer.is_valid():
                WishList.objects.get(user_id=serializer.data['user_id'], property_id=serializer.data['property_id']).delete()
                return Response(util.success(self, "Property removed from wishlist."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)
        except WishList.DoesNotExist:
            return Response(util.error(self, 'WishList does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class UserWishlistView(APIView):
    permission_classes = [IsAuthenticated]
    # def get(self, request):
    #     try:
    #         user_id = request.query_params.get("user_id")
    #         user = User.objects.get(user_id=user_id)
    #         wishlist = user.wishlist_set.all()
    #         serializers = WishListSerializers(wishlist, many=True).data
    #         return Response(util.success(self, serializers))
    #     except User.DoesNotExist:
    #         return Response(util.error(self, "User Does Not exits",))
    #     except Exception as e:
    #         return Response(util.error(self, "Something Went wrong!", str(e)))

    def get(self, request, ):
        try:
            user_id = request.query_params.get("user_id")
            cur_id = request.query_params.get('cur_id')

            prop_ids = WishList.objects.filter(user=user_id).values_list('property_id', flat=True).distinct()
            properties = Property.objects.filter(id__in=prop_ids)

            paginator = PageNumberPagination()
            paginator.page_size = 6
            paginated_queryset = paginator.paginate_queryset(properties, request)

            if cur_id:
                country_obj = Country.objects.get(id=cur_id)
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True, context={'target_currency_country_id': country_obj.id, 'user_id': user_id}
                ).data
            else:
                country_obj = Country.objects.get(currency='EGP')
                serializers_property = AllPropertySerializers(
                    paginated_queryset, many=True, context={'target_currency_country_id': country_obj.id, 'user_id': user_id}
                ).data

            context = {
                "property_list": serializers_property,
                "total_number_of_property": int(properties.count())
            }
            return Response(util.success(self, context))
        except User.DoesNotExist:
            return Response(util.error(self, "User Does Not exits",))
        except Exception as e:
            return Response(util.error(self, "Something Went wrong!", str(e)))
