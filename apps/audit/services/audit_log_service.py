import logging

from django.conf import settings
from django.core.exceptions import ValidationError

from apps.audit.models.audit_log import AuditLog
from apps.audit.models.audit_log_pii import AuditLogPII

try:
    from apps.audit.models.audit_log_business import AuditLogBusiness
except ImportError:
    AuditLogBusiness = None  # In case business log not yet implemented
from apps.accounts.models import User
from apps.common.helpers.CloudWatch.formatters import CustomLogger

custom_logger = CustomLogger()

# Centralized audit logging function for all log types
def log_event(
    *,
    actor,  # User object or str (system)
    event_type: str,
    target=None,  # User or model instance
    request=None,
    log_type: str = "AUTH",  # 'AUTH', 'PII', 'BUSINESS'
    details: dict = None,
    success: bool = True,
    **kwargs,
):
    """
    Centralized audit logging for AUTH, PII, and BUSINESS events.
    Handles context extraction, PII validation, and model routing.
    """
    log_data = {"event_type": event_type, "details": details or {}, "success": success}

    # 1. Populate Actor & Impersonation Context
    actor_user = None
    impersonator_user = None
    if isinstance(actor, User):
        actor_user = actor
    elif isinstance(actor, str):
        log_data["actor_description"] = actor

    if request:
        log_data["ip_address"] = request.META.get("REMOTE_ADDR")
        log_data["user_agent"] = request.META.get("HTTP_USER_AGENT", None)
        if getattr(request, "is_impersonating", False):
            log_data["is_impersonated_action"] = True
            impersonator_user = getattr(request, "impersonator", None)
            if impersonator_user:
                log_data["impersonator_user_id"] = getattr(
                    impersonator_user, "pk", None
                )
                actor_user = impersonator_user  # The actor user is the staff member

    if actor_user:
        log_data["actor_user_id"] = getattr(actor_user, "pk", None)

    # 2. Populate Target Information
    if target:
        if isinstance(target, User):
            log_data["target_user_id"] = target.pk
        elif hasattr(target, "pk"):
            log_data["target_entity_type"] = target.__class__.__name__
            log_data["target_entity_id"] = str(target.pk)

    # 3. Route to correct log type/model
    try:
        if log_type.upper() == "PII":
            # PII validation: no raw PII in details
            pii_keys = {
                "first_name",
                "last_name",
                "full_name",
                "email",
                "phone",
                "address",
                "dob",
                "date_of_birth",
                "ssn",
                "passport",
                "credit_card",
                "iban",
                "bank_account",
                "street",
                "city",
                "zip",
                "postal",
                "country",
            }
            if isinstance(log_data["details"], dict):
                for key in log_data["details"].keys():
                    if key.lower() in pii_keys:
                        raise ValidationError(
                            f"PII key '{key}' is not allowed in audit log details."
                        )
            # actor_service_name (optional)
            if request and hasattr(request, "resolver_match"):
                log_data["actor_service_name"] = getattr(
                    request.resolver_match, "app_name", None
                )
            # Required fields for PII log
            AuditLogPII.objects.create(
                actor_user_id=log_data.get("actor_user_id"),
                actor_service_name=log_data.get("actor_service_name"),
                is_impersonated_action=log_data.get("is_impersonated_action", False),
                impersonator_user_id=log_data.get("impersonator_user_id"),
                target_user_id=log_data.get("target_user_id"),
                target_entity_type=log_data.get("target_entity_type"),
                target_entity_id=log_data.get("target_entity_id"),
                event_type=log_data["event_type"],
                success=log_data.get("success", True),
                ip_address=log_data.get("ip_address"),
                user_agent=log_data.get("user_agent"),
                details=log_data["details"],
            )
        elif log_type.upper() == "BUSINESS":
            if not AuditLogBusiness:
                raise ImportError("AuditLogBusiness model not found.")
            AuditLogBusiness.objects.create(
                actor_user_id=log_data.get("actor_user_id"),
                is_impersonated_action=log_data.get("is_impersonated_action", False),
                impersonator_user_id=log_data.get("impersonator_user_id"),
                event_type=log_data["event_type"],
                target_entity_type=log_data.get("target_entity_type"),
                target_entity_id=log_data.get("target_entity_id"),
                timestamp=kwargs.get("timestamp"),
                details=log_data["details"],
            )
        else:  # Default to AUTH
            # Fetch User instances for FKs if IDs are present
            user_instance = None
            target_user_instance = None
            impersonator_user_instance = None
            if log_data.get("actor_user_id"):
                try:
                    user_instance = User.objects.get(pk=log_data["actor_user_id"])
                except User.DoesNotExist:
                    user_instance = None
            if log_data.get("target_user_id"):
                try:
                    target_user_instance = User.objects.get(pk=log_data["target_user_id"])
                except User.DoesNotExist:
                    target_user_instance = None
            if log_data.get("impersonator_user_id"):
                try:
                    impersonator_user_instance = User.objects.get(pk=log_data["impersonator_user_id"])
                except User.DoesNotExist:
                    impersonator_user_instance = None
            AuditLog.objects.create(
                user_id=user_instance,
                actor_description=log_data.get("actor_description"),
                target_user_id=target_user_instance,
                impersonator_user_id=impersonator_user_instance,
                target_entity_type=log_data.get("target_entity_type"),
                target_entity_id=log_data.get("target_entity_id"),
                event_type=log_data["event_type"],
                ip_address=log_data.get("ip_address"),
                user_agent=log_data.get("user_agent"),
                details=log_data["details"],
            )
    except Exception as e:
        custom_logger.log_error(
            request,
            e,
            service_name=f"AuditLog_{log_type.upper()}",
            extra={
                "event_type": event_type,
                "actor": str(actor),
                "target": str(target),
            },
        )
