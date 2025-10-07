import logging
import secrets
from typing import Any, Dict, List, Optional

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.accounts.models import User, UserPIN
from apps.accounts.services.sms_service import SMSService
from apps.accounts.services.whatsapp_service import WhatsAppService
from apps.common.services.base_service import DomainService
from apps.notifications.tasks.notification_tasks import send_notification_task
from apps.profiles.models import UserAddress, UserProfileDetail
from apps.profiles.services.profile_service import encrypt_profile_data
from apps.reference.models import AddressType, VerificationMethodType

logger = logging.getLogger(__name__)


class AccountSetupService(DomainService):
    """
    Unified service for handling multi-screen account setup flow.
    Provides transaction-safe composite operations for account portal setup.
    """

    def __init__(self):
        super().__init__()
        self.sms_service = SMSService()
        self.whatsapp_service = WhatsAppService()

    def send_verification_code(
        self, user: User, verification_type: str
    ) -> Dict[str, Any]:
        """
        Send verification code via SMS, WhatsApp, or Email.

        Args:
            user: User instance
            verification_type: 'email' or 'phone'

        Returns:
            Dict with success status and message
        """
        try:
            # Generate 6-digit code
            code = str(secrets.randbelow(1_000_000)).zfill(6)

            if verification_type == "email":
                # Build verification URL for frontend consumption
                base_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
                verify_url = f"{base_url.rstrip('/')}/verify-email?code={code}&email={user.primary_email}"

                # Enqueue via Celery notifications task
                try:
                    send_notification_task.delay(
                        template_name="email_verification",
                        recipient_info={"email": user.primary_email},
                        context={
                            "url": verify_url,
                            "code": code,
                            "email": user.primary_email,
                        },
                        channel="EMAIL",
                    )
                except Exception as e:
                    return {
                        "success": False,
                        "message": f"Failed to queue email verification: {str(e)}",
                    }

                self.log_info(
                    "Email verification queued",
                    extra={"user_id": str(user.user_id), "email": user.primary_email},
                )
                return {
                    "success": True,
                    "message": "Email verification queued",
                    "data": {"method": "EMAIL"},
                }

            elif verification_type == "phone":
                # Use user's preferred verification method
                method = (
                    user.verification_method.code if user.verification_method else "SMS"
                )

                if method == "SMS":
                    result = self.sms_service.send_verification_code(
                        user.primary_phone, code
                    )
                elif method == "WHATSAPP":
                    result = self.whatsapp_service.send_verification_code(
                        user.primary_phone, code
                    )
                else:
                    return {"success": False, "message": "Invalid verification method"}

                if result["success"]:
                    self.log_info(
                        f"{method} verification code sent",
                        extra={
                            "user_id": str(user.user_id),
                            "phone": user.primary_phone,
                            "method": method,
                        },
                    )
                    return {
                        "success": True,
                        "message": f"{method} verification code sent",
                        "data": {"method": method},
                    }
                else:
                    return {"success": False, "message": result["message"]}
            else:
                return {"success": False, "message": "Invalid verification type"}

        except Exception as e:
            self.log_error(e, extra={"user_id": str(user.user_id)})
            raise

    @transaction.atomic
    def verify_code_and_update_status(
        self, user: User, verification_type: str, code: str
    ) -> Dict[str, Any]:
        """
        Verify code and update user verification status.

        Args:
            user: User instance
            verification_type: 'email' or 'phone'
            code: Verification code

        Returns:
            Dict with success status and message
        """
        try:
            # TODO: Implement actual verification logic with stored codes
            # This is a placeholder - you'll need to implement actual verification

            if verification_type == "email":
                user.email_verified = True
                user.save()
            elif verification_type == "phone":
                user.phone_verified = True
                user.save()

            self.log_info(
                f"{verification_type} verification successful",
                extra={
                    "user_id": str(user.user_id),
                    "verification_type": verification_type,
                },
            )

            return {
                "success": True,
                "message": "Verification successful",
                "data": {"verified": True, "type": verification_type},
            }

        except Exception as e:
            self.log_error(e, extra={"user_id": str(user.user_id)})
            raise

    @transaction.atomic
    def update_preferences(
        self, user: User, preferences_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update user preferences (language, currency, timezone, verification method).

        Args:
            user: User instance
            preferences_data: Dict containing preference updates

        Returns:
            Dict with success status and message
        """
        try:
            # Get or create profile detail
            profile_detail, created = UserProfileDetail.objects.get_or_create(user=user)

            # Update profile preferences (encrypt PII fields)
            prefs_subset = {}
            if "preferred_language" in preferences_data:
                prefs_subset["preferred_language"] = preferences_data[
                    "preferred_language"
                ]
            if "preferred_currency" in preferences_data:
                prefs_subset["preferred_currency"] = preferences_data[
                    "preferred_currency"
                ]
            if "preferred_timezone" in preferences_data:
                prefs_subset["preferred_timezone"] = preferences_data[
                    "preferred_timezone"
                ]
            if prefs_subset:
                encrypted_prefs = encrypt_profile_data(prefs_subset)
                for field, value in encrypted_prefs.items():
                    setattr(profile_detail, field, value)

            profile_detail.save()

            # Update verification method on user
            if "verification_method" in preferences_data:
                try:
                    verification_method = VerificationMethodType.objects.get(
                        code=preferences_data["verification_method"]
                    )
                    user.verification_method = verification_method
                    user.save()
                except VerificationMethodType.DoesNotExist:
                    return {"success": False, "message": "Invalid verification method"}

            self.log_info(
                "User preferences updated",
                extra={
                    "user_id": str(user.user_id),
                    "updated_fields": list(preferences_data.keys()),
                },
            )

            return {
                "success": True,
                "message": "Preferences updated successfully",
                "data": {
                    "profile_created": created,
                    "updated_fields": list(preferences_data.keys()),
                },
            }

        except Exception as e:
            self.log_error(e, extra={"user_id": str(user.user_id)})
            raise

    @transaction.atomic
    def update_complete_profile(
        self,
        user: User,
        profile_data: Dict[str, Any],
        addresses_data: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Update complete profile information including addresses atomically.

        Args:
            user: User instance
            profile_data: Profile information
            addresses_data: List of address data (residential, billing)

        Returns:
            Dict with success status and message
        """
        try:
            # Get or create profile detail
            profile_detail, profile_created = UserProfileDetail.objects.get_or_create(
                user=user
            )

            # Update profile fields (encrypt PII fields)
            profile_fields = [
                "first_name",
                "middle_name",
                "last_name",
                "display_name",
                "date_of_birth",
                "profile_picture_url",
                "bio",
            ]

            updated_profile_fields = []
            if profile_data:
                # Encrypt only PII fields; non-PII like date_of_birth, profile_picture_url remain as-is
                encrypted_profile = encrypt_profile_data(profile_data)
                for field in profile_fields:
                    if field in encrypted_profile:
                        setattr(profile_detail, field, encrypted_profile[field])
                        updated_profile_fields.append(field)

            profile_detail.save()

            # Update gender if provided
            if profile_data and profile_data.get("gender"):
                from apps.reference.models import GenderType
                try:
                    gender_obj = GenderType.objects.get(code=profile_data["gender"])
                    profile_detail.gender = gender_obj
                    profile_detail.save(update_fields=["gender"])
                    updated_profile_fields.append("gender")
                except GenderType.DoesNotExist:
                    pass

            # Update recovery contacts on User if provided
            user_updated_fields = []
            if profile_data and profile_data.get("recovery_email") is not None:
                new_val = profile_data.get("recovery_email") or None
                if new_val != user.recovery_email:
                    user.recovery_email = new_val
                    user.recovery_email_verified = False if new_val else user.recovery_email_verified
                    user_updated_fields.extend(["recovery_email", "recovery_email_verified"]) 
            if profile_data and profile_data.get("recovery_phone") is not None:
                new_val = profile_data.get("recovery_phone") or None
                if new_val != user.recovery_phone:
                    user.recovery_phone = new_val
                    user.recovery_phone_verified = False if new_val else user.recovery_phone_verified
                    user_updated_fields.extend(["recovery_phone", "recovery_phone_verified"]) 
            if user_updated_fields:
                user.save(update_fields=list(set(user_updated_fields)))

            # Handle addresses if provided
            created_addresses = []
            updated_addresses = []

            if addresses_data:
                for address_data in addresses_data:
                    address_type_code = address_data.get("address_type")
                    if not address_type_code:
                        continue

                    try:
                        address_type = AddressType.objects.get(code=address_type_code)
                    except AddressType.DoesNotExist:
                        continue

                    # Check if address already exists for this type
                    existing_address = UserAddress.objects.filter(
                        user=user, address_type=address_type, deleted_at__isnull=True
                    ).first()

                    address_fields = {
                        "recipient_name": address_data.get("recipient_name"),
                        "organization_name": address_data.get("organization_name"),
                        "street_address_1": address_data.get("street_address_1"),
                        "street_address_2": address_data.get("street_address_2"),
                        "city": address_data.get("city"),
                        "state_province_region": address_data.get(
                            "state_province_region"
                        ),
                        "postal_code": address_data.get("postal_code"),
                        "country_code": address_data.get("country_code", "NL"),
                    }

                    if existing_address:
                        # Update existing address
                        for field, value in address_fields.items():
                            if value is not None:
                                setattr(existing_address, field, value)
                        existing_address.save()
                        updated_addresses.append(address_type_code)
                    else:
                        # Create new address
                        address_fields["user"] = user
                        address_fields["address_type"] = address_type
                        UserAddress.objects.create(**address_fields)
                        created_addresses.append(address_type_code)

            self.log_info(
                "Complete profile updated successfully",
                extra={
                    "user_id": str(user.user_id),
                    "profile_created": profile_created,
                    "updated_profile_fields": updated_profile_fields,
                    "created_addresses": created_addresses,
                    "updated_addresses": updated_addresses,
                },
            )

            return {
                "success": True,
                "message": "Profile updated successfully",
                "data": {
                    "profile_created": profile_created,
                    "updated_profile_fields": updated_profile_fields,
                    "created_addresses": created_addresses,
                    "updated_addresses": updated_addresses,
                },
            }

        except Exception as e:
            self.log_error(e, extra={"user_id": str(user.user_id)})
            raise

    def get_setup_progress(self, user: User) -> Dict[str, Any]:
        """
        Get account setup progress based on existing data.

        Args:
            user: User instance

        Returns:
            Dict with setup progress information
        """
        try:
            progress = {
                "pin_created": False,
                "phone_verified": user.phone_verified,
                "email_verified": user.email_verified,
                "preferences_set": False,
                "security_methods_configured": False,
                "profile_completed": False,
                "addresses_added": False,
            }

            # Check PIN status
            try:
                pin = UserPIN.objects.get(user=user)
                progress["pin_created"] = (
                    pin.status_id == "ACTIVE" and not pin.is_locked()
                )
            except UserPIN.DoesNotExist:
                pass

            # Check preferences
            try:
                profile_detail = UserProfileDetail.objects.get(user=user)
                progress["preferences_set"] = bool(
                    profile_detail.preferred_language
                    and profile_detail.preferred_currency
                    and profile_detail.preferred_timezone
                )

                # Check profile completion
                progress["profile_completed"] = bool(
                    profile_detail.first_name
                    and profile_detail.last_name
                    and profile_detail.date_of_birth
                )
            except UserProfileDetail.DoesNotExist:
                pass

            # Check security methods (PIN + verification method + 2FA)
            progress["security_methods_configured"] = (
                progress["pin_created"]
                and bool(user.verification_method)
                and (user.phone_verified or user.email_verified)
            )

            # Check addresses
            addresses_count = UserAddress.objects.filter(
                user=user, deleted_at__isnull=True
            ).count()
            progress["addresses_added"] = addresses_count > 0

            # Calculate overall completion percentage
            completed_steps = sum(1 for step in progress.values() if step)
            total_steps = len(progress)
            completion_percentage = int((completed_steps / total_steps) * 100)

            return {
                "success": True,
                "data": {
                    "progress": progress,
                    "completion_percentage": completion_percentage,
                    "completed_steps": completed_steps,
                    "total_steps": total_steps,
                    "is_complete": completion_percentage == 100,
                },
            }

        except Exception as e:
            self.log_error(e, extra={"user_id": str(user.user_id)})
            raise
