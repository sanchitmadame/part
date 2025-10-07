"""
Unified notification service orchestrator.
Handles all notification channels through a single interface.
"""
import logging
from typing import Dict, Any, Optional, List, Union
from django.conf import settings
from django.utils import timezone
from django.db import transaction

from apps.common.services.base_service import DomainService
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse
from apps.accounts.models import User
from apps.profiles.models import UserNotificationPreference
from apps.reference.models import NotificationChannelType

from ..models import NotificationTemplate, NotificationLog, NotificationBatch
from .email_service import EmailService
from .sms_service import SMSService
from .whatsapp_service import WhatsAppService

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()


class NotificationService(DomainService):
    """
    Unified notification service that orchestrates all notification channels.
    Provides a single interface for sending notifications across email, SMS, WhatsApp, etc.
    """
    
    def __init__(self):
        super().__init__()
        self.email_service = EmailService()
        self.sms_service = SMSService()
        self.whatsapp_service = WhatsAppService()
        
        # Channel service mapping
        self.channel_services = {
            'EMAIL': self.email_service,
            'SMS': self.sms_service,
            'WHATSAPP': self.whatsapp_service,
        }
    
    @transaction.atomic
    def send_notification(
        self,
        template_name: str,
        recipient: Union[User, str, Dict[str, str]],
        context: Dict[str, Any] = None,
        channel: str = None,
        priority: str = 'normal',
        scheduled_at: timezone.datetime = None,
        batch_id: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send notification through appropriate channel(s).
        
        Args:
            template_name: Name of the notification template
            recipient: User object, email string, phone string, or dict with contact info
            context: Template context variables
            channel: Specific channel to use (EMAIL, SMS, WHATSAPP) or None for auto-select
            priority: Notification priority (high, normal, low)
            scheduled_at: When to send the notification (None for immediate)
            batch_id: Optional batch ID for grouping notifications
            **kwargs: Additional parameters for specific channels
            
        Returns:
            CustomResponse with success status and notification details
        """
        try:
            # Parse recipient information
            recipient_info = self._parse_recipient(recipient)
            if not recipient_info:
                return self._error_response("Invalid recipient information")
            
            # Determine channels to use
            channels = self._determine_channels(recipient_info, channel, template_name)
            if not channels:
                return self._error_response("No available channels for notification")
            
            # Get or create batch if specified
            batch = None
            if batch_id:
                batch = self._get_or_create_batch(batch_id)
            
            # Send through each channel
            results = []
            for channel_code in channels:
                result = self._send_via_channel(
                    channel_code=channel_code,
                    template_name=template_name,
                    recipient_info=recipient_info,
                    context=context or {},
                    priority=priority,
                    scheduled_at=scheduled_at,
                    batch=batch,
                    **kwargs
                )
                results.append(result)
            
            # Return consolidated results
            successful_channels = [r for r in results if r.get('success')]
            failed_channels = [r for r in results if not r.get('success')]
            
            return self._success_response({
                'message': f'Notification sent via {len(successful_channels)} channel(s)',
                'successful_channels': len(successful_channels),
                'failed_channels': len(failed_channels),
                'results': results,
                'batch_id': batch.batch_id if batch else None
            })
            
        except Exception as e:
            custom_logger.log_error(e, extra={
                'template_name': template_name,
                'recipient': str(recipient),
                'channel': channel
            })
            return self._error_response(f"Failed to send notification: {str(e)}")
    
    def send_bulk_notification(
        self,
        template_name: str,
        recipients: List[Union[User, str, Dict[str, str]]],
        context: Dict[str, Any] = None,
        channel: str = None,
        batch_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send notification to multiple recipients.
        
        Args:
            template_name: Name of the notification template
            recipients: List of recipients
            context: Template context variables
            channel: Specific channel to use
            batch_name: Name for the batch
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with batch processing results
        """
        try:
            # Create batch for tracking
            batch = NotificationBatch.objects.create(
                name=batch_name or f"Bulk {template_name}",
                description=f"Bulk notification: {template_name}",
                total_count=len(recipients),
                started_at=timezone.now()
            )
            
            results = []
            successful_count = 0
            failed_count = 0
            
            for recipient in recipients:
                result = self.send_notification(
                    template_name=template_name,
                    recipient=recipient,
                    context=context,
                    channel=channel,
                    batch_id=str(batch.batch_id),
                    **kwargs
                )
                
                if result.success:
                    successful_count += 1
                else:
                    failed_count += 1
                
                results.append({
                    'recipient': str(recipient),
                    'success': result.success,
                    'message': result.message
                })
            
            # Update batch status
            batch.sent_count = successful_count
            batch.failed_count = failed_count
            batch.is_completed = True
            batch.completed_at = timezone.now()
            batch.save()
            
            return self._success_response({
                'message': f'Bulk notification completed',
                'batch_id': batch.batch_id,
                'total_count': len(recipients),
                'successful_count': successful_count,
                'failed_count': failed_count,
                'results': results
            })
            
        except Exception as e:
            custom_logger.log_error(e, extra={
                'template_name': template_name,
                'recipient_count': len(recipients),
                'channel': channel
            })
            return self._error_response(f"Failed to send bulk notification: {str(e)}")
    
    def get_notification_status(self, log_id: str) -> CustomResponse:
        """
        Get status of a specific notification.
        
        Args:
            log_id: Notification log ID
            
        Returns:
            CustomResponse with notification status details
        """
        try:
            log = NotificationLog.objects.get(log_id=log_id)
            
            return self._success_response({
                'log_id': str(log.log_id),
                'status': log.status,
                'channel': log.channel_id,
                'recipient': log.recipient_email or log.recipient_phone,
                'sent_at': log.sent_at,
                'delivered_at': log.delivered_at,
                'retry_count': log.retry_count,
                'error_message': log.error_message,
                'is_successful': log.is_successful,
                'can_retry': log.can_retry
            })
            
        except NotificationLog.DoesNotExist:
            return self._error_response("Notification log not found")
        except Exception as e:
            custom_logger.log_error(e, extra={'log_id': log_id})
            return self._error_response(f"Failed to get notification status: {str(e)}")
    
    def retry_failed_notification(self, log_id: str) -> CustomResponse:
        """
        Retry a failed notification.
        
        Args:
            log_id: Notification log ID
            
        Returns:
            CustomResponse with retry result
        """
        try:
            log = NotificationLog.objects.get(log_id=log_id)
            
            if not log.can_retry:
                return self._error_response("Notification cannot be retried")
            
            # Get channel service
            service = self.channel_services.get(log.channel_id)
            if not service:
                return self._error_response(f"No service available for channel: {log.channel_id}")
            
            # Retry the notification
            result = service.retry_notification(log)
            
            if result.get('success'):
                return self._success_response({
                    'message': 'Notification retry successful',
                    'log_id': str(log.log_id),
                    'new_status': log.status
                })
            else:
                return self._error_response(f"Retry failed: {result.get('message')}")
                
        except NotificationLog.DoesNotExist:
            return self._error_response("Notification log not found")
        except Exception as e:
            custom_logger.log_error(e, extra={'log_id': log_id})
            return self._error_response(f"Failed to retry notification: {str(e)}")
    
    def _parse_recipient(self, recipient: Union[User, str, Dict[str, str]]) -> Optional[Dict[str, Any]]:
        """Parse recipient information into standardized format."""
        if isinstance(recipient, User):
            return {
                'user': recipient,
                'email': recipient.primary_email,
                'phone': recipient.primary_phone,
                'name': f"{recipient.first_name} {recipient.last_name}".strip()
            }
        elif isinstance(recipient, str):
            if '@' in recipient:
                return {'email': recipient}
            else:
                return {'phone': recipient}
        elif isinstance(recipient, dict):
            return recipient
        
        return None
    
    def _determine_channels(
        self, 
        recipient_info: Dict[str, Any], 
        requested_channel: str = None,
        template_name: str = None
    ) -> List[str]:
        """Determine which channels to use for notification."""
        if requested_channel:
            return [requested_channel]
        
        # Get user preferences if user is available
        user = recipient_info.get('user')
        if user and template_name:
            preferences = UserNotificationPreference.objects.filter(
                user=user,
                notification_type=template_name,
                is_enabled=True
            ).values_list('channel_id', flat=True)
            
            if preferences:
                return list(preferences)
        
        # Default channel selection based on available contact info
        channels = []
        if recipient_info.get('email'):
            channels.append('EMAIL')
        if recipient_info.get('phone'):
            channels.extend(['SMS', 'WHATSAPP'])
        
        return channels[:1]  # Use first available channel by default
    
    def _send_via_channel(
        self,
        channel_code: str,
        template_name: str,
        recipient_info: Dict[str, Any],
        context: Dict[str, Any],
        priority: str,
        scheduled_at: timezone.datetime,
        batch: NotificationBatch,
        **kwargs
    ) -> Dict[str, Any]:
        """Send notification via specific channel."""
        try:
            service = self.channel_services.get(channel_code)
            if not service:
                return {'success': False, 'message': f'No service for channel: {channel_code}'}
            
            # Create notification log
            log = NotificationLog.objects.create(
                user=recipient_info.get('user'),
                recipient_email=recipient_info.get('email', ''),
                recipient_phone=recipient_info.get('phone', ''),
                recipient_name=recipient_info.get('name', ''),
                channel_id=channel_code,
                batch=batch,
                status='QUEUED',
                queued_at=timezone.now(),
                metadata={'priority': priority, 'context': context}
            )
            
            # Send via channel service
            result = service.send_notification(
                template_name=template_name,
                recipient_info=recipient_info,
                context=context,
                log=log,
                **kwargs
            )
            
            return {
                'success': result.get('success', False),
                'message': result.get('message', ''),
                'channel': channel_code,
                'log_id': str(log.log_id)
            }
            
        except Exception as e:
            custom_logger.log_error(e, extra={
                'channel': channel_code,
                'template_name': template_name
            })
            return {
                'success': False,
                'message': f'Channel error: {str(e)}',
                'channel': channel_code
            }
    
    def _get_or_create_batch(self, batch_id: str) -> NotificationBatch:
        """Get existing batch or create new one."""
        try:
            return NotificationBatch.objects.get(batch_id=batch_id)
        except NotificationBatch.DoesNotExist:
            return NotificationBatch.objects.create(
                batch_id=batch_id,
                name=f"Batch {batch_id}",
                started_at=timezone.now()
            )
    
    def _success_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create success response for internal use."""
        return {
            'success': True,
            'message': data.get('message', 'Operation successful'),
            'data': data
        }
    
    def _error_response(self, message: str, status_code: int = 400) -> Dict[str, Any]:
        """Create error response for internal use."""
        return {
            'success': False,
            'message': message,
            'status_code': status_code
        }
