"""
Permission Audit Log Model.

This model tracks all permission-related changes for audit purposes.
"""

from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class PermissionLog(models.Model):
    """Audit log for permission changes."""
    
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('GRANT', 'Grant Permission'),
        ('REVOKE', 'Revoke Permission'),
        ('SUSPEND', 'Suspend'),
        ('ACTIVATE', 'Activate'),
    ]
    
    RESOURCE_TYPE_CHOICES = [
        ('USER_ROLE', 'User Role'),
        ('RELATIONSHIP', 'Relationship'),
        ('ADMIN_USER', 'Admin User'),
        ('PERMISSION', 'Permission'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Who performed the action
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='permission_logs_performed'
    )
    
    # Who was affected by the action
    affected_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='permission_logs_affected'
    )
    
    # What action was performed
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    
    # What type of resource was affected
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPE_CHOICES)
    
    # Resource identifier (UUID of the affected object)
    resource_id = models.UUIDField(null=True, blank=True)
    
    # Description of the change
    description = models.TextField()
    
    # Before and after states (JSON)
    before_state = models.JSONField(null=True, blank=True)
    after_state = models.JSONField(null=True, blank=True)
    
    # Additional metadata
    metadata = models.JSONField(default=dict, blank=True)
    
    # IP address and user agent for security
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'permissions_permission_log'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['performed_by', 'created_at']),
            models.Index(fields=['affected_user', 'created_at']),
            models.Index(fields=['resource_type', 'resource_id']),
            models.Index(fields=['action', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.action} {self.resource_type} by {self.performed_by} at {self.created_at}"
    
    @classmethod
    def log_permission_change(cls, performed_by, affected_user, action, resource_type, 
                             resource_id=None, description="", before_state=None, 
                             after_state=None, metadata=None, request=None):
        """
        Convenience method to log permission changes.
        
        Args:
            performed_by: User who performed the action
            affected_user: User who was affected by the action
            action: Action performed (CREATE, UPDATE, etc.)
            resource_type: Type of resource affected
            resource_id: ID of the affected resource
            description: Human-readable description
            before_state: State before the change
            after_state: State after the change
            metadata: Additional metadata
            request: HTTP request object for IP/user agent
        """
        log_data = {
            'performed_by': performed_by,
            'affected_user': affected_user,
            'action': action,
            'resource_type': resource_type,
            'resource_id': resource_id,
            'description': description,
            'before_state': before_state,
            'after_state': after_state,
            'metadata': metadata or {},
        }
        
        if request:
            log_data['ip_address'] = cls._get_client_ip(request)
            log_data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
        
        return cls.objects.create(**log_data)
    
    @staticmethod
    def _get_client_ip(request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
