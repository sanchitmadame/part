from functools import wraps

from apps.audit.services.audit_log_service import log_event
from apps.common.helpers.CloudWatch.formatters import CustomLogger

custom_logger = CustomLogger()


def audit_log_event(event_type, log_type="AUTH", get_details=None, target=None):
    """
    Unified decorator for audit logging (AUTH, PII, BUSINESS).
    Usage:
        @audit_log_event(event_type='LOGIN_SUCCESS', log_type='AUTH')
        def view_func(request, ...): ...
    """

    def decorator(func):
        @wraps(func)
        def wrapper(first_arg, *args, **kwargs):
            # Determine if this is a class-based view (self) or function-based (request)
            if hasattr(first_arg, 'request'):  # class-based view
                request_obj = first_arg.request
            else:  # function-based view
                request_obj = first_arg

            response = func(first_arg, *args, **kwargs)
            details = get_details(request_obj, response, *args, **kwargs) if get_details else {}
            try:
                log_event(
                    actor=getattr(request_obj, "user", None),
                    event_type=event_type,
                    target=target,
                    request=request_obj,
                    log_type=log_type,
                    details=details,
                )
            except Exception as e:
                custom_logger.log_error(
                    request_obj,
                    e,
                    service_name=f"AuditLog_{log_type}",
                    extra={"event_type": event_type},
                )
            return response

        return wrapper

    return decorator
