from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.landlord.models import MapRentalProperty, LandlordProperty, AccountManager
from apps.landlord.serializers import (
    MapRentalPropertySerializer, UserAuthMappingSerializers, MapRentalPropertyWriteOnlySerializer,
    PropertyModelSerializer, LandlordPropertySerializer, LandlordPropertyWriteOnlySerializer,
    AccountManagerWriteOnlySerializer, UserAuthSerializer, AccountTypeReadSerializers, ProfileTableReadSerializers,
    UserAuthReadSerializer, AccountManagerSerializer
)
from apps.landlord.services.admin_other_services import AdminLandlordServices
from apps.landlord.utils.hostify_utils import HostifyUtils, AsyncHostifyUtils
from apps.master import util
from apps.master.util import is_unique_err_message
from apps.users.models import UserAuth, AccountType, ProfileTable
from apps.booking_engine.models import PropertyModel
from apps.users.serializers import ProfileTableSerializers


# Get all Property and its details
class PropertiesGetAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page = request.GET.get('page', 1)
        per_page = request.GET.get('per_page', 10)
        data = HostifyUtils.get_properties(page_number=page, page_size=per_page)
        if data['status_code'] == 200:
            return Response(util.success(self, data['data']))
        else:
            return Response(util.error(self, data['error'], data['error']))


# get all user
class UsersGetAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_auth = UserAuth.objects.all().exclude(is_staff=True).exclude(is_superuser=True).order_by("-id")
            user_auths = UserAuthMappingSerializers(user_auth, many=True).data
            return Response(util.success(self, user_auths))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# get all rental property exclude mapping user rental property
class UnmappedPropertiesGetAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page = request.GET.get('page', 1)
        per_page = request.GET.get('per_page', 30)
        data = HostifyUtils.get_properties(page_number=page, page_size=per_page)

        if data['status_code'] == 200:
            mapped_property_ids = set(MapRentalProperty.objects.values_list('hostify_property_id', flat=True))
            new_listings = [item for item in data['data']['listings'] if item['id'] not in mapped_property_ids]
            return Response(util.success(self, new_listings))
        else:
            return Response(util.error(self, data['error'], data['error']))


# Mapping rental Property - POST
# get all mapping rental property user - Get
# Delete mapping rental property - Delete
class MappedPropertiesAPIView(APIView):
    # permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            data = []
            properties = request.data.get('hostify_property_id')
            if not isinstance(properties, list):
                raise Exception('property should be array.'.title())

            for prop in properties:
                data.append({'user': request.data.get('user'), 'hostify_property_id': prop})

            serializer = MapRentalPropertyWriteOnlySerializer(data=data, many=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Hostify Property assigned to user successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)
        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this property is already assigned to given user.".title(), ""), status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)

    def get(self, request):
        try:
            search_email = request.query_params.get('email', None)
            paginator = PageNumberPagination()
            paginator.page_size = 10

            if search_email:
                # Filter the MapRentalProperty objects based on the user's email
                map_rental_property = MapRentalProperty.objects.filter(
                    user__email__icontains=search_email
                ).order_by('-id')
            else:
                map_rental_property = MapRentalProperty.objects.all().order_by('-id')

            hostify_property_ids = list(map_rental_property.values_list('hostify_property_id', flat=True))

            properties_data = AsyncHostifyUtils.get_properties_by_ids(property_ids=hostify_property_ids, req_keys=['id', 'name', 'city', 'nickname'])

            prop_user_count = map_rental_property.count()

            paginated_queryset = paginator.paginate_queryset(map_rental_property, request)

            map_rental_properties = MapRentalPropertySerializer(paginated_queryset, many=True, context=properties_data).data

            context = {
                "map_rental_properties": map_rental_properties,
                "total_number_of_prop_user": int(prop_user_count)
            }
            return Response(util.success(self, context))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)

    def delete(self, request):
        try:
            mapping_rental_property = MapRentalProperty.objects.get(pk=request.query_params.get('mapping_id'))
            mapping_rental_property.delete()
            return Response(util.success(self, 'Mapping rental property deleted successfully.'.title()))
        except MapRentalProperty.DoesNotExist:
            return Response(util.error(self, 'Mapping rental property does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class OwnersAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        try:
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 10))
            data = AdminLandlordServices.get_owners(page=page, page_size=page_size)
            response_payload = {'status_code': 200, 'data': data, 'error': None}

        except Exception as e:
            response_payload = {'status_code': 400, 'data': None, 'error': str(e)}

        return Response(response_payload)


