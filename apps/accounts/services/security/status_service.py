from typing import Any, Dict

from apps.accounts.models import AuthenticationMethod, User
from apps.accounts.models.pin import UserPIN
from apps.accounts.models.twofa import TwoFactorMethod
from apps.common.services.base_service import DomainService


class SecurityStatusAggregator(DomainService):
    """Aggregate security status facets for a user."""

    def get_status(self, user: User) -> Dict[str, Any]:
        return {
            "password": self._password_status(user),
            "authenticator_app": self._totp_status(user),
            "pin": self._pin_status(user),
            "sms_verification": self._sms_status(user),
        }

    def _password_status(self, user: User) -> Dict[str, Any]:
        try:
            auth_methods = AuthenticationMethod.objects.filter(
                user=user, is_enabled=True
            )
            password_method = next(
                (
                    m
                    for m in auth_methods
                    if getattr(m.auth_method, "auth_type", None) == "PASSWORD"
                ),
                None,
            )
            if not password_method:
                return {"is_set": False, "last_changed": None, "strength": None}
            return {
                "is_set": True,
                "last_changed": password_method.last_used_at
                or password_method.created_at,
                "strength": "strong",
            }
        except Exception:
            return {"is_set": False, "last_changed": None, "strength": None}

    def _totp_status(self, user: User) -> Dict[str, Any]:
        try:
            totp_enabled = TwoFactorMethod.objects.filter(
                user=user, method="TOTP", enabled=True
            ).exists()
            return {"is_active": totp_enabled, "app_name": "Google Authenticator"}
        except Exception:
            return {"is_active": False, "app_name": "Google Authenticator"}

    def _pin_status(self, user: User) -> Dict[str, Any]:
        try:
            pin = UserPIN.objects.filter(user=user).first()
            if pin:
                return {"is_set": True, "set_at": pin.created_at}
            return {"is_set": False, "set_at": None}
        except Exception:
            return {"is_set": False, "set_at": None}

    def _sms_status(self, user: User) -> Dict[str, Any]:
        try:
            sms_enabled = TwoFactorMethod.objects.filter(
                user=user, method="SMS", enabled=True
            ).exists()
            return {
                "is_enabled": sms_enabled,
                "phone_number": user.primary_phone if sms_enabled else None,
            }
        except Exception:
            return {"is_enabled": False, "phone_number": None}
