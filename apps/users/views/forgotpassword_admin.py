from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.master import util
from apps.users.mange_fernet import ManageFernet
from apps.users.notification import EmailNotification
from apps.accounts.models import User
from apps.profiles.models import UserProfileDetail
from apps.users.models import EmailLog, AccountType
from apps.users.serializers import AccountTypeSerializers


class ForgetPasswordAPIView(APIView):

    def post(self, request):
        # try:
        email = request.data.get('email')
        lowercase_email = email.lower()

        if lowercase_email:
            try:
                user_obj = User.objects.get(primary_email=lowercase_email)
            except User.DoesNotExist:
                return Response(util.error(self, "User does not exist"))
        if user_obj:

            mf = ManageFernet()
            code = mf.encrypt(user_obj.id, user_obj.primary_email)
            code = code.decode('utf8')
            en = EmailNotification()

            try:
                profiletable_obj = UserProfileDetail.objects.get(user=user_obj)
            except UserProfileDetail.DoesNotExist:
                return Response(util.error(self, "User profile does not exist"))

            # MIGRATED: Role logic simplified - will be handled by new permission system
            rolename = "Admin Role"

            data = {
                'username': profiletable_obj.first_name,
                'code': code,
                'rolename': rolename,
            }

            email_status = en.send_email(user_obj.primary_email, 'Parment - Password Reset', code, 'admin reset password',
                                         data)
            expires_at = timezone.now() + timezone.timedelta(hours=4)
            EmailLog.objects.get_or_create(sent_to=user_obj, email_sent_status=email_status,
                                           unique_code=code, email_type="reset password", expires_at=expires_at)
            if email_status:
                return Response(util.success(self, "Password reset link has been sent to your registered email"))

            else:
                return Response(util.error(self, "Email sending failed. Please try again."))

                # except Exception as e:
        #     return Response(util.error(self,"Something went Wrong!", str(e)))    


class PasswordResetApiView(APIView):
    def post(self, request):
        """
        API to set new password

        code param:
        password param:
        """

        try:
            data = request.data
            email_address = data.get('email').lower()

            try:
                obj_user = User.objects.get(primary_email=email_address)
            except User.DoesNotExist:
                return Response(util.error(self, "User Already Exists With Email Address."))

            mf = ManageFernet()
            code = mf.encrypt(obj_user.user_id, obj_user.primary_email)
            code = code.decode('utf-8')

            # Send verification email
            en = EmailNotification()
            data = {
                'code': code
            }
            email_status = en.send_email(obj_user.primary_email, 'Parment - Password Reset', code, 'user reset password', data)
            expires_at = timezone.now() + timezone.timedelta(hours=4)
            # Create an EmailLog entry
            expires_at = timezone.now() + timezone.timedelta(hours=4)

            EmailLog.objects.get_or_create(sent_to=obj_user, email_sent_status=email_status,
                                           unique_code=code, email_type="reset password", expires_at=expires_at)

            if email_status:
                return Response(util.success(self, "Password reset link has been sent to your registered email"))
            else:
                return Response(util.error(self, "Invalid data please try again."))

        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))


class VerifyOTPAdminView(APIView):
    def post(self, request):
        try:
            email = request.data.get('email')
            lowercase_email = email.lower()
            otp = request.data.get('otp')
            try:
                user = User.objects.get(primary_email=lowercase_email, otp=otp)
            except User.DoesNotExist:
                return Response(util.error(self, "OTP does not match."))

            if user:
                now = timezone.now()
                if now > user.otp_expire_at:
                    return Response(util.error(self, "OTP expired"))
                else:
                    refresh = DynamicRefreshToken.for_user(user)
                refresh_token = str(refresh)
                access_token = str(refresh.access_token)
                obj_userauth = User.objects.get(primary_email=user.primary_email)
                serializers_userauth = {"id": str(user.user_id), "email": user.primary_email, "is_active": user.is_active}
                try:
                    obj_userauth.login_count += 1
                    obj_userauth.save()
                except Exception:
                    obj_userauth.login_count = 0
                    obj_userauth.save()
                obj_profiletable = UserProfileDetail.objects.filter(user=obj_userauth).first()
                if obj_profiletable is not None:
                    objprofile = UserProfileDetail.objects.get(user=obj_userauth)
                    serializers_profiletable = {"id": str(objprofile.profile_detail_id), "first_name": objprofile.first_name, "last_name": objprofile.last_name}
                else:
                    serializers_profiletable = None

                if obj_userauth.user_account_type_id is not None:
                    obj_accounttype = AccountType.objects.get(user_type=obj_userauth.user_account_type_id.user_type)
                    serializers_accounttype = AccountTypeSerializers(obj_accounttype).data
                else:
                    obj_accounttype = None
                    serializers_accounttype = None

                # MIGRATED: Permission logic simplified - will be handled by new permission system
                distinct_action_data = []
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
                return Response(util.error(self, "OTP is not correct"))
        except Exception as e:
            return Response(util.error(self, "Something went Wrong!", str(e)))
