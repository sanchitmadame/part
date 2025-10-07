"""
WhatsApp service for the unified notifications module.
Migrated from apps/accounts/services/whatsapp_service.py with enhanced functionality.
"""
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from django.utils import timezone

from apps.common.helpers.CloudWatch.formatters import CustomLogger
from ..models import NotificationTemplate, NotificationLog

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()


class WhatsAppService:
    """
    WhatsApp service for sending verification codes and notifications.
    Enhanced version of the original WhatsAppService with notification log integration.
    """
    
    def __init__(self):
        self.provider = getattr(settings, 'WHATSAPP_PROVIDER', 'default')
        self.api_key = getattr(settings, 'WHATSAPP_API_KEY', None)
        self.api_secret = getattr(settings, 'WHATSAPP_API_SECRET', None)
        self.from_number = getattr(settings, 'WHATSAPP_FROM_NUMBER', None)
    
    def send_notification(
        self,
        template_name: str,
        recipient_info: Dict[str, Any],
        context: Dict[str, Any],
        log: NotificationLog,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send WhatsApp notification using template.
        
        Args:
            template_name: Name of the WhatsApp template
            recipient_info: Recipient information dict
            context: Template context variables
            log: NotificationLog instance for tracking
            **kwargs: Additional WhatsApp parameters
            
        Returns:
            Dict with success status and message
        """
        try:
            # Get WhatsApp template
            template = self._get_template(template_name, 'WHATSAPP')
            if not template:
                return self._update_log_and_return(
                    log, 'FAILED', f"Template '{template_name}' not found"
                )
            
            # Get recipient phone number
            phone_number = recipient_info.get('phone')
            if not phone_number:
                return self._update_log_and_return(
                    log, 'FAILED', "No phone number provided"
                )
            
            # Validate phone number
            if not self.validate_phone_number(phone_number):
                return self._update_log_and_return(
                    log, 'FAILED', "Invalid phone number format"
                )
            
            # Render WhatsApp content
            message = self._render_template_string(template.body_text, context)
            
            # Update log with content
            log.template = template
            log.subject = template.subject or ''
            log.content = message
            log.status = 'SENDING'
            log.provider = self.provider
            log.save()
            
            # Send WhatsApp message
            result = self._send_whatsapp(phone_number, message, **kwargs)
            
            if result['success']:
                return self._update_log_and_return(
                    log, 'SENT', "WhatsApp sent successfully",
                    sent_at=timezone.now(),
                    external_id=result.get('message_id')
                )
            else:
                return self._update_log_and_return(
                    log, 'FAILED', result['message']
                )
                
        except Exception as e:
            custom_logger.log_error(e, extra={
                'template_name': template_name,
                'recipient_phone': recipient_info.get('phone'),
                'log_id': str(log.log_id)
            })
            return self._update_log_and_return(
                log, 'FAILED', f"WhatsApp sending error: {str(e)}"
            )
    
    def send_verification_code(self, phone_number: str, code: str, **kwargs) -> Dict[str, Any]:
        """
        Send verification code via WhatsApp (legacy compatibility method).
        
        Args:
            phone_number: Phone number in E.164 format
            code: 6-digit verification code
            **kwargs: Additional parameters for WhatsApp provider
            
        Returns:
            Dict with success status and message
        """
        try:
            if not self.validate_phone_number(phone_number):
                return {
                    'success': False,
                    'message': 'Invalid phone number format',
                    'provider': self.provider
                }
            
            message = f"Your verification code is: {code}. Valid for 10 minutes."
            
            result = self._send_whatsapp(phone_number, message, **kwargs)
            
            # Log the WhatsApp attempt
            logger.info(f"WhatsApp verification code sent to {phone_number} via {self.provider}")
            
            return result
            
        except Exception as e:
            custom_logger.log_error(e, extra={
                'phone_number': phone_number,
                'provider': self.provider,
                'error': str(e)
            })
            return {
                'success': False,
                'message': f"Failed to send WhatsApp: {str(e)}",
                'provider': self.provider
            }
    
    def send_whatsapp_notification(self, phone_number: str, message: str, **kwargs) -> Dict[str, Any]:
        """
        Send general notification via WhatsApp (legacy compatibility method).
        
        Args:
            phone_number: Phone number in E.164 format
            message: Message content
            **kwargs: Additional parameters for WhatsApp provider
            
        Returns:
            Dict with success status and message
        """
        try:
            if not self.validate_phone_number(phone_number):
                return {
                    'success': False,
                    'message': 'Invalid phone number format',
                    'provider': self.provider
                }
            
            result = self._send_whatsapp(phone_number, message, **kwargs)
            
            # Log the WhatsApp attempt
            logger.info(f"WhatsApp notification sent to {phone_number} via {self.provider}")
            
            return result
            
        except Exception as e:
            custom_logger.log_error(e, extra={
                'phone_number': phone_number,
                'provider': self.provider,
                'error': str(e)
            })
            return {
                'success': False,
                'message': f"Failed to send WhatsApp notification: {str(e)}",
                'provider': self.provider
            }
    
    def retry_notification(self, log: NotificationLog) -> Dict[str, Any]:
        """
        Retry a failed WhatsApp notification.
        
        Args:
            log: NotificationLog instance to retry
            
        Returns:
            Dict with retry result
        """
        try:
            if not log.can_retry:
                return {'success': False, 'message': 'Cannot retry this notification'}
            
            # Increment retry count
            log.retry_count += 1
            log.status = 'SENDING'
            log.save()
            
            # Retry sending
            result = self._send_whatsapp(log.recipient_phone, log.content)
            
            if result['success']:
                return self._update_log_and_return(
                    log, 'SENT', "WhatsApp retry successful",
                    sent_at=timezone.now(),
                    external_id=result.get('message_id')
                )
            else:
                return self._update_log_and_return(
                    log, 'FAILED', f"Retry failed: {result['message']}"
                )
                
        except Exception as e:
            custom_logger.log_error(e, extra={'log_id': str(log.log_id)})
            return self._update_log_and_return(
                log, 'FAILED', f"Retry error: {str(e)}"
            )
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """
        Validate phone number format for WhatsApp.
        
        Args:
            phone_number: Phone number to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not phone_number:
            return False
        
        # Remove any non-digit characters except +
        cleaned = ''.join(c for c in phone_number if c.isdigit() or c == '+')
        
        # Check if it starts with + and has 10-15 digits
        if cleaned.startswith('+') and 10 <= len(cleaned) - 1 <= 15:
            return True
        
        return False
    
    def _send_whatsapp(self, phone_number: str, message: str, **kwargs) -> Dict[str, Any]:
        """
        Send WhatsApp message using configured provider.
        
        Args:
            phone_number: Phone number in E.164 format
            message: Message content
            **kwargs: Additional provider parameters
            
        Returns:
            Dict with success status and message
        """
        try:
            # TODO: Implement actual WhatsApp provider integration
            # For now, just log the attempt (placeholder implementation)
            logger.info(f"WhatsApp would be sent to {phone_number}: {message}")
            
            # Simulate successful sending
            message_id = f"wa_{phone_number}_{timezone.now().timestamp()}"
            
            return {
                'success': True,
                'message': 'WhatsApp sent successfully',
                'provider': self.provider,
                'message_id': message_id
            }
            
        except Exception as e:
            logger.error(f"Failed to send WhatsApp to {phone_number}: {str(e)}")
            return {
                'success': False,
                'message': f"Failed to send WhatsApp: {str(e)}",
                'provider': self.provider
            }
    
    def _get_template(self, template_name: str, template_type: str) -> Optional[NotificationTemplate]:
        """Get active notification template."""
        try:
            return NotificationTemplate.objects.filter(
                name=template_name,
                template_type=template_type,
                is_active=True
            ).order_by('-version').first()
        except Exception:
            return None
    
    def _render_template_string(self, template_string: str, context: Dict[str, Any]) -> str:
        """Render template string with context variables."""
        if not template_string:
            return ""
        
        try:
            # Simple string formatting for now
            return template_string.format(**context)
        except (KeyError, ValueError):
            # Return original string if formatting fails
            return template_string
    
    def _update_log_and_return(
        self,
        log: NotificationLog,
        status: str,
        message: str,
        **update_fields
    ) -> Dict[str, Any]:
        """Update notification log and return result."""
        log.status = status
        log.error_message = message if status == 'FAILED' else ''
        
        # Update additional fields
        for field, value in update_fields.items():
            setattr(log, field, value)
        
        log.save()
        
        return {
            'success': status in ['SENT', 'DELIVERED'],
            'message': message,
            'status': status
        }
