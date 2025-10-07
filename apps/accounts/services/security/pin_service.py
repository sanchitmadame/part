import logging
from typing import Any, Dict

from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.accounts.models import User, UserPIN
from apps.common.services.base_service import DomainService

logger = logging.getLogger(__name__)


class PinService(DomainService):
    """Security-focused PIN operations."""

    @transaction.atomic
    def create_or_update_pin(self, user: User, pin_code: str) -> Dict[str, Any]:
        try:
            pin_hash = make_password(pin_code)
            pin, created = UserPIN.objects.get_or_create(
                user=user, defaults={"pin_hash": pin_hash, "status_id": "ACTIVE"}
            )
            if not created:
                pin.pin_hash = pin_hash
                pin.locked_until = None
                pin.failed_attempts = 0
                pin.status_id = "ACTIVE"
                pin.save()

            action = "created" if created else "updated"
            self.log_info(
                f"PIN {action} successfully",
                extra_data={"user_id": str(user.user_id), "created": created},
            )
            return {
                "success": True,
                "message": f"PIN {action} successfully",
                "data": {"action": action, "status": "ACTIVE"},
            }
        except Exception as e:
            self.log_error(e, extra_data={"user_id": str(user.user_id)})
            raise

    @transaction.atomic
    def disable_pin(self, user: User) -> Dict[str, Any]:
        try:
            try:
                pin = UserPIN.objects.get(user=user)
            except UserPIN.DoesNotExist:
                return {"success": False, "message": "PIN not set"}

            # Commented out PIN verification - only auth token required now
            # if not check_password(pin_code, pin.pin_hash):
            #     pin.record_failed_attempt()
            #     return {"success": False, "message": "Invalid PIN"}

            if pin.status_id == "DISABLED":
                self.log_info(
                    "PIN already disabled", extra_data={"user_id": str(user.user_id)}
                )
                return {
                    "success": True,
                    "message": "PIN already disabled",
                    "data": {"status": "DISABLED", "was_already_disabled": True},
                }

            pin.status_id = "DISABLED"
            pin.failed_attempts = 0
            pin.locked_until = None
            pin.save()

            self.log_info(
                "PIN disabled successfully", extra_data={"user_id": str(user.user_id)}
            )
            return {
                "success": True,
                "message": "PIN disabled",
                "data": {"status": "DISABLED", "was_already_disabled": False},
            }
        except Exception as e:
            self.log_error(e, extra_data={"user_id": str(user.user_id)})
            raise
