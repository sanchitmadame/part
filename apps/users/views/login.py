import json
import random
from datetime import datetime
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.timezone import get_current_timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.master import util
from apps.master.util import hubspot_contact_creation
from apps.accounts.services.permission_service import PermissionService
from apps.referral.models import Referral
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.models import AccountType
from apps.users.notification import EmailNotification
# MIGRATED: Update serializers to use new models
# Note: UserSerializer doesn't exist yet, using basic dict for now
from apps.profiles.serializers.profile_detail import UserProfileDetailSerializer
from apps.users.serializers import AccountTypeSerializers

GOOGLE_ID_TOKEN_INFO_URL = 'https://www.googleapis.com/oauth2/v3/tokeninfo'
GOOGLE_ACCESS_TOKEN_OBTAIN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USER_INFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'



# admin login
class AuthLoginView(APIView):

    def post(self, request):
        try:
            s_email_address = request.data.get('email')
            s_password = request.data.get('password')

            if s_email_address is not None and s_password is not None:
                pass
            else:
                return Response(util.error(self, 'Invalid email address or password provided in request'))

            s_email_address = s_email_address.lower()
            user = authenticate(request, email=s_email_address, password=s_password)

            if user is not None:
                refresh = DynamicRefreshToken.for_user(user)
                refresh_token = str(refresh)
                access_token = str(refresh.access_token)
                try:
                    obj_userauth = User.objects.get(primary_email=user)
                    serializers_userauth = {"id": str(obj_userauth.user_id), "email": obj_userauth.primary_email, "is_active": obj_userauth.is_active}
                except User.DoesNotExist:
                    return Response(util.error(self, "User does not exist"), status=404)

                # MIGRATED: Use new User model fields
                obj_profiletable = UserProfileDetail.objects.filter(user=obj_userauth).first()

                # MIGRATED: Check admin permissions using new permission system
                if obj_userauth.is_superuser or obj_userauth.is_staff:
                    serializers_profiletable = None
                else:
                    return Response(util.error(self, "You are a Customer not allowed to login in Admin Port."))

                if not obj_userauth.is_active:
                    return Response(util.error(self, "Your Admin account is suspended."))

                if obj_profiletable is not None:
                    objprofile = UserProfileDetail.objects.get(user=obj_userauth)
                    serializers_profiletable = UserProfileDetailSerializer(objprofile).data
                else:
                    serializers_profiletable = None

                # MIGRATED: Login count tracking moved to audit module
                # try:
                #     obj_userauth.login_count += 1
                #     obj_userauth.save()
                # except:
                #     obj_userauth.login_count += 0
                #     obj_userauth.save()

                # MIGRATED: Account type logic simplified
                serializers_accounttype = None

                # MIGRATED: Use new permission service
                user_permissions = PermissionService.get_user_permissions(obj_userauth)
                distinct_action_data = []

                # Convert new permission format to legacy format for backward compatibility
                for permission in user_permissions:
                    distinct_action_data.append({
                        "id": permission.get('resource_id'),
                        "sub_resource_name": permission.get('resource_name'),
                        "main_resource_name": permission.get('main_resource_name'),
                        "main_resource_id": permission.get('main_resource_id'),
                        "button_type": permission.get('button_type', 'default'),
                        "action_data": permission.get('actions', [])
                    })

                if obj_userauth.is_two_factor_auth_active is True:
                    email_status = util.otp_send(self, obj_userauth)
                    if email_status:
                        return Response(util.success(self, "Otp verification mail has been sent"))

                response_data = {
                    'token': {
                        'refresh': refresh_token,
                        'access': access_token,
                    },
                    "user_data": serializers_userauth,
                    "account_type": serializers_accounttype,
                    "user_profile": serializers_profiletable,
                    "user_permission": distinct_action_data,
                }

                return Response(util.success(self, response_data))

            else:
                return Response(util.error(self, 'Password is wrong'), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


# user frontend login
class AuthUserLoginView(APIView):

    def post(self, request):
        try:
            s_email_address = request.data.get('email')
            s_password = request.data.get('password')

            # Check if email is provided in the request data
            if s_email_address is None:
                return Response({'error': 'Email address is required'}, status=400)

            s_email_address = s_email_address.lower()
            user = authenticate(request, email=s_email_address, password=s_password)

            # check if user is requested for delete-acc and try to reactivate his/her account
            if not user:
                inactive_user = User.objects.filter(email=s_email_address, is_active=False).first()
                if inactive_user:
                    if inactive_user.delete_requests.filter(request_type='0', remark='1').exists():
                        return Response(util.success(self, msg={'is_account_reactivate_request': True}), status=200)

            if user is not None:
                refresh = DynamicRefreshToken.for_user(user)
                refresh_token = str(refresh)
                access_token = str(refresh.access_token)
                obj_userauth = User.objects.get(primary_email=user)

                try:
                    obj_accounttype = AccountType.objects.get(user_type=3)
                except AccountType.DoesNotExist:
                    return Response(util.error(self, "Account Type does not exist"))

                # MIGRATED: Check if user is admin trying to login to customer port
                if obj_userauth.is_superuser or obj_userauth.is_staff:
                    return Response(util.error(self, "You are an Admin not allowed to login in Customer Port."))

                objprofile = UserProfileDetail.objects.get(user=obj_userauth)
                if obj_userauth.is_two_factor_auth_active is True:
                    email_status = util.otp_send(self, obj_userauth)

                    if email_status:
                        context = {'is_two_factor_auth_active': True}
                        return Response(util.success(self, context))

                try:
                    obj_userauth.login_count += 1
                    obj_userauth.save()
                except:
                    obj_userauth.login_count += 0
                    obj_userauth.save()

                serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
                serializers_profiletable = UserProfileDetailSerializer(objprofile).data

                # MIGRATED: Account type logic simplified
                serializers_account_type = None

                # MIGRATED: Family member logic will be handled by relationships module
                # For now, return empty list until relationships module is migrated
                serializers_familymemberuser = []

                response_data = {
                    'token': {
                        'refresh': refresh_token,
                        'access': access_token,
                    },
                    "user_data": serializers_userauth,
                    "account_type": serializers_account_type,
                    "user_profile": serializers_profiletable,
                    "invited_user": serializers_familymemberuser
                }

                return Response(util.success(self, response_data))
            else:
                # Handle the case where authentication fails
                return Response(util.error(self, "Invalid credentials"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def get(self, request):
        try:
            s_email_address = request.GET.get('email')
            email_address = s_email_address.lower()
            try:
                obj_userauth = User.objects.get(primary_email=email_address)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))

            try:
                obj_accounttype = AccountType.objects.get(user_type=3)
            except AccountType.DoesNotExist:
                return Response(util.error(self, "Account Type does not exist"))

            # MIGRATED: Family member logic will be handled by relationships module
            # For now, return empty list until relationships module is migrated
            serializers_familymemberuser = []

            return Response(util.success(self, serializers_familymemberuser))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


def generate_tokens_for_user(user):
    serializer = TokenObtainPairSerializer()
    token_data = serializer.get_token(user)
    access_token = token_data.access_token
    refresh_token = token_data
    return access_token, refresh_token


def generate_tokens_for_user(user):
    """
    Generate access and refresh tokens for the given user
    """
    serializer = TokenObtainPairSerializer()
    token_data = serializer.get_token(user)
    access_token = token_data.access_token
    refresh_token = token_data
    return access_token, refresh_token


def google_get_access_token(*, code: str, redirect_uri: str) -> str:
    data = {
        'code': code,
        'client_id': settings.GOOGLE_OAUTH2_CLIENT_ID,
        'client_secret': settings.GOOGLE_OAUTH2_CLIENT_SECRET,
        'redirect_uri': redirect_uri,
        'grant_type': 'authorization_code'
    }

    response = requests.post(GOOGLE_ACCESS_TOKEN_OBTAIN_URL, data=data)
    if not response.ok:
        raise ValidationError('Failed to obtain access token from Google.')

    access_token = response.json()['access_token']
    return access_token


def get_google_user_info(access_token):
    user_info_url = 'https://www.googleapis.com/oauth2/v3/tokeninfo'
    headers = {'Authorization': f'Bearer {access_token}'}

    response = requests.get(user_info_url, headers=headers)

    if response.status_code == 200:
        user_info = response.json()
        return user_info
    else:
        return None


class GoogleLoginApi(APIView):
    class InputSerializer(serializers.Serializer):
        code = serializers.CharField(required=False)
        error = serializers.CharField(required=False)

    def get(self, request, *args, **kwargs):
        input_serializer = self.InputSerializer(data=request.GET)
        input_serializer.is_valid(raise_exception=True)

        validated_data = input_serializer.validated_data

        code = validated_data.get('code')
        error = validated_data.get('error')

        # login_url = f'{settings.SITE_URL}/login'
        login_url = 'https://devapi.partment.co/api/v2/auth/login/google/'
        if error or not code:
            params = urlencode({'error': error})
            return redirect(f'{login_url}?{params}')

        redirect_uri = f'{settings.SITE_URL}/google/'
        access_token = google_get_access_token(
            code=code, redirect_uri="https://devapi.partment.co/api/v2/auth/login/google/"
        )

        user_data = get_google_user_info(access_token=access_token)

        try:
            user = User.objects.get(primary_email=user_data['email'])
            try:
                obj_accounttype = AccountType.objects.get(user_type=2)
            except Exception as e:
                obj_accounttype = None
            access_token, refresh_token = generate_tokens_for_user(user)
            serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
            serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
            try:
                objprofile = UserProfileDetail.objects.get(user=user)
            except Exception as e:
                objprofile = None
            serializers_profiletable = UserProfileDetailSerializer(objprofile).data
            response_data = {
                'token': {
                    'refresh': str(refresh_token),
                    'access': str(access_token),
                },
                "user_data": serializers_userauth,
                "account_type": serializers_accounttype,
                "user_profile": serializers_profiletable
            }
            return Response(response_data)
        except User.DoesNotExist:
            username = user_data['email'].split('@')[0]
            first_name = user_data.get('given_name', '')
            last_name = user_data.get('family_name', '')

            password = random.randint(1000, 9999)

            try:
                obj_accounttype = AccountType.objects.get(user_type=2)
            except Exception as e:
                return Response(util.error(self, "Something went Wrong!", str(e)))

            user = User.objects.create_user(
                email=user_data['email'].lower(),
                password=password,
            )
            access_token, refresh_token = generate_tokens_for_user(user)
            serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
            serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
            try:
                objprofile = UserProfileDetail.objects.get(user=user)
            except Exception as e:
                objprofile = None
            serializers_profiletable = UserProfileDetailSerializer(objprofile).data

            response_data = {
                'token': {
                    'refresh': str(refresh_token),
                    'access': str(access_token),
                },
                "user_data": serializers_userauth,
                "account_type": serializers_accounttype,
                "user_profile": serializers_profiletable
            }
            return Response(response_data)


class OTPVerificationView(APIView):
    def post(self, request):
        try:
            email = request.data.get('email')
            lowercase_email = email.lower()
            otp = request.data.get('otp')

            try:
                user = User.objects.get(primary_email=lowercase_email, otp=otp, is_otp_expired=False)
            except User.DoesNotExist:
                user = None

            if user:
                now = timezone.now()
                if now > user.otp_expire_at:
                    return Response(util.error(self, "OTP expired"))
                else:
                    user.is_otp_expired = True
                    user.save()
                    return Response(util.success(self, "OTP verified successfully"))
            else:
                return Response(util.error(self, "Invalid OTP"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class SocialMediaLoginSignupAPI(APIView):
    def post(self, request):
        try:
            data = request.data
            email = data.get('email', None)
            name = data.get('name', '')
            referral_code = data.get('referral_code', None)
            name_list = name.split()

            if email is not None:
                user = User.objects.filter(email=email).first()
                if user:
                    if len(name_list) >= 2:
                        first_name, last_name = name_list[0], name_list[1]
                    elif len(name_list) == 1:
                        first_name, last_name = name_list[0], ''
                    else:
                        first_name, last_name = '', ''

                    user.is_active = True
                    user.save()

                    refresh = DynamicRefreshToken.for_user(user)
                    refresh_token = str(refresh)
                    access_token = str(refresh.access_token)
                    obj_userauth = User.objects.get(primary_email=user)
                    serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}

                    try:
                        obj_userauth.login_count += 1
                        obj_userauth.save()
                    except:
                        obj_userauth.login_count += 0
                        obj_userauth.save()

                    profile_table = UserProfileDetail.objects.filter(user=obj_userauth).first()

                    if not profile_table:
                        profile_table = UserProfileDetail.objects.create(
                            user=obj_userauth, first_name=first_name, last_name=last_name,
                            i_agree_on_terms_and_conditions=True
                        )

                    serializers_profiletable = UserProfileDetailSerializer(profile_table).data

                    if obj_userauth.user_account_type_id is not None:
                        obj_accounttype = AccountType.objects.get(user_type=obj_userauth.user_account_type_id.user_type)
                    else:
                        obj_accounttype = None

                    if obj_userauth.is_two_factor_auth_active is True:
                        email_status = util.otp_send(self, obj_userauth)
                        if email_status:
                            return Response(util.success(self, "Otp verification mail has been sent"))

                    if obj_accounttype:
                        serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
                    else:
                        serializers_accounttype = None

                    response_data = {
                        'token': {
                            'refresh': refresh_token,
                            'access': access_token,
                        },
                        "user_data": serializers_userauth,
                        "account_type": serializers_accounttype,
                        "user_profile": serializers_profiletable
                    }

                    if not obj_userauth.hubspot_vid:
                        # hubspot contact sync
                        hubspot_response, hubspot_msg = hubspot_contact_creation(record=obj_userauth, creation_type=1)

                    return Response(util.success(self, response_data))

                else:
                    # if email not registered before on our system
                    if len(name_list) >= 2:
                        first_name, last_name = name_list[0], name_list[1]
                    elif len(name_list) == 1:
                        first_name, last_name = name_list[0], ''
                    else:
                        first_name, last_name = '', ''

                    obj_userauth = User.objects.create_user(email=email.lower(), is_login_by_social_login=True)

                    obj_profiletable = UserProfileDetail.objects.create(
                        user=obj_userauth, first_name=first_name, last_name=last_name,
                        i_agree_on_terms_and_conditions=True
                    )
                    if referral_code:
                        referrer_user = User.objects.filter(referral_code=referral_code).first()

                        # Ensure referrer_user is not None
                        if referrer_user is not None:
                            # referral_user_auth = UserAuthSerializers(referrer_user).data
                            obj_userauth.is_referred_user = True
                            obj_userauth.save()

                            referral = Referral.objects.create(
                                reffer_to=obj_userauth.primary_email,
                                curr_stage="Stage2",
                                campaign_code=None,
                                referral_code=referral_code,
                                reffer_by=referrer_user,
                                referral_apply_dt=datetime.now(tz=get_current_timezone()),
                                reffer_status="Pending",
                                is_coupon_allocated=False
                            )

                            en = EmailNotification()
                            email_status = (
                                    en.send_email(
                                        user.email, "Successfully Used a Referral Code", "", "referee",
                                        data={"username": obj_userauth.userprofiledetail.first_name or None,
                                              "referral": referrer_user.userprofiledetail.first_name or "Referral"}
                                    )
                                    and en.send_email(
                                referrer_user.email, "Referral Code Was Successfully Used", "", "referral",
                                data={"username": referrer_user.userprofiledetail.first_name or None,
                                      "referee": obj_userauth.userprofiledetail.first_name or "referee"})
                            )


                    obj_userauth.is_active = True
                    obj_userauth.is_admin = False
                    obj_userauth.save()
                    serializers_userauth = {"id": str(obj_userauth.user_id), "email": obj_userauth.primary_email, "is_active": obj_userauth.is_active}

                    try:
                        obj_userauth.login_count += 1
                        obj_userauth.save()
                    except:
                        obj_userauth.login_count += 0
                        obj_userauth.save()

                    if obj_profiletable is not None:
                        serializers_profiletable = UserProfileDetailSerializer(obj_profiletable).data
                    else:
                        serializers_profiletable = None

                    if obj_userauth.user_account_type_id is not None:
                        obj_accounttype = AccountType.objects.get(user_type=obj_userauth.user_account_type_id.user_type)
                    else:
                        obj_accounttype = None

                    if obj_userauth.is_two_factor_auth_active is True:
                        email_status = util.otp_send(self, obj_userauth)
                        if email_status:
                            return Response(util.success(self, "Otp verification mail has been sent"))

                    if obj_accounttype:
                        serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
                    else:
                        serializers_accounttype = None

                    refresh = DynamicRefreshToken.for_user(obj_userauth)
                    refresh_token = str(refresh)
                    access_token = str(refresh.access_token)

                    response_data = {
                        'token': {
                            'refresh': refresh_token,
                            'access': access_token,
                        },
                        "user_data": serializers_userauth,
                        "account_type": serializers_accounttype,
                        "user_profile": serializers_profiletable,
                    }

                    # hubspot contact sync
                    hubspot_response, hubspot_msg = hubspot_contact_creation(record=obj_userauth, creation_type=1)

                    if hubspot_response is not None:
                        response_data['hubspot_response_status'] = hubspot_response.status_code
                        if hubspot_response.status_code == 200:
                            response_data['hubspot_response'] = hubspot_response.json()
                        else:
                            response_data['hubspot_response'] = hubspot_msg
                    else:
                        response_data['hubspot_response'] = hubspot_msg

                    return Response(util.success(self, response_data))
            else:
                return Response(util.error(self, "Email not found"))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))