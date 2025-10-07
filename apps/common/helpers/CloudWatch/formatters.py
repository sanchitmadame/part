import logging
import traceback
import json
from datetime import datetime

logger = logging.getLogger("common")


class CustomLogger:
    def log_error(self, exception, request=None, service_name="Unknown", environment="production", extra=None):
        """
        Logs errors for both API and Celery.

        :param exception: The exception instance.
        :param request: (Optional) Django request object.
        :param service_name: Name of the service.
        :param environment: Environment name.
        :param extra: (Optional) Any extra context to include.
        """
        # Safely get traceback if exception is an Exception
        tb = getattr(exception, "__traceback__", None)
        if tb is not None:
            trace = "".join(traceback.format_exception(type(exception), exception, tb))
        else:
            trace = str(exception)

        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": "ERROR",
            "logger": "common",
            "environment": environment,
            "service": service_name,
            "error": {
                "type": type(exception).__name__,
                "details": str(exception),
                "traceback": trace,
            },
        }

        if request:
            log_data["request"] = {
                "method": getattr(request, "method", "N/A"),
                "path": getattr(request, "path", "N/A"),
                "query_params": getattr(request, "GET", {}),
                "headers": dict(getattr(request, "headers", {})),
                "ip_address": self.get_client_ip(request) if hasattr(request, "META") else "N/A",
                "user": str(getattr(request, "user", "Anonymous")),
            }

        if extra:
            log_data["extra"] = extra

        logger.error(json.dumps(log_data, default=str))

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        return x_forwarded_for.split(",")[0] if x_forwarded_for else request.META.get("REMOTE_ADDR")
