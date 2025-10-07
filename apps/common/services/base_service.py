"""
Base service class providing standardized patterns for all service layers.
"""

import logging
from abc import ABC
from django.db import transaction
from django.utils import timezone

from apps.common.helpers.response import CustomResponse
from apps.common.helpers.custom_exception import CustomAPIException
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.audit.services.audit_log_service import log_event
from apps.audit.constants.audit_events import AuditEvent


class BaseService(ABC):
    """
    Base service class providing standardized patterns for all service layers.
    
    Features:
    - Consistent error handling
    - Audit logging integration
    - Response formatting
    - Transaction management
    - Logging utilities
    """
    
    def __init__(self, request=None, user=None):
        """
        Initialize the service with optional request and user context.
        
        Args:
            request: Django request object for context
            user: User object for audit logging
        """
        self.request = request
        self.user = user or (request.user if request and hasattr(request, 'user') else None)
        self.logger = logging.getLogger(self.__class__.__module__)
        self.custom_logger = CustomLogger()
        self.response = CustomResponse()
    
    def log_info(self, message: str, extra_data: dict = None, **kwargs):
        """Log informational message with optional extra data. Accepts legacy 'extra' kwarg."""
        if extra_data is None and 'extra' in kwargs:
            extra_data = kwargs.get('extra')
        self.logger.info(message, extra=extra_data or {})
    
    def log_warning(self, message: str, extra_data: dict = None, **kwargs):
        """Log warning message with optional extra data. Accepts legacy 'extra' kwarg."""
        if extra_data is None and 'extra' in kwargs:
            extra_data = kwargs.get('extra')
        self.logger.warning(message, extra=extra_data or {})
    
    def log_error(self, message: str, exception: Exception = None, extra_data: dict = None, **kwargs):
        """
        Log error message with optional exception and extra data.

        Backward compatibility:
        - Accepts legacy calls like log_error(e, extra={...}) where the first arg is an Exception
        - Accepts 'extra' kwarg as an alias for extra_data
        """
        # Support legacy 'extra' kwarg
        if extra_data is None and 'extra' in kwargs:
            extra_data = kwargs.get('extra')

        # If first positional 'message' is actually an Exception, normalize
        if exception is None and isinstance(message, Exception):
            exception = message
            message = str(message)

        if exception:
            # Correct argument order: exception first, request as named arg
            self.custom_logger.log_error(exception, request=self.request, service_name=self.__class__.__name__, extra=extra_data)
        self.logger.error(message, extra=extra_data or {})
    
    def audit_log(self, event_type: str, details: dict = None, log_type: str = "SERVICE"):
        """
        Create audit log entry.
        
        Args:
            event_type: Type of event from AuditEvent constants
            details: Additional event details
            log_type: Category of log entry
        """
        if hasattr(AuditEvent, event_type):
            log_event(
                actor=self.user,
                event_type=getattr(AuditEvent, event_type),
                request=self.request,
                details=details or {},
                log_type=log_type
            )
    
    def success_response(self, data=None, message="Operation successful", status_code=200):
        """Return standardized success response."""
        return self.response.success_response(data or {}, message, status_code)
    
    def error_response(self, message="Operation failed", status_code=400, data=None):
        """Return standardized error response."""
        return self.response.error_response(data or {}, message, status_code)
    
    def handle_exception(self, exception: Exception, context: str = "service operation"):
        """
        Standardized exception handling.
        
        Args:
            exception: The exception that occurred
            context: Context description for logging
            
        Returns:
            Formatted error response
        """
        if isinstance(exception, CustomAPIException):
            self.log_warning(f"Custom API exception in {context}: {exception.detail}")
            return self.error_response(
                message=exception.detail.get("message", str(exception.detail)),
                status_code=exception.status_code
            )
        
        # Log unexpected exceptions
        self.log_error(f"Unexpected exception in {context}: {str(exception)}", exception)
        
        # Return generic error for security
        return self.error_response(
            message="An unexpected error occurred",
            status_code=500
        )
    
    @transaction.atomic
    def execute_with_transaction(self, operation, *args, **kwargs):
        """
        Execute operation within a database transaction.
        
        Args:
            operation: Callable to execute
            *args, **kwargs: Arguments to pass to operation
            
        Returns:
            Result of operation
        """
        try:
            return operation(*args, **kwargs)
        except Exception as e:
            self.log_error(f"Transaction rolled back due to: {str(e)}", e)
            raise
    
    def validate_required_fields(self, data: dict, required_fields: list):
        """
        Validate that required fields are present in data.
        
        Args:
            data: Data dictionary to validate
            required_fields: List of required field names
            
        Raises:
            CustomAPIException: If required fields are missing
        """
        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            raise CustomAPIException(
                detail={"message": f"Missing required fields: {', '.join(missing_fields)}"},
                status_code=400
            )
    
    def get_client_ip(self):
        """Get client IP address from request."""
        if not self.request:
            return None
        
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return self.request.META.get('REMOTE_ADDR')
    
    def get_user_agent(self):
        """Get user agent from request."""
        if not self.request:
            return None
        return self.request.META.get('HTTP_USER_AGENT', '')


class DomainService(BaseService):
    """
    Extended base service for domain-specific services.
    
    Provides additional utilities for domain services that work with specific models.
    """
    
    def __init__(self, request=None, user=None, model_class=None):
        """
        Initialize domain service.
        
        Args:
            request: Django request object
            user: User object
            model_class: Primary model class this service works with
        """
        super().__init__(request, user)
        self.model_class = model_class
    
    def get_object_or_404(self, **lookup_kwargs):
        """
        Get object or raise CustomAPIException with 404.
        
        Args:
            **lookup_kwargs: Lookup parameters for model query
            
        Returns:
            Model instance
            
        Raises:
            CustomAPIException: If object not found
        """
        if not self.model_class:
            raise ValueError("model_class must be set to use get_object_or_404")
        
        try:
            return self.model_class.objects.get(**lookup_kwargs)
        except self.model_class.DoesNotExist:
            raise CustomAPIException(
                detail={"message": f"{self.model_class.__name__} not found"},
                status_code=404
            )
    
    def bulk_create_with_audit(self, objects: list, event_type: str = "BULK_CREATE"):
        """
        Bulk create objects with audit logging.
        
        Args:
            objects: List of model instances to create
            event_type: Audit event type
            
        Returns:
            Created objects
        """
        created_objects = self.model_class.objects.bulk_create(objects)
        
        self.audit_log(
            event_type=event_type,
            details={
                "model": self.model_class.__name__,
                "count": len(created_objects)
            }
        )
        
        return created_objects
    
    def soft_delete_with_audit(self, instance, event_type: str = "SOFT_DELETE"):
        """
        Perform soft delete with audit logging.
        
        Args:
            instance: Model instance to soft delete
            event_type: Audit event type
        """
        if hasattr(instance, 'deleted_at'):
            instance.deleted_at = timezone.now()
            instance.save(update_fields=['deleted_at'])
            
            self.audit_log(
                event_type=event_type,
                details={
                    "model": instance.__class__.__name__,
                    "instance_id": str(instance.pk)
                }
            )
        else:
            raise ValueError(f"{instance.__class__.__name__} does not support soft delete")
