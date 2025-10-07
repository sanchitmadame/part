"""
Django admin interface for the unified notifications module.
Provides comprehensive management of templates, logs, and delivery tracking.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db import models
from django.forms import Textarea
from django.utils import timezone

from .models import (
    NotificationTemplate,
    NotificationLog,
    DeliveryStatus,
    NotificationBatch
)


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    """Admin interface for notification templates."""
    
    list_display = [
        'name', 'template_type', 'channel', 'version', 
        'is_active', 'created_at', 'template_preview'
    ]
    list_filter = [
        'template_type', 'channel', 'is_active', 'created_at'
    ]
    search_fields = ['name', 'description', 'subject']
    readonly_fields = ['template_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('template_id', 'name', 'template_type', 'channel', 'version', 'is_active')
        }),
        ('Content', {
            'fields': ('subject', 'body_text', 'body_html', 'description'),
            'classes': ('wide',)
        }),
        ('Template Variables', {
            'fields': ('variables',),
            'description': 'JSON object documenting available template variables'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    formfield_overrides = {
        models.TextField: {'widget': Textarea(attrs={'rows': 6, 'cols': 80})},
        models.JSONField: {'widget': Textarea(attrs={'rows': 4, 'cols': 80})},
    }
    
    def template_preview(self, obj):
        """Show preview of template content."""
        if obj.body_text:
            preview = obj.body_text[:100] + "..." if len(obj.body_text) > 100 else obj.body_text
            return format_html('<span title="{}">{}</span>', obj.body_text, preview)
        return "-"
    template_preview.short_description = "Preview"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('channel')


class DeliveryStatusInline(admin.TabularInline):
    """Inline admin for delivery statuses."""
    model = DeliveryStatus
    extra = 0
    readonly_fields = ['status_id', 'status', 'provider_status', 'reported_at', 'created_at']
    fields = ['status', 'provider_status', 'reported_at', 'created_at']
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    """Admin interface for notification logs."""
    
    list_display = [
        'log_id_short', 'recipient_display', 'channel', 'template_name',
        'status_badge', 'retry_count', 'created_at', 'sent_at'
    ]
    list_filter = [
        'status', 'channel', 'created_at', 'sent_at', 'retry_count'
    ]
    search_fields = [
        'recipient_email', 'recipient_phone', 'recipient_name', 
        'subject', 'user__primary_email'
    ]
    readonly_fields = [
        'log_id', 'created_at', 'updated_at', 'is_successful', 'can_retry'
    ]
    
    fieldsets = (
        ('Notification Details', {
            'fields': ('log_id', 'template', 'batch', 'channel', 'subject')
        }),
        ('Recipient Information', {
            'fields': ('user', 'recipient_email', 'recipient_phone', 'recipient_name')
        }),
        ('Content', {
            'fields': ('content',),
            'classes': ('wide',)
        }),
        ('Delivery Tracking', {
            'fields': (
                'status', 'provider', 'external_id', 'retry_count', 'max_retries',
                'error_message'
            )
        }),
        ('Timestamps', {
            'fields': (
                'created_at', 'updated_at', 'queued_at', 'sent_at', 
                'delivered_at', 'failed_at'
            ),
            'classes': ('collapse',)
        }),
        ('Additional Data', {
            'fields': ('metadata', 'related_object', 'is_successful', 'can_retry'),
            'classes': ('collapse',)
        })
    )
    
    inlines = [DeliveryStatusInline]
    
    formfield_overrides = {
        models.TextField: {'widget': Textarea(attrs={'rows': 4, 'cols': 80})},
        models.JSONField: {'widget': Textarea(attrs={'rows': 3, 'cols': 80})},
    }
    
    def log_id_short(self, obj):
        """Show shortened log ID."""
        return str(obj.log_id)[:8] + "..."
    log_id_short.short_description = "Log ID"
    
    def recipient_display(self, obj):
        """Display recipient information."""
        if obj.user:
            return f"{obj.user.primary_email} (User)"
        elif obj.recipient_email:
            return obj.recipient_email
        elif obj.recipient_phone:
            return obj.recipient_phone
        return "Unknown"
    recipient_display.short_description = "Recipient"
    
    def template_name(self, obj):
        """Display template name."""
        return obj.template.name if obj.template else "-"
    template_name.short_description = "Template"
    
    def status_badge(self, obj):
        """Display status with color coding."""
        colors = {
            'PENDING': '#ffc107',
            'QUEUED': '#17a2b8',
            'SENDING': '#007bff',
            'SENT': '#28a745',
            'DELIVERED': '#28a745',
            'FAILED': '#dc3545',
            'BOUNCED': '#fd7e14',
            'REJECTED': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.status
        )
    status_badge.short_description = "Status"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'user', 'template', 'batch', 'channel'
        ).prefetch_related('delivery_statuses')
    
    actions = ['retry_failed_notifications', 'mark_as_sent']
    
    def retry_failed_notifications(self, request, queryset):
        """Admin action to retry failed notifications."""
        failed_logs = queryset.filter(status__in=['FAILED', 'BOUNCED', 'REJECTED'])
        retryable_logs = [log for log in failed_logs if log.can_retry]
        
        for log in retryable_logs:
            # Import here to avoid circular imports
            from .tasks import retry_failed_notification_task
            retry_failed_notification_task.delay(str(log.log_id))
        
        self.message_user(
            request,
            f"Queued {len(retryable_logs)} notifications for retry."
        )
    retry_failed_notifications.short_description = "Retry failed notifications"
    
    def mark_as_sent(self, request, queryset):
        """Admin action to mark notifications as sent."""
        updated = queryset.filter(status='PENDING').update(
            status='SENT',
            sent_at=timezone.now()
        )
        self.message_user(request, f"Marked {updated} notifications as sent.")
    mark_as_sent.short_description = "Mark as sent"


@admin.register(NotificationBatch)
class NotificationBatchAdmin(admin.ModelAdmin):
    """Admin interface for notification batches."""
    
    list_display = [
        'batch_id_short', 'name', 'progress_bar', 'total_count',
        'sent_count', 'failed_count', 'is_completed', 'created_at'
    ]
    list_filter = ['is_completed', 'created_at', 'started_at', 'completed_at']
    search_fields = ['name', 'description']
    readonly_fields = [
        'batch_id', 'created_at', 'updated_at', 'progress_percentage'
    ]
    
    fieldsets = (
        ('Batch Information', {
            'fields': ('batch_id', 'name', 'description')
        }),
        ('Progress Tracking', {
            'fields': (
                'total_count', 'sent_count', 'failed_count', 
                'progress_percentage', 'is_completed'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'started_at', 'completed_at'),
            'classes': ('collapse',)
        })
    )
    
    def batch_id_short(self, obj):
        """Show shortened batch ID."""
        return str(obj.batch_id)[:8] + "..."
    batch_id_short.short_description = "Batch ID"
    
    def progress_bar(self, obj):
        """Display progress bar."""
        if obj.total_count == 0:
            percentage = 0
        else:
            percentage = (obj.sent_count / obj.total_count) * 100
        
        return format_html(
            '<div style="width: 100px; background-color: #f8f9fa; border: 1px solid #dee2e6; border-radius: 4px;">'
            '<div style="width: {}%; height: 20px; background-color: #28a745; border-radius: 3px;"></div>'
            '</div>'
            '<small>{:.1f}%</small>',
            percentage, percentage
        )
    progress_bar.short_description = "Progress"
    
    def progress_percentage(self, obj):
        """Calculate progress percentage."""
        if obj.total_count == 0:
            return "0%"
        percentage = (obj.sent_count / obj.total_count) * 100
        return f"{percentage:.1f}%"
    progress_percentage.short_description = "Progress %"


@admin.register(DeliveryStatus)
class DeliveryStatusAdmin(admin.ModelAdmin):
    """Admin interface for delivery statuses."""
    
    list_display = [
        'status_id_short', 'notification_log_short', 'status',
        'provider_status', 'reported_at', 'created_at'
    ]
    list_filter = ['status', 'provider_status', 'reported_at', 'created_at']
    search_fields = [
        'notification_log__recipient_email',
        'notification_log__recipient_phone',
        'status', 'provider_status'
    ]
    readonly_fields = ['status_id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Status Information', {
            'fields': ('status_id', 'notification_log', 'status', 'provider_status')
        }),
        ('Provider Response', {
            'fields': ('provider_response',),
            'classes': ('wide',)
        }),
        ('Timestamps', {
            'fields': ('reported_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    formfield_overrides = {
        models.JSONField: {'widget': Textarea(attrs={'rows': 4, 'cols': 80})},
    }
    
    def status_id_short(self, obj):
        """Show shortened status ID."""
        return str(obj.status_id)[:8] + "..."
    status_id_short.short_description = "Status ID"
    
    def notification_log_short(self, obj):
        """Show shortened notification log ID with link."""
        log_url = reverse('admin:notifications_notificationlog_change', 
                         args=[obj.notification_log.log_id])
        return format_html(
            '<a href="{}">{}</a>',
            log_url,
            str(obj.notification_log.log_id)[:8] + "..."
        )
    notification_log_short.short_description = "Notification Log"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('notification_log')


# Customize admin site header
admin.site.site_header = "Partment Notifications Admin"
admin.site.site_title = "Notifications Admin"
admin.site.index_title = "Notification Management"
