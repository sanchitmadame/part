from django.db import transaction
from django.utils import timezone
from rest_framework import status

from ..models import User
from ..serializers import EmailVerifyRequestSerializer, EmailVerificationRequestSerializer
from ..utils.profile_utils import derive_legacy_flags_from_profile
from ...common.helpers.response import CustomResponse
from ...common.helpers.CloudWatch.formatters import CustomLogger
from ...common.helpers.custom_exception import CustomAPIException
from ..tasks.email_notification import send_signup_email_notification_task
from apps.reference.models import EmailType
from apps.common.crypto.fernet import ManageFernet

# Imports for legacy data patching
from apps.users.models import UserAuth, ProfileTable
from apps.investor.models import UserOrder
from apps.landlord.models import LandlordProperty
from apps.properties.models import PropertyPurchaseLead
from apps.users.serializers import (
    UserAuthSerializers,
    AccountTypeSerializers,
    ProfileTableSerializers,
)


class UserEmailView:
    __slots__ = ["_request"]

    cust_response = CustomResponse()
    custom_logger = CustomLogger()
    # Dynamically look up the id for EMAIL_VERIFICATION
    @property
    def email_type_id(self):
        return EmailType.objects.get(email_type='EMAIL_VERIFICATION').id


    def __init__(self, _request):

        self._request = _request


    def email_verify(self):
        try:
            try:
                code = self._request.query_params.get('code')
                redirect = self._request.query_params.get('redirect')
                email_request_serializer = EmailVerifyRequestSerializer(data = {"code":code, "redirect":redirect})
                email_request_serializer.is_valid(raise_exception=True)
                # Decrypt the verification code using Fernet
                mf = ManageFernet()
                try:
                    decrypted_data = mf.decrypt(code.encode("utf-8"))
                    # ManageFernet returns a list with [uid, email] as separate elements
                    if isinstance(decrypted_data, list) and len(decrypted_data) == 2:
                        uid, email = str(decrypted_data[0]), str(decrypted_data[1])
                    else:
                        # Fallback: try to parse as pipe-separated string
                        decrypted_str = str(decrypted_data[0]) if isinstance(decrypted_data, list) else str(decrypted_data)
                        parts = decrypted_str.split('|')
                        if len(parts) != 2:
                            raise ValueError("Invalid decrypted format")
                        uid, email = parts[0], parts[1]
                    
                    if not uid or not email:
                        raise ValueError("Decrypted code missing uid or email")
                except Exception:
                    raise CustomAPIException("Invalid verification code format", 400)
                
                try:
                    user = User.objects.get(user_id=uid, primary_email=email)
                except User.DoesNotExist:
                    raise CustomAPIException("User not found", 404)
                if user.email_verified:
                    return UserEmailView.cust_response.error_response({}, "Email already verified.", 400)
                # Verify the code using VerificationToken (matches email sending logic)
                from apps.accounts.models.tokens import VerificationToken
                from apps.reference.models import EmailType
                
                try:
                    email_type_obj = EmailType.objects.get(email_type='EMAIL_VERIFICATION')
                    token = VerificationToken.objects.get(
                        user=user.user_id,
                        email_type=email_type_obj.id,
                        token_hash=code,
                        target='email',
                        used_at__isnull=True
                    )
                except VerificationToken.DoesNotExist:
                    raise CustomAPIException("Invalid verification code", 400)
                
                current_time = timezone.now()
                if current_time > token.expires_at or token.is_expired:
                    raise CustomAPIException("Verification code has expired", 400)
                
                # Mark token as used
                token.used_at = current_time
                token.is_expired = True
                token.save()
                with transaction.atomic():
                    user.is_active = True
                    user.email_verified = True
                    user.save()
                
                # Generate JWT tokens using new User model directly
                try:
                    from rest_framework_simplejwt.tokens import RefreshToken
                    from apps.accounts.jwt_settings import DynamicRefreshToken
                    from apps.accounts.models.user_role import UserRole

                    refresh = DynamicRefreshToken.for_user(user)
                    refresh["user_id"] = str(user.user_id)
                    refresh["primary_email"] = user.primary_email

                    # Get active profiles from UserRole with optimized query
                    user_roles = (
                        UserRole.objects.filter(user=user, status="ACTIVE")
                        .select_related("profile__persona")
                        .order_by("-updated_at")
                    )

                    all_profile_ids = []
                    active_profile_data = {}

                    if user_roles.exists():
                        all_profile_ids = [str(ur.profile_id) for ur in user_roles]
                        last_active = user_roles.first()

                        active_profile_data = {
                            "id": str(last_active.profile_id),
                            "name": getattr(last_active.profile, "display_name", "Unknown Profile"),
                            "persona": getattr(last_active.profile.persona, "display_name", "Unknown Persona"),
                            "persona_id": str(getattr(last_active.profile.persona, "persona_id", "")) or None,
                        }
                    else:
                        active_profile_data = {
                            "id": None,
                            "name": "No Active Profile",
                            "persona": "No Persona Assigned",
                            "persona_id": None,
                        }

                    refresh["active_profile"] = active_profile_data
                    refresh["active_profiles"] = all_profile_ids

                    # --- Legacy Data Patching ---
                    # Get the legacy UserAuth object to fetch related data.
                    obj_userauth = UserAuth.objects.filter(email=user.primary_email).first()

                    serializers_userauth = None
                    serializers_account_type = None
                    serializers_profiletable = None
                    is_co_owner = False
                    is_landlord = False
                    is_investor = False

                    if obj_userauth:
                        serializers_userauth = UserAuthSerializers(user).data

                        # Fetch related legacy data using the obj_userauth instance
                        account_type_instance = obj_userauth.user_account_type_id
                        if account_type_instance:
                            serializers_account_type = AccountTypeSerializers(account_type_instance).data

                        profile_instance = ProfileTable.objects.filter(user_auth_id=obj_userauth.id).first()
                        if profile_instance:
                            serializers_profiletable = ProfileTableSerializers(profile_instance).data

                        # Determine legacy flags: use profile-based if available, else data-based fallback
                        if active_profile_data and active_profile_data.get('name') not in [None, "No Active Profile"]:
                            flags = derive_legacy_flags_from_profile(active_profile_data['name'])
                            is_co_owner = flags['is_co_owner']
                            is_landlord = flags['is_landlord']
                            is_investor = flags['is_investor']
                        else:
                            # Fallback to data-based logic for users without profiles
                            is_co_owner = PropertyPurchaseLead.objects.filter(user=user).exists()
                            is_landlord = LandlordProperty.objects.filter(user_id=obj_userauth.id).exists() if obj_userauth else False
                            is_investor = UserOrder.objects.filter(user_id=obj_userauth.id).exists() if obj_userauth else False

                    # Build response exactly matching login format
                    response_data = {
                        "status": "success",
                        "code": status.HTTP_200_OK,
                        "message": "Email verified successfully",
                        "data": {
                            "refresh": str(refresh),
                            "access": str(refresh.access_token),
                            "user_id": str(user.user_id),
                            "primary_email": user.primary_email,
                            "active_profiles": all_profile_ids,
                            "active_profile": active_profile_data,
                        },
                        'token': {
                            'refresh': str(refresh),
                            'access': str(refresh.access_token),
                        },
                        "user_data": serializers_userauth,
                        "user_account_type_id": serializers_account_type,
                        "user_profile": serializers_profiletable,
                        "invited_user": None,  # Placeholder for FamilyMemberUser as requested
                        "co_owner": is_co_owner,
                        "landlord": is_landlord,
                        "investor": is_investor,
                    }

                    if redirect:
                        response_data["data"]["redirect_path"] = redirect
                        response_data["redirect_path"] = redirect

                    return UserEmailView.cust_response.success_response(
                        response_data,
                        response_data["message"],
                        response_data["code"],
                    )
                    
                except Exception as e:
                    UserEmailView.custom_logger.log_error(self._request, e, service_name="PartmentAccount", extra={"step": "JWT token generation"})
                    # Fallback response without tokens - simplified format
                    response_data = {
                        "status": "success",
                        "code": status.HTTP_200_OK,
                        "message": "Email verified successfully",
                        "data": {
                            "user_id": str(user.user_id),
                            "primary_email": user.primary_email,
                        },
                        "user_data": None,
                        "user_account_type_id": None,
                        "user_profile": None,
                        "invited_user": None,
                        "co_owner": False,
                        "landlord": False,
                        "investor": False,
                    }
                    if redirect:
                        response_data["data"]["redirect_path"] = redirect
                        response_data["redirect_path"] = redirect
                    return UserEmailView.cust_response.success_response(response_data, response_data["message"], response_data["code"])

            except CustomAPIException as ce:
                return UserEmailView.cust_response.error_response({}, ce.detail["message"], ce.status_code)

            except Exception as e:
                UserEmailView.custom_logger.log_error(self._request, e, service_name="PartmentAccount")
                return UserEmailView.cust_response.error_response({}, str(e), 500)
        except Exception as e:
            # Top-level catch-all for any unhandled errors
            UserEmailView.custom_logger.log_error(self._request, e, service_name="PartmentAccount-UNHANDLED")
            return UserEmailView.cust_response.error_response({}, f"Internal server error: {str(e)}", 500)



    def resend_email_verification(self):
        try:
            email_request_serializer = EmailVerificationRequestSerializer(data = self._request.data)
            email_request_serializer.is_valid(raise_exception=True)
            validated_data = email_request_serializer.data
            email = validated_data.get('email')
            redirect_path = validated_data.get('redirect_path')

            try:
                user = User.objects.get(primary_email=email)
            except User.DoesNotExist:
                raise CustomAPIException("User not found", 404)

            if user.email_verified:
                return UserEmailView.cust_response.error_response({}, "Email already verified.", 400)

            transaction.on_commit(lambda: send_signup_email_notification_task.delay(
                str(user.user_id),
                user.primary_email,
                None,
                redirect_path,
                'verification'
            ))

            return UserEmailView.cust_response.success_response({}, "If an account with this email exists, a confirmation email has been sent.", 200)


        except CustomAPIException as ce:
            return UserEmailView.cust_response.error_response({}, ce.detail["message"], ce.status_code)

        except Exception as e:
            UserEmailView.custom_logger.log_error(self._request, e, service_name="PartmentAccount")
            return UserEmailView.cust_response.error_response({}, str(e), 500)