class AllOwnersAPIView(APIView):

    permission_classes = [IsAuthenticated]

    # def get(self, request):
    #     try:
    #         data = AdminLandlordServices.get_all_owners()
    #         response_payload = {'status_code': 200, 'data': data, 'error': None}
    #     except Exception as e:
    #         response_payload = {'status_code': 400, 'data': None, 'error': str(e)}
    #
    #     return Response(response_payload)


    def get(self, request):
            try:
                search = request.GET.get('search', '').strip()
                if search:
                    users = UserAuth.objects.filter(
                        is_staff=False,
                        is_superuser=False,
                        email__icontains=search
                    ).exclude(
                        user_account_type_id__user_type__in=[0, 1]
                    ).order_by('-id')

                    serializer = UserAuthSerializer(users, many=True)
                    return Response(util.success(self, serializer.data))
                else:
                    users = UserAuth.objects.filter(
                        is_staff=False,
                        is_superuser=False
                    ).exclude(
                        user_account_type_id__user_type__in=[0, 1]
                    ).order_by('-id')

                    serializer = UserAuthSerializer(users[:20], many=True)
                    return Response(util.success(self, serializer.data))

            except Exception as e:
                return Response(util.error(self, "Something went wrong!", str(e)))


class PropertyGetAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            landlord_property = LandlordProperty.objects.all().order_by('-id')
            landlord_property_ids = list(landlord_property.values_list('property', flat=True))

            properties = PropertyModel.objects.exclude(id__in=landlord_property_ids)
            property_serializer = PropertyModelSerializer(properties, many=True).data
            return Response(util.success(self, property_serializer))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class MappedLandlordPropertiesAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page

            search_email = request.query_params.get('email', '').strip()

            if search_email:

                landlord_property = LandlordProperty.objects.filter(
                    user__email__icontains=search_email
                ).order_by('-id')
            else:

                landlord_property = LandlordProperty.objects.all().order_by('-id')

            paginated_queryset = paginator.paginate_queryset(landlord_property, request)
            landlord_property_serializer = LandlordPropertySerializer(paginated_queryset, many=True).data

            context = {
                "landlord_property_list": landlord_property_serializer,
                "total_landlord_property": landlord_property.count()
            }
            return Response(util.success(self, context))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


    def delete(self, request):
        try:
            landlord_property = request.query_params.get('landlord_property_id')
            mapping_landlord_property = LandlordProperty.objects.get(id=landlord_property)
            mapping_landlord_property.delete()
            return Response(util.success(self, 'Landlord property deleted successfully.'.title()))
        except LandlordProperty.DoesNotExist:
            return Response(util.error(self, 'Landlord property does not exist.'.title()), status=404)
        except Exception as e:
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


    def post(self, request):
        try:
            data = []
            properties = request.data.get('property')
            user_email = request.data.get('user')

            if not isinstance(properties, list):
                raise Exception('property should be array.'.title())

            try:
                user = UserAuth.objects.get(email=user_email)
            except UserAuth.DoesNotExist:
                raise ValueError("User not register. Please register user first.".title())

            for prop in properties:
                data.append({'user': user.id, 'property': prop})

            serializer = LandlordPropertyWriteOnlySerializer(data=data, many=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'Property assigned to user successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this property is already assigned to another user.".title(), ""),
                                status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class AllLandlordOwnersAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            all_landlord_users = LandlordProperty.objects.values_list('user', flat=True).distinct()
            mapped_landlord_users = AccountManager.objects.values_list('landlord', flat=True).distinct()
            unmapped_landlord_users = UserAuth.objects.filter(id__in=all_landlord_users).exclude(
                id__in=mapped_landlord_users)
            user_serializer = UserAuthSerializer(unmapped_landlord_users, many=True).data

            return Response(util.success(self, user_serializer))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class AccountManagerUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            users = UserAuth.objects.filter(
                user_account_type_id__user_type=1,
                is_superuser=False,
                is_staff=True,
                rolesubadmin__role__role_name__iexact="Account Manager"
            ).distinct()

            users_serializer = UserAuthSerializer(users, many=True).data
            return Response(util.success(self, users_serializer))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class MappedAccountManagerAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page

            search_email = request.query_params.get('email', '').strip()

            unique_user_ids = AccountManager.objects.values_list('user', flat=True).distinct()
            account_managers = UserAuth.objects.filter(id__in=unique_user_ids)

            if search_email:
                account_managers = account_managers.filter(email__icontains=search_email)

            paginated_queryset = paginator.paginate_queryset(account_managers, request)
            user_serializer = UserAuthReadSerializer(paginated_queryset, many=True).data

            context = {
                "account_manager_list": user_serializer,
                "total_account_manager": account_managers.count()
            }
            return Response(util.success(self, context))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


    def delete(self, request):
        try:
            account_manager_id = request.query_params.get('account_manager_id')
            landlord_id = request.query_params.get('landlord_id')

            if landlord_id:
                try:
                    mapping = AccountManager.objects.get(id=landlord_id)
                    mapping.delete()
                    return Response(util.success(self, 'Landlord mapping deleted successfully.'.title()))
                except AccountManager.DoesNotExist:
                    return Response(util.error(self, 'Landlord mapping does not exist.'.title()), status=404)

            elif account_manager_id:
                mappings = AccountManager.objects.filter(user=account_manager_id)
                deleted_count, _ = mappings.delete()
                if deleted_count:
                    return Response(util.success(self, 'Account Manager deleted successfully.'.title()))
                else:
                    return Response(util.error(self, 'No mappings found for Account Manager.'.title()), status=404)
            else:
                return Response(util.error(self, 'Missing required query parameter.'.title()), status=400)

        except Exception as e:
            return Response(util.error(self, 'Something went wrong.'.title(), str(e)), status=400)


    def post(self, request):
        try:
            data = []
            user = request.data.get('user')
            landlords = request.data.get('landlord') # email

            if not isinstance(landlords, list):
                raise Exception('landlord should be array.'.title())

            for landlord in landlords:
                try:
                    landlord_user = UserAuth.objects.get(email=landlord)
                except UserAuth.DoesNotExist:
                    raise ValueError(f"{landlord} Landlord User not register. Please register user first.".title())

                data.append({'user': user, 'landlord': landlord_user.id})

            serializer = AccountManagerWriteOnlySerializer(data=data, many=True)

            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, 'landlord assigned to account manager successfully.'.title()))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                raise ValueError(errors)

        except Exception as e:
            if is_unique_err_message(str(e)):
                return Response(util.error(self, "this landlord is already assigned to another account manager.".title(), ""),
                                status=400)
            return Response(util.error(self, 'something went wrong.'.title(), str(e)), status=400)


