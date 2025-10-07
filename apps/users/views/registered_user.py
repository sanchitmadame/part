import requests
from django.conf import settings
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.master import util
from apps.master.util import send_acc_del_react_otp_email
from apps.properties.models import PropertyPurchaseLead
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.models import AccountType, UserDeleteAndReactiveRequest, PermanentUserDeletion
from apps.users.serializers import (
    RegisterUserAllViewSerializer,
    AccountTypeSerializers, UserDeleteAndReactiveRequestSerializer, PermanentUserDeletionSerializer
)


class RegisterUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            search = request.query_params.get('search')
            items_per_page = 10

            try:
                acounttypeobj = AccountType.objects.get(user_type=3)
            except AccountType.DoesNotExist:
                return Response(util.error(self, "Account Type Does Not Exist."))

            if search:
                q_object = Q(primary_email__icontains=search)
                obj_userauth = User.objects.filter(q_object).exclude(is_staff=True, is_superuser=True).exclude(
                    user_account_type_id=acounttypeobj).order_by("-id")
                obj_userauth = obj_userauth.exclude(is_staff=True, is_superuser=False).order_by("-id")
            else:
                obj_userauth = User.objects.all().exclude(is_staff=True, is_superuser=True).exclude(
                    user_account_type_id=acounttypeobj).order_by("-id")
                obj_userauth = obj_userauth.exclude(is_staff=True, is_superuser=False).order_by("-id")

            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            paginated_queryset = paginator.paginate_queryset(obj_userauth, request)
            serializers_userauth = [{"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active} for user in paginated_queryset]
            user_auth_count = obj_userauth.count()

            all_data = {
                "user_auth": serializers_userauth,
                "user_auth_count": user_auth_count
            }
            return Response(util.success(self, all_data))
        except Exception as e :
            return Response(util.error(self,"Something went Wrong!", str(e)), status=400)
        
class RegisterUserCSVView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            try:
                acounttypeobj = AccountType.objects.get(user_type=3)
            except AccountType.DoesNotExist:
                return Response(util.error(self, "Account Type Does Not Exist."))

            obj_userauth = User.objects.all().exclude(is_staff=True, is_superuser=True).exclude(
                user_account_type_id=acounttypeobj).order_by("-id")
            obj_userauth = obj_userauth.exclude(is_staff=True, is_superuser=False).order_by("-id")

            
            serializers_userauth = [{"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active} for user in obj_userauth]

            all_data = {
                "user_auth": serializers_userauth
            }
            return Response(util.success(self, all_data))
        except Exception as e :
            return Response(util.error(self,"Something went Wrong!", str(e)), status=400)

class RegisterUserAllView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get("user_id")
            obj_userauth = User.objects.get(id = user_id)
            serializer = RegisterUserAllViewSerializer(obj_userauth).data
            return Response(util.success(self, serializer))
        
        except User.DoesNotExist:
            return Response(util.error(self,"User does not exist"), status=400)
        except UserProfileDetail.DoesNotExist:
            return Response(util.error(self,"Profile does not exist"), status=400)
        except Exception as e :
            return Response(util.error(self,"Something went Wrong!", str(e)), status=400)


class AllUserDetailsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user_id = request.query_params.get('user_id')
            if user_id:
                obj_userauth = User.objects.get(id=user_id)
                obj_profiletable = UserProfileDetail.objects.get(user=obj_userauth)
                serializers_userauth = {"id": str(obj_userauth.user_id), "email": obj_userauth.primary_email, "is_active": obj_userauth.is_active}
                serializers_profiletable = {"id": str(obj_profiletable.profile_detail_id), "first_name": obj_profiletable.first_name, "last_name": obj_profiletable.last_name}
                all_data = {
                    "user": serializers_userauth,
                    "profile": serializers_profiletable
                }
                return Response(util.success(self, all_data))
            else:
                return Response(util.error(self, "Enter user_id"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class HubspotSyncApiView(APIView):
    permission_classes = [IsAuthenticated]

    def create_hubspot_contact(self, user_id):
        try:
            user = User.objects.get(pk=user_id)
            if user.hubspot_vid:
                return None, "User Already Synced."

            if hasattr(user, 'profiletable'):
                profile = user.profiletable
                ph = f'{profile.phone_number_country_code} {profile.phone_number}' if profile.phone_number_country_code else f'{profile.phone_number}'

                hubspot_data = {
                    'properties': [
                        {'property': 'email', 'value': user.email},
                        {'property': 'firstname', 'value': profile.first_name},
                        {'property': 'lastname', 'value': profile.last_name},
                        {'property': 'phone', 'value': ph},
                    ],
                }
                access_token = settings.HUBSPOT_ACCESS_TOKEN
                hubspot_endpoint = settings.HUBSPOTBASEURL + '/contacts/v1/contact'

                headers = {
                    'Authorization': f'Bearer {access_token}',
                    'Content-Type': 'application/json',
                }
                hubspot_response = requests.post(
                    hubspot_endpoint,
                    headers=headers,
                    json=hubspot_data
                )
                data = hubspot_response.json()
                if hubspot_response.status_code == 200:
                    user.hubspot_vid = str(data['vid'])
                    user.save()
                    return data, 'Success'
                else:
                    try:
                        user.hubspot_vid = str(data['identityProfile']['vid'])
                        user.save()
                    except Exception as e:
                        return None, f'{e}'
                    return None, f'{hubspot_response.status_code}: {data["message"]}'
            else:
                return None, "User Has No Profile."
        except Exception as e:
            return None, str(e)

    def post(self, request, user_id=None):
        data, msg = self.create_hubspot_contact(user_id=user_id)
        if data:
            return Response(util.success(self, 'Contact Synced Successfully.'))
        else:
            return Response(util.error(self, 'Error', msg), status=400)


class UserAccountDeletionAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, action=None):
        if action == 'new':
            del_req = UserDeleteAndReactiveRequest.create_delete_request(user=request.user)
            is_email_sent, msg, del_req = send_acc_del_react_otp_email(record=del_req)
            if is_email_sent:
                return Response(util.success(self, 'OTP sent to your email.'))
            else:
                return Response(util.error(self, 'Error', msg))

        elif action == 'confirm':
            user = request.user
            del_req = UserDeleteAndReactiveRequest.get_latest_record(user=user, request_type='0', otp=request.data.get('otp'))
            if del_req:
                done, user, req, msg = UserDeleteAndReactiveRequest.deactivate_account(user=user, req=del_req)
                if done:
                    return Response(util.success(self, 'Account deleted successfully.'))
                else:
                    return Response(util.error(self, 'Error', msg))
            else:
                return Response(util.error(self, 'Error', 'Invalid OTP.'))

        else:
            return Response(util.error(self, 'Error', f'Invalid action: {action}'))


class UserAccountReactivateAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request, action=None):
        email = request.data.get('email')
        user = User.objects.filter(primary_email=email).first()
        if not user:
            return Response(util.error(self, 'Error', f'Account with {email} not found.'))

        if action == 'new':
            reactivate_req = UserDeleteAndReactiveRequest.create_reactivate_request(user=user)
            is_email_sent, msg, del_req = send_acc_del_react_otp_email(record=reactivate_req)
            if is_email_sent:
                return Response(util.success(self, 'OTP sent to your email.'))
            else:
                return Response(util.error(self, 'Error', msg))

        elif action == 'confirm':
            reactivate_req = UserDeleteAndReactiveRequest.get_latest_record(user=user, request_type='1', otp=request.data.get('otp'))
            if reactivate_req:
                done, user, req, msg = UserDeleteAndReactiveRequest.reactivate_account(user=user, req=reactivate_req)
                if done:
                    refresh = DynamicRefreshToken.for_user(user)

                    refresh_token = str(refresh)
                    access_token = str(refresh.access_token)

                    user_data = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
                    profile = ProfileTable.objects.filter(user_auth=user).first()
                    profile_data = ProfileTableSerializers(profile).data if profile else None
                    if user.user_account_type_id:
                        account_type = AccountType.objects.get(user_type=user.user_account_type_id.user_type)
                        account_type_data = AccountTypeSerializers(account_type).data
                    else:
                        account_type_data = None

                    response_data = {
                        'token': {
                            'refresh': refresh_token,
                            'access': access_token,
                        },
                        "user_data": user_data,
                        "account_type": account_type_data,
                        "user_profile": profile_data,
                    }
                    return Response(util.success(self, response_data))
                else:
                    return Response(util.error(self, 'Error', msg), status=400)
            else:
                return Response(util.error(self, 'Error', 'Invalid OTP.'), status=400)

        else:
            return Response(util.error(self, 'Error', f'Invalid action: {action}'), status=400)


class DeleteRequestedAccounts(APIView):

    permission_classes = [AllowAny]

    def post(self, request):
        try:
            user_ids_has_had_shares = PropertyPurchaseLead.objects.values_list('user_auth_id', flat=True).filter()
            c = UserDeleteAndReactiveRequest.delete_old_records(user_ids_has_had_shares=user_ids_has_had_shares)
            return Response(data={'records_deleted': c, 'message': 'Success', 'error': None}, status=200)
        except Exception as e:
            return Response(data={'records_deleted': 0, 'message': 'Error', 'error': str(e)}, status=400)


class GetDeleteRequestedAccountsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        records = UserDeleteAndReactiveRequest.objects.all()
        serializer = UserDeleteAndReactiveRequestSerializer(records, many=True)
        return Response(util.success(self, serializer.data))


class PermanentUserDeletionAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        records = PermanentUserDeletion.objects.all()
        serializer = PermanentUserDeletionSerializer(records, many=True)
        return Response(util.success(self, serializer.data))


# class TestDeleteRequestCreationAPIView(APIView):
#
#     permission_classes = [IsAuthenticated]
#
#     def post(self, request):
#         serializer = UserDeleteAndReactiveRequestSerializer(data=request.data, many=True)
#         if serializer.is_valid(raise_exception=True):
#             serializer.save()
#             return Response(util.success(self, 'Test Records Created Successfully.'))
