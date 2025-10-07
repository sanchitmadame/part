"""
Two-factor authentication service following standardized patterns.
"""

import base64
import hashlib
import io
import secrets
from datetime import timedelta
from typing import Dict, List, Optional

import pyotp
import qrcode
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.models.twofa import BackupCode, TwoFactorMethod, VerificationCode
from apps.accounts.tasks import send_sms_verification_code
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException
from apps.common.helpers.response import CustomResponse
from apps.common.services.base_service import DomainService

# Initialize common helpers
custom_logger = CustomLogger()
custom_response = CustomResponse()


class TwoFactorService(DomainService):
    """
    Service for managing two-factor authentication operations.
    """

    def __init__(self, request=None, user=None):
        super().__init__(request, user, model_class=TwoFactorMethod)

    def get_2fa_status(self, user_id: str = None) -> dict:
        """
        Get the current 2FA status for a user.

        Args:
            user_id: UUID of the user

        Returns:
            Dictionary with 2FA status information
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            totp_enabled = TwoFactorMethod.objects.filter(
                user=user, method="TOTP", enabled=True
            ).exists()

            sms_enabled = TwoFactorMethod.objects.filter(
                user=user, method="SMS", enabled=True
            ).exists()

            backup_count = BackupCode.objects.filter(user=user, used=False).count()

            status_data = {
                "totp_enabled": totp_enabled,
                "sms_enabled": sms_enabled,
                "backup_count": backup_count,
                "global_2fa_enabled": user.is_2fa_globally_enabled,
            }

            self.audit_log(
                event_type="2FA_STATUS_CHECK",
                details={"user_id": str(user.user_id), "status": status_data},
            )

            return {
                "success": True,
                "data": status_data,
                "message": "2FA status retrieved successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "2FA status retrieval")

    # New method to send SMS verification code
    def send_sms_verification_code(self, user_id: str = None) -> dict:
        """
        Send SMS verification code to the user's phone.

        Args:
            user_id: UUID of the user

        Returns:
            Dictionary with SMS verification code sending result
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            if not user.primary_phone:
                raise CustomAPIException("No phone number on record")

            # Create verification code
            code = self._generate_verification_code()
            expires_at = timezone.now() + timedelta(minutes=10)

            VerificationCode.objects.create(
                user=user, code=code, type="PHONE", expires_at=expires_at
            )

            # Send SMS (async task)
            send_sms_verification_code.delay(user.primary_phone, code)

            self.audit_log(
                event_type="SMS_VERIFICATION_CODE_SENT",
                details={
                    "user_id": str(user.user_id),
                    "phone": user.primary_phone[-4:],
                },
            )

            return {
                "success": True,
                "data": {"code_sent": True},
                "message": "Verification code sent to your phone",
            }

        except Exception as e:
            return self.handle_exception(e, "SMS verification code sending")

    @transaction.atomic
    def verify_sms(self, user_id: str = None, code: str = None) -> dict:
        """
        Verify SMS code and enable SMS 2FA.

        Args:
            user_id: UUID of the user
            code: SMS verification code

        Returns:
            Dictionary with verification result
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            # Find valid verification code
            verification = VerificationCode.objects.filter(
                user=user,
                code=code,
                type="PHONE",
                used=False,
                expires_at__gt=timezone.now(),
            ).first()

            if not verification:
                raise CustomAPIException("Invalid or expired verification code")

            # Mark code as used
            verification.used = True
            verification.save()

            # Enable SMS 2FA
            sms_method, created = TwoFactorMethod.objects.update_or_create(
                user=user, method="SMS", defaults={"enabled": True}
            )

            # Enable global 2FA if not already enabled
            if not user.is_2fa_globally_enabled:
                user.is_2fa_globally_enabled = True
                user.save()

            self.audit_log(
                event_type="SMS_2FA_VERIFIED_AND_ENABLED",
                details={"user_id": str(user.user_id)},
            )

            return {
                "success": True,
                "data": {"sms_enabled": True},
                "message": "SMS 2FA verified and enabled successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "SMS verification")

    @transaction.atomic
    def disable_sms(self, user_id: str = None) -> dict:
        """
        Disable SMS 2FA for a user.

        Args:
            user_id: UUID of the user

        Returns:
            Dictionary with disable result
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            sms_method = TwoFactorMethod.objects.filter(
                user=user, method="SMS", enabled=True
            ).first()

            if not sms_method:
                raise CustomAPIException("SMS 2FA not enabled for this user")

            # Disable SMS 2FA
            sms_method.enabled = False
            sms_method.save()

            # Check if any 2FA methods are still enabled
            any_2fa_enabled = TwoFactorMethod.objects.filter(
                user=user, enabled=True
            ).exists()

            if not any_2fa_enabled:
                user.is_2fa_globally_enabled = False
                user.save()

            self.audit_log(
                event_type="SMS_2FA_DISABLED", details={"user_id": str(user.user_id)}
            )

            return {
                "success": True,
                "data": {"sms_enabled": False},
                "message": "SMS 2FA disabled successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "SMS 2FA disable")

    @transaction.atomic
    def generate_backup_codes(self, user_id: str = None, count: int = 10) -> dict:
        """
        Generate backup codes for a user.

        Args:
            user_id: UUID of the user
            count: Number of backup codes to generate

        Returns:
            Dictionary with generated backup codes
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            # Invalidate existing unused backup codes
            BackupCode.objects.filter(user=user, used=False).delete()

            # Generate new backup codes
            codes = []
            backup_objects = []

            for _ in range(count):
                code = self._generate_backup_code()
                code_hash = hashlib.sha256(code.encode()).hexdigest()

                backup_objects.append(BackupCode(user=user, code_hash=code_hash))
                codes.append(code)

            # Bulk create backup codes
            BackupCode.objects.bulk_create(backup_objects)

            self.audit_log(
                event_type="BACKUP_CODES_GENERATED",
                details={"user_id": str(user.user_id), "count": count},
            )

            return {
                "success": True,
                "data": {"codes": codes},
                "message": f"Generated {count} backup codes successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "backup code generation")

    @transaction.atomic
    def verify_backup_code(self, user_id: str = None, code: str = None) -> dict:
        """
        Verify and consume a backup code.

        Args:
            user_id: UUID of the user
            code: Backup code to verify

        Returns:
            Dictionary with verification result
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            code_hash = hashlib.sha256(code.encode()).hexdigest()

            backup_code = BackupCode.objects.filter(
                user=user, code_hash=code_hash, used=False
            ).first()

            if not backup_code:
                raise CustomAPIException("Invalid or already used backup code")

            # Mark backup code as used
            backup_code.used = True
            backup_code.save()

            remaining_codes = BackupCode.objects.filter(user=user, used=False).count()

            self.audit_log(
                event_type="BACKUP_CODE_USED",
                details={"user_id": str(user.user_id), "remaining": remaining_codes},
            )

            return {
                "success": True,
                "data": {"code_valid": True, "remaining_codes": remaining_codes},
                "message": "Backup code verified successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "backup code verification")

    def verify_2fa_for_login(
        self, user_id: str = None, code: str = None, method: str = None
    ) -> dict:
        """
        Verify 2FA code during login process.

        Args:
            user_id: UUID of the user
            code: 2FA code to verify
            method: 2FA method (TOTP, SMS, BACKUP)

        Returns:
            Dictionary with verification result
        """
        try:
            user = self.user or User.objects.get(user_id=user_id)

            if method == "TOTP":
                return self._verify_totp_for_login(user, code)
            elif method == "SMS":
                return self._verify_sms_for_login(user, code)
            elif method == "BACKUP":
                return self.verify_backup_code(str(user.user_id), code)
            else:
                raise CustomAPIException("Invalid 2FA method")

        except Exception as e:
            return self.handle_exception(e, "2FA login verification")

    def _verify_totp_for_login(self, user, code: str) -> dict:
        """Verify TOTP code for login."""
        totp_method = TwoFactorMethod.objects.filter(
            user=user, method="TOTP", enabled=True
        ).first()

        if not totp_method:
            raise CustomAPIException("TOTP not enabled for this user")

        totp = pyotp.TOTP(totp_method.secret)
        if not totp.verify(code, valid_window=1):
            raise CustomAPIException("Invalid TOTP code")

        return {
            "success": True,
            "data": {"code_valid": True},
            "message": "TOTP code verified successfully",
        }

    def _verify_sms_for_login(self, user, code: str) -> dict:
        """Verify SMS code for login."""
        verification = VerificationCode.objects.filter(
            user=user,
            code=code,
            type="PHONE",
            used=False,
            expires_at__gt=timezone.now(),
        ).first()

        if not verification:
            raise CustomAPIException("Invalid or expired SMS code")

        verification.used = True
        verification.save()

    # Authenticator App Methods

    def generate_secret_key(self) -> str:
        """Generate a random base32 secret key for TOTP."""
        return pyotp.random_base32()

    def generate_qr_code_url(
        self, user: User, secret_key: str, issuer: str = "Partment"
    ) -> str:
        """Generate QR code URL for authenticator app setup."""
        totp = pyotp.TOTP(secret_key)
        provisioning_uri = totp.provisioning_uri(
            name=user.primary_email, issuer_name=issuer
        )
        return provisioning_uri

    def generate_qr_code_image(self, provisioning_uri: str) -> str:
        """Generate QR code image as base64 string."""
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(provisioning_uri)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)

        return base64.b64encode(buffer.getvalue()).decode()

    def generate_backup_codes_list(self, count: int = 10) -> List[str]:
        """Generate backup codes for recovery (helper method)."""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric code
            code = secrets.token_hex(4).upper()
            codes.append(f"{code[:4]}-{code[4:]}")
        return codes

    def hash_backup_code(self, code: str) -> str:
        """Hash backup code for secure storage."""
        import hashlib

        return hashlib.sha256(code.encode()).hexdigest()

    def verify_totp_code(self, secret_key: str, code: str, window: int = 1) -> bool:
        """Verify TOTP code against secret key."""
        totp = pyotp.TOTP(secret_key)
        return totp.verify(code, valid_window=window)

    def _generate_verification_code(self) -> str:
        """Generate a 6-digit verification code."""
        return str(secrets.randbelow(1000000)).zfill(6)

    def _generate_backup_code(self) -> str:
        """Generate a backup code for recovery."""
        return secrets.token_hex(4).upper()

    @transaction.atomic
    def setup_authenticator(self, user: User) -> Dict:
        """
        Set up authenticator app for user.
        Returns secret key, QR code URL, and backup codes.
        """
        try:
            # Check if user already has authenticator setup
            existing_method = TwoFactorMethod.objects.filter(
                user=user, method="TOTP"
            ).first()

            if existing_method and existing_method.enabled:
                raise CustomAPIException(
                    "Authenticator app is already set up for this user"
                )

            # Generate secret key
            secret_key = self.generate_secret_key()

            # Generate QR code URL
            qr_code_url = self.generate_qr_code_url(user, secret_key)

            # Generate QR code image as base64
            qr_code_image = self.generate_qr_code_image(qr_code_url)

            # Generate backup codes
            backup_codes = self.generate_backup_codes_list()

            # Create or update 2FA method
            if existing_method:
                existing_method.secret = secret_key
                existing_method.enabled = False  # Will be enabled after verification
                existing_method.save()
                method = existing_method
            else:
                method = TwoFactorMethod.objects.create(
                    user=user,
                    method="TOTP",
                    secret=secret_key,
                    enabled=False,  # Will be enabled after verification
                )

            # Clear existing backup codes and create new ones
            BackupCode.objects.filter(user=user).delete()
            for code in backup_codes:
                BackupCode.objects.create(
                    user=user, code_hash=self.hash_backup_code(code)
                )

            self.log_info(
                "Authenticator app setup initiated",
                extra={"user_id": str(user.user_id), "method_id": str(method.id)},
            )

            return {
                "success": True,
                "data": {
                    "secret_key": secret_key,
                    "qr_code_url": qr_code_url,
                    "qr_uri": qr_code_url,  # For compatibility
                    "qr_code_image": qr_code_image,  # Base64 QR code image
                    "backup_codes": backup_codes,
                    "backup_codes_needed": True,
                    "method_id": str(method.id),
                },
                "message": "Authenticator app setup initiated",
            }

        except Exception as e:
            custom_logger.log_error(
                e,
                request=self.request,
                service_name=self.__class__.__name__,
                extra={"user_id": str(user.user_id)},
            )
            raise

    @transaction.atomic
    def verify_authenticator_setup(self, user: User, code: str) -> Dict:
        """
        Verify authenticator app setup with TOTP code.
        Marks the method as verified if successful.
        """
        try:
            method = TwoFactorMethod.objects.get(
                user=user, method="TOTP", enabled=False
            )

            # Verify the authenticator code
            if self.verify_totp_code(method.secret, code):
                method.enabled = True
                method.save()

                # Enable 2FA globally for user if not already enabled
                if not user.is_2fa_globally_enabled:
                    user.is_2fa_globally_enabled = True
                    user.save()

                self.log_info(
                    "Authenticator app verified successfully",
                    extra={"user_id": str(user.user_id), "method_id": str(method.id)},
                )

                return {
                    "success": True,
                    "data": {"verified": True},
                    "message": "Authenticator app verified successfully",
                }
            else:
                self.log_warning(
                    "Invalid authenticator code provided",
                    extra={"user_id": str(user.user_id), "method_id": str(method.id)},
                )
                raise CustomAPIException("Invalid authenticator code")

        except TwoFactorMethod.DoesNotExist:
            custom_logger.log_error(
                "No pending authenticator setup found",
                request=self.request,
                service_name=self.__class__.__name__,
                extra={"user_id": str(user.user_id)},
            )
            raise CustomAPIException("No pending authenticator setup found")
        except Exception as e:
            custom_logger.log_error(
                e,
                request=self.request,
                service_name=self.__class__.__name__,
                extra={"user_id": str(user.user_id)},
            )
            raise

    def get_authenticator_status(self, user: User) -> Dict:
        """Get current authenticator app status for user."""
        try:
            method = TwoFactorMethod.objects.filter(user=user, method="TOTP").first()

            if method:
                return {
                    "success": True,
                    "data": {
                        "is_enabled": method.enabled,
                        "is_verified": method.enabled,  # Using enabled as verified status
                        "created_at": method.created_at,
                        "verified_at": method.created_at if method.enabled else None,
                    },
                    "message": "Authenticator app status retrieved successfully",
                }
            return {
                "success": True,
                "data": {
                    "is_enabled": False,
                    "is_verified": False,
                    "created_at": None,
                    "verified_at": None,
                },
                "message": "Authenticator app status retrieved successfully",
            }

        except Exception as e:
            return self.handle_exception(e, "authenticator status retrieval")

    @transaction.atomic
    def disable_authenticator(self, user: User) -> Dict:
        """Disable authenticator app for user."""
        try:
            method = TwoFactorMethod.objects.filter(user=user, method="TOTP").first()

            if method:
                method.enabled = False
                method.save()

                # Remove backup codes
                BackupCode.objects.filter(user=user).delete()

                # Check if any 2FA methods are still enabled
                any_2fa_enabled = TwoFactorMethod.objects.filter(
                    user=user, enabled=True
                ).exists()

                if not any_2fa_enabled:
                    user.is_2fa_globally_enabled = False
                    user.save()

                self.log_info(
                    "Authenticator app disabled",
                    extra={"user_id": str(user.user_id), "method_id": str(method.id)},
                )

                return {
                    "success": True,
                    "data": {},
                    "message": "Authenticator app disabled successfully",
                }
            else:
                raise CustomAPIException("No authenticator app found to disable")

        except Exception as e:
            custom_logger.log_error(
                e,
                request=self.request,
                service_name=self.__class__.__name__,
                extra={"user_id": str(user.user_id)},
            )
            return self.handle_exception(e, "authenticator disable")