class LandlordAPIView(APIView):

    def get(self, request):
        try:
            account_manager_id = request.GET.get('account_manager_id')
            landlord = AccountManager.objects.filter(user=account_manager_id)
            landlord_serializer = AccountManagerSerializer(landlord, many=True).data

            return Response(util.success(self, landlord_serializer))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class AccountManagerLoginAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_email = request.data.get('user')
            landlord_email = request.data.get('landlord')

            # Get Landlord User
            try:
                user_landlord = UserAuth.objects.get(email=landlord_email)
                user_landlord_serializer = UserAuthSerializer(user_landlord).data
            except UserAuth.DoesNotExist:
                return Response(util.error(self, "Landlord user not found."))

            # Get Account Manager User
            try:
                user_account_manager = UserAuth.objects.get(email=user_email)
                user_account_manager_serializer = UserAuthSerializer(user_account_manager).data
            except UserAuth.DoesNotExist:
                return Response(util.error(self, "Account Manager user not found."))

            # Get JWT tokens for landlord
            refresh = DynamicRefreshToken.for_user(user_landlord)
            refresh_token = str(refresh)
            access_token = str(refresh.access_token)

            # Get AccountType for landlord
            landlord_account_type_serializer = None
            if user_landlord.user_account_type_id:
                landlord_account_type = AccountType.objects.get(user_type=user_landlord.user_account_type_id.user_type)
                landlord_account_type_serializer = AccountTypeReadSerializers(landlord_account_type).data

            # Get AccountType for account manager
            account_type_serializer = None
            if user_account_manager.user_account_type_id:
                account_type = AccountType.objects.get(user_type=user_account_manager.user_account_type_id.user_type)
                account_type_serializer = AccountTypeReadSerializers(account_type).data

            # Try to fetch profile data, else return None
            try:
                landlord_profile = ProfileTable.objects.get(user_auth=user_landlord)
                serializers_landlord_profile_table = ProfileTableSerializers(landlord_profile).data
            except ProfileTable.DoesNotExist:
                serializers_landlord_profile_table = None

            try:
                account_manager_profile = ProfileTable.objects.get(user_auth=user_account_manager)
                serializers_account_manager_profile_table = ProfileTableReadSerializers(account_manager_profile).data
            except ProfileTable.DoesNotExist:
                serializers_account_manager_profile_table = None

            response_data = {
                'token': {
                    'refresh': refresh_token,
                    'access': access_token,
                },
                "user_data": user_landlord_serializer,
                "user_account_type_id": landlord_account_type_serializer,
                "user_profile": serializers_landlord_profile_table,
                "account_manager": user_account_manager_serializer,
                "account_manager_profile": serializers_account_manager_profile_table,
                # "account_type_account_manager": account_type_serializer,
                "invited_user": None
            }

            return Response(util.success(self, response_data))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class AccountManagerLogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token is None:
                return Response(util.error(self, "Refresh token is required."))

            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(util.success(self, 'Logged out successfully.'.title()))

        except Exception as e:
            return Response(util.error(self, "Something went wrong!", str(e)), status=400)


class AccountManagerLandlordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page

            account_manager_id = request.GET.get('account_manager_id')
            landlord = AccountManager.objects.filter(user=account_manager_id)
            paginated_queryset = paginator.paginate_queryset(landlord, request)
            landlord_serializer = AccountManagerSerializer(paginated_queryset, many=True).data

            data = {
                'landlord_list': landlord_serializer,
                'landlord_count': landlord.count()
            }

            return Response(util.success(self, data))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

