"""
Celery tasks for the unified notifications module.
Handles async notification delivery across all channels.
"""
from celery import shared_task
from django.utils import timezone
from apps.notifications.services import NotificationService
from apps.notifications.models import NotificationLog, DeliveryStatus


@shared_task(bind=True, max_retries=3)
def send_notification_task(
    self,
    template_name: str,
    recipient_info: dict,
    context: dict = None,
    channel: str = None,
    priority: str = 'normal',
    **kwargs
):
    """
    Send notification asynchronously.
    
    Args:
        template_name: Name of the notification template
        recipient_info: Recipient information dict
        context: Template context variables
        channel: Specific channel to use
        priority: Notification priority
        **kwargs: Additional parameters
        
    Returns:
        Dict with success status and message
    """
    try:
        notification_service = NotificationService()
        result = notification_service.send_notification(
            template_name=template_name,
            recipient=recipient_info,
            context=context or {},
            channel=channel,
            priority=priority,
            **kwargs
        )
        
        if not result.get('success'):
            # Retry on failure
            raise Exception(result.get('message', 'Unknown error'))
        
        return {
            'success': True,
            'message': result.get('message', 'Notification sent successfully'),
            'data': result.get('data', {})
        }
        
    except Exception as exc:
        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        else:
            # Final failure - log and return error
            return {
                'success': False,
                'message': f'Failed to send notification after {self.max_retries} retries: {str(exc)}',
                'template_name': template_name,
                'recipient': recipient_info
            }


@shared_task(bind=True, max_retries=2)
def send_bulk_notification_task(
    self,
    template_name: str,
    recipients: list,
    context: dict = None,
    channel: str = None,
    batch_name: str = None,
    **kwargs
):
    """
    Send bulk notification asynchronously.
    
    Args:
        template_name: Name of the notification template
        recipients: List of recipient information dicts
        context: Template context variables
        channel: Specific channel to use
        batch_name: Name for the batch
        **kwargs: Additional parameters
        
    Returns:
        Dict with batch processing results
    """
    try:
        notification_service = NotificationService()
        result = notification_service.send_bulk_notification(
            template_name=template_name,
            recipients=recipients,
            context=context or {},
            channel=channel,
            batch_name=batch_name,
            **kwargs
        )
        
        if not result.success:
            raise Exception(result.message)
        
        return {
            'success': True,
            'message': result.message,
            'data': result.data
        }
        
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=120 * (2 ** self.request.retries))
        else:
            return {
                'success': False,
                'message': f'Failed to send bulk notification after {self.max_retries} retries: {str(exc)}',
                'template_name': template_name,
                'recipient_count': len(recipients)
            }


@shared_task(bind=True, max_retries=3)
def retry_failed_notification_task(self, log_id: str):
    """
    Retry a failed notification asynchronously.
    
    Args:
        log_id: Notification log ID to retry
        
    Returns:
        Dict with retry result
    """
    try:
        notification_service = NotificationService()
        result = notification_service.retry_failed_notification(log_id)
        
        if not result.success:
            raise Exception(result.message)
        
        return {
            'success': True,
            'message': result.message,
            'log_id': log_id
        }
        
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        else:
            return {
                'success': False,
                'message': f'Failed to retry notification after {self.max_retries} retries: {str(exc)}',
                'log_id': log_id
            }


@shared_task
def process_delivery_webhook_task(
    log_id: str,
    provider_status: str,
    provider_response: dict,
    reported_at: str = None
):
    """
    Process delivery status webhook from providers.
    
    Args:
        log_id: Notification log ID
        provider_status: Provider-specific status
        provider_response: Full provider response data
        reported_at: When provider reported this status (ISO format)
        
    Returns:
        Dict with processing result
    """
    try:
        # Get notification log
        log = NotificationLog.objects.get(log_id=log_id)
        
        # Parse reported time
        if reported_at:
            reported_time = timezone.datetime.fromisoformat(reported_at.replace('Z', '+00:00'))
        else:
            reported_time = timezone.now()
        
        # Map provider status to our status
        status_mapping = {
            'delivered': 'DELIVERED',
            'sent': 'SENT',
            'failed': 'FAILED',
            'bounced': 'BOUNCED',
            'rejected': 'REJECTED'
        }
        
        mapped_status = status_mapping.get(provider_status.lower(), provider_status.upper())
        
        # Create delivery status record
        DeliveryStatus.objects.create(
            notification_log=log,
            status=mapped_status,
            provider_status=provider_status,
            provider_response=provider_response,
            reported_at=reported_time
        )
        
        # Update notification log status
        if mapped_status in ['DELIVERED', 'SENT']:
            log.status = mapped_status
            if mapped_status == 'DELIVERED':
                log.delivered_at = reported_time
        elif mapped_status in ['FAILED', 'BOUNCED', 'REJECTED']:
            log.status = mapped_status
            log.failed_at = reported_time
            log.error_message = provider_response.get('error', 'Provider reported failure')
        
        log.save()
        
        return {
            'success': True,
            'message': f'Delivery status updated to {mapped_status}',
            'log_id': log_id,
            'status': mapped_status
        }
        
    except NotificationLog.DoesNotExist:
        return {
            'success': False,
            'message': f'Notification log not found: {log_id}',
            'log_id': log_id
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'Failed to process delivery webhook: {str(e)}',
            'log_id': log_id,
            'error': str(e)
        }


@shared_task
def cleanup_old_notification_logs_task(days: int = 90):
    """
    Clean up old notification logs and delivery statuses.
    
    Args:
        days: Number of days to keep logs (default: 90)
        
    Returns:
        Dict with cleanup results
    """
    try:
        cutoff_date = timezone.now() - timezone.timedelta(days=days)
        
        # Delete old delivery statuses first (foreign key constraint)
        delivery_count = DeliveryStatus.objects.filter(
            created_at__lt=cutoff_date
        ).count()
        DeliveryStatus.objects.filter(created_at__lt=cutoff_date).delete()
        
        # Delete old notification logs
        log_count = NotificationLog.objects.filter(
            created_at__lt=cutoff_date
        ).count()
        NotificationLog.objects.filter(created_at__lt=cutoff_date).delete()
        
        return {
            'success': True,
            'message': f'Cleaned up {log_count} notification logs and {delivery_count} delivery statuses',
            'logs_deleted': log_count,
            'deliveries_deleted': delivery_count,
            'cutoff_date': cutoff_date.isoformat()
        }
        
    except Exception as e:
        return {
            'success': False,
            'message': f'Failed to cleanup old logs: {str(e)}',
            'error': str(e)
        }
