from datetime import datetime

from cryptography.fernet import InvalidToken
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.master import util
from apps.master.util import hubspot_contact_creation
from apps.properties.models import PropertyPurchaseLead
from apps.referral.models import Referral
from apps.users.mange_fernet import ManageFernet
# MIGRATED: Use new User model instead of UserAuth
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.models import AccountType, EmailLog, UserEmailChangeLog
from apps.users.notification import EmailNotification
from apps.users.serializers import (
    AccountTypeSerializers, UserEmailChangeLogSerializers,
    SignupWriteSerializer, PasswordAndSecuritySerializer, SignUpSuperUserSerializer,
    ProfileTableSerializer
)


class SendMailApi(APIView):
    def get(self, request, ):
        send_mail("hello", "hello", "a.leocoders@gmail.com", ["amit@yopmail.com"])
        return Response(util.success(self, 'mail successfully'))


class AccountTypeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        try:
            data = request.data
            i_user_type = data.get('user_type')
            if AccountType.objects.filter(user_type=i_user_type).exists():
                return Response(util.error(self, "User account already exists."))
            else:
                AccountType.objects.create(user_type=i_user_type)
                return Response(util.success(self, 'Account Type created successfully'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def get(self, request, format=None, id=None):
        try:
            if id is None:
                obj_account_type = AccountType.objects.all()
                obj_account_type_serializers = AccountTypeSerializers(
                    obj_account_type, many=True).data
                return Response(util.success(self, obj_account_type_serializers))
            else:
                if AccountType.objects.filter(id=id).exists():
                    obj_account_type = AccountType.objects.get(id=id)
                    obj_account_type_serializers = AccountTypeSerializers(
                        obj_account_type)
                    return Response(util.success(self, obj_account_type_serializers.data))
                else:
                    return Response(util.error(self, 'AccountType id not match'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))

    def delete(self, request, format=None, id=None):
        try:
            if id is not None:
                if AccountType.objects.filter(id=id):
                    AccountType.objects.get(id=id).delete()
                    return Response(util.success(self, 'AccountType is successfully deleted'))
                else:
                    return Response(util.error(self, "AccountType Id Not Match"))
            else:
                return Response(util.success(self, 'id is invalid'))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class VerifyEmail(APIView):
    def post(self, request, format=None, id=None):
        try:
            code = request.GET.get('code')
            if code:
                mf = ManageFernet()
                en_code = code.encode('utf-8')
                try:
                    uid, email = mf.decrypt(en_code)
                    uid = int(uid)
                except InvalidToken:
                    return Response(util.error(self, "Invalid code format"))
                except ValueError:
                    return Response(util.error(self, "Invalid user ID format"))
                try:
                    user_obj = User.objects.get(primary_email=email)
                except User.DoesNotExist:
                    return Response(util.error(self, "User does not exist"))

                log = EmailLog.objects.filter(sent_to=user_obj, unique_code=code).last()
                if log and log.unique_code == code:
                    current_time = timezone.now()
                    current_time_in_log_timezone = current_time.astimezone(log.expires_at.tzinfo)
                    if current_time_in_log_timezone < log.expires_at and log.is_expired == False:
                        log.is_expired = True
                        user_obj.is_verified = True
                        user_obj.is_active = True
                        user_obj.save()
                        log.save()

                        refresh = DynamicRefreshToken.for_user(user_obj)
                        refresh_token = str(refresh)
                        access_token = str(refresh.access_token)
                        obj_userauth = User.objects.get(primary_email=user_obj)
                        serializers_userauth = {"id": str(user_obj.user_id), "email": user_obj.primary_email, "is_active": user_obj.is_active}

                        obj_profiletable = UserProfileDetail.objects.filter(user=obj_userauth).first()
                        if obj_profiletable is not None:
                            objprofile = UserProfileDetail.objects.get(user=obj_userauth)
                            serializers_profiletable = {"id": str(objprofile.profile_detail_id), "first_name": objprofile.first_name, "last_name": objprofile.last_name}
                        else:
                            serializers_profiletable = None

                        if obj_userauth.user_account_type_id is not None:
                            obj_accounttype = AccountType.objects.get(
                                user_type=obj_userauth.user_account_type_id.user_type)
                            serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
                        else:
                            obj_accounttype = None
                            serializers_accounttype = None

                        is_referred = False
                        referral = Referral.objects.filter(reffer_to=user_obj.email).first()
                        if user_obj.is_referred_user is True or referral:
                            is_referred = True

                        response_data = {
                            'token': {
                                'refresh': refresh_token,
                                'access': access_token,
                            },
                            "user_data": serializers_userauth,
                            "user_account_type_id": serializers_accounttype,
                            "user_profile": serializers_profiletable,
                            "is_referred": is_referred
                        }

                        return Response(util.success(self, response_data))

                    else:
                        return Response(util.error(self, "Code is expired!"))
                else:
                    return Response(util.error(self, "User already verified please login and Invalid code,expired"))
            else:
                return Response(util.error(self, "User not Found"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class UpdateProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def patch(self, request):
        return self.put(request)

    def put(self, request):
        try:
            user_id = request.query_params.get("user_id")
            if not user_id:
                return Response(util.error(self, 'Required query-param: user_id'), status=400)

            profile = UserProfileDetail.objects.get(user=user_id)
            serializer = ProfileTableSerializer(data=request.data, instance=profile, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "User profile updated successfully."))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except UserProfileDetail.DoesNotExist as e:
            return Response(util.error(self, 'UserProfileDetail does not exist.', str(e)), status=404)
        except Exception as e:
            return Response(util.error(self, 'Something went wrong.', str(e)), status=400)


def calculate_otp_expiry():
    expire_at = timezone.now() + timezone.timedelta(minutes=10)
    return expire_at


# update email api individual
class UpdateEmailView(APIView):
    def post(self, request, id=None, format=None):
        try:
            user_id = request.GET.get("user_id")
            if user_id:
                s_new_email = request.data.get("new_email")
                s_old_email = request.data.get("old_email")

                if s_new_email and s_old_email != s_new_email:
                    user_instance = User.objects.get(id=user_id)

                    otp, email_status = util.otpsend(base=None, user=s_new_email)
                    otp_expire_at = calculate_otp_expiry()

                    email_change_log = UserEmailChangeLog.objects.create(
                        user=user_instance,  # Assign the User instance
                        old_email=s_old_email,
                        new_email=s_new_email,
                        otp=otp,
                        otp_expire_at=otp_expire_at,
                        is_expired=False,
                        is_email_change_successful=False,
                    )

                    serializer = UserEmailChangeLogSerializers(email_change_log)
                    serialized_data = serializer.data

                    return Response(util.success(self, serialized_data))
                else:
                    return Response(util.error(self, "Email already exist"))
            else:
                return Response(util.error(self, "User not found."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class EmailupdateView(APIView):
    def put(self, request):
        try:
            data = request.data
            i_useremailchangelog = data.get('useremailchangelog_id')
            i_user = data.get('user_id')
            s_old_email = data.get('old_email')
            s_new_email = data.get('new_email')
            i_otp = data.get('otp')

            user_obj = User.objects.get(id=i_user)

            email_change_log = UserEmailChangeLog.objects.get(id=i_useremailchangelog)

            if email_change_log.is_expired:
                return Response(util.error(self, "OTP already used."))

            if email_change_log.is_expired or email_change_log.otp_expire_at < timezone.now():
                return Response(util.error(self, "OTP expired."))

            if i_otp == email_change_log.otp:
                user_obj.email = s_new_email
                user_obj.save()

                email_change_log.is_email_change_successful = True
                email_change_log.is_expired = True
                email_change_log.save()

                return Response(util.success(self, "Email address updated successfully."))
            else:
                return Response(util.error(self, "Invalid OTP."))
        except User.DoesNotExist:
            return Response(util.error(self, "User not found."))
        except UserEmailChangeLog.DoesNotExist:
            return Response(util.error(self, "Email change log not found."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class PasswordAndSecurityView(APIView):
    def post(self, request):
        try:
            serializer = PasswordAndSecuritySerializer(data=request.data)
            if serializer.is_valid():
                user = serializer.save()
                email_status = util.otp_send_password(self, user)
                if email_status:
                    return Response(util.success(self, "Otp verification mail has been sent"))
                else:
                    return Response(util.success(self, "Password updated successfully."))
            else:
                errors = serializer.errors
                return Response(util.error(self, msg=errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class TwoFactorAuthentication(APIView):
    def post(self, request):
        try:
            user_id = request.query_params.get('user_id')
            if not user_id:
                raise Exception('Required query-param: user_id')

            user = User.objects.get(id=int(user_id))
            is_two_factor_auth_active = request.data.get('is_two_factor_auth_active')
            if is_two_factor_auth_active is None:
                raise Exception('Required field: is_two_factor_auth_active')


            user.is_two_factor_auth_active = is_two_factor_auth_active
            user.two_factor_auth_update_date = datetime.now().date()
            user.save()
            if is_two_factor_auth_active :
                return Response(util.success(self, "Two-factor authentication activated successfully."))
            else:
                return Response(util.success(self, "Two-factor authentication deactivated successfully."))

        except User.DoesNotExist:
            return Response(util.error(self, 'User does not exist.'), status=404)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class ForgotPassword(APIView):
    def post(self, request):
        try:
            email = request.data.get('email').lower()
            if email is None:
                return Response(util.error(self, 'Email address is missing'))

            if email:
                try:
                    obj_user = User.objects.get(primary_email=email)
                except User.DoesNotExist:
                    return Response(util.error(self, 'User does not exist'))
            else:
                return Response(util.error(self, 'Wrong email address'))

            if obj_user.is_active == True:
                mf = ManageFernet()
                code = mf.encrypt(obj_user.user_id, obj_user.primary_email)
                code = code.decode('utf-8')
                en = EmailNotification()
                data = {'code': code, 'email': email}
                email_status = en.send_email(obj_user.primary_email, 'Partment - Welcome', code, 'welcome', data)
                expires_at = timezone.now() + timezone.timedelta(hours=4)
                EmailLog.objects.get_or_create(sent_to=obj_user, email_sent_status=email_status, unique_code=code,
                                               email_type="verification", expires_at=expires_at,
                                               remarks='Email verification code sent successfully')
                if email_status:
                    return Response(util.success(self, 'Verification email verified successfully. Please verify the email to to activate your account'))
                else:
                    return Response(util.error(self, "Email sending failed. Please try again."))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class SignUpSuperUser(APIView):

    def handle_exception(self, exc):
        try:
            d = super().handle_exception(exc)
            d.data = util.error(self, msg=d.data['detail'])
            return d
        except Exception as e:
            return Response(util.error(self, 'Something went wrong', str(e)), status=400)

    def post(self, request):
        try:
            serializer = SignUpSuperUserSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(util.success(self, "Superuser login successful"))
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, msg=errors), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


class UserDetailView(APIView):
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            if user_id:
                user = User.objects.get(id=user_id)
                objprofile = UserProfileDetail.objects.get(user=user)

                serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
                serializers_profiletable = {"id": str(objprofile.profile_detail_id), "first_name": objprofile.first_name, "last_name": objprofile.last_name}
                serializers_accounttype = AccountTypeSerializers(user.user_account_type_id).data
                user_has_had_shares = PropertyPurchaseLead.objects.filter(user=user).exists()
                response_data = {
                    "can_delete_account": not user_has_had_shares,
                    "user_data": serializers_userauth,
                    "user_profile": serializers_profiletable,
                    "user_account_type": serializers_accounttype
                }
                return Response(util.success(self, response_data))
            else:
                return Response(util.error(self, "User not found"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


# NEW IMPLEMENTATION
class SignUpView(APIView):
    def post(self, request):
        try:
            if User.objects.filter(primary_email=request.data['email']).exists():
                return Response(util.error(self, 'email already exists.'.title(), 'email already exists.'.title()), status=400)

            response_data = {
                "message": "Verification email sent successfully. Please verify the email to activate your account",
                "hubspot_response_status": None, "hubspot_response": None, "verify_status": True
            }

            serializer = SignupWriteSerializer(data=request.data)

            if serializer.is_valid():
                user = serializer.save()
            else:
                errors = util.format_serializer_errors(ser_errors=serializer.errors)
                return Response(util.error(self, errors), status=400)

            hubspot_response, hubspot_msg = hubspot_contact_creation(record=user, creation_type=1)
            if hubspot_response is not None:
                response_data['hubspot_response_status'] = hubspot_response.status_code
                if hubspot_response.status_code == 200:
                    response_data['hubspot_response'] = hubspot_response.json()
                else:
                    response_data['hubspot_response'] = hubspot_msg
            else:
                response_data['hubspot_response'] = hubspot_msg

            email_status, email_msg = send_signup_email_notification(user=user, password=request.data.get('password'))
            if email_status:
                return Response(util.success(self, response_data))
            else:
                return Response(util.error(self, "Invalid data please try again.", email_msg), status=400)
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)), status=400)


def send_signup_email_notification(user, password):
    try:
        # Encrypt user ID and email
        mf = ManageFernet()
        code = mf.encrypt(user.user_id, user.primary_email)
        code = code.decode('utf-8')

        # Send verification email
        en = EmailNotification()
        data = {'code': code, 'email': user.primary_email, 'password': password}
        email_status = en.send_email(user.primary_email, 'Partment - Welcome', code, 'welcome', data)
        # Create an EmailLog entry
        expires_at = timezone.now() + timezone.timedelta(hours=4)
        email_log = EmailLog.objects.get_or_create(
            sent_to=user, email_sent_status=email_status, unique_code=code,
            email_type="verification", expires_at=expires_at,
            remarks='Email verification code sent successfully'
        )
        return email_status, 'success'
    except Exception as e:
        return None, str(e)
