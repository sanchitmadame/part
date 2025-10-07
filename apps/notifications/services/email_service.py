"""
Consolidated email service for the unified notifications module.
Migrates functionality from multiple EmailNotification classes across the project.
"""
import logging
from typing import Dict, Any, Optional, List
from django.conf import settings
from django.core.mail import send_mail, EmailMultiAlternatives
from django.utils import timezone

from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse
from ..models import NotificationTemplate, NotificationLog

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()


class EmailService:
    """
    Consolidated email service that handles all email functionality.
    Replaces multiple EmailNotification classes across the project.
    """
    
    def __init__(self):
        self.from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@partment.co')
        self.smtp_backend = getattr(settings, 'EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')
    
    def send_notification(
        self,
        template_name: str,
        recipient_info: Dict[str, Any],
        context: Dict[str, Any],
        log: NotificationLog,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send email notification using template.
        
        Args:
            template_name: Name of the email template
            recipient_info: Recipient information dict
            context: Template context variables
            log: NotificationLog instance for tracking
            **kwargs: Additional email parameters
            
        Returns:
            Dict with success status and message
        """
        try:
            # Get email template
            template = self._get_template(template_name, 'EMAIL')
            if not template:
                return self._update_log_and_return(
                    log, 'FAILED', f"Template '{template_name}' not found"
                )
            
            # Get recipient email
            recipient_email = recipient_info.get('email')
            if not recipient_email:
                return self._update_log_and_return(
                    log, 'FAILED', "No email address provided"
                )
            
            # Render email content
            subject = self._render_template_string(template.subject, context)
            body_text = self._render_template_string(template.body_text, context)
            body_html = self._render_template_string(template.body_html, context) if template.body_html else None
            
            # Update log with content (prefer HTML over text for richer content)
            log.template = template
            log.subject = subject
            log.content = body_html if body_html else body_text
            log.status = 'SENDING'
            log.save()
            
            # Send email
            result = self._send_email(
                to_email=recipient_email,
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                from_email=kwargs.get('from_email', self.from_email),
                **kwargs
            )
            
            if result['success']:
                return self._update_log_and_return(
                    log, 'SENT', "Email sent successfully", 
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
                'recipient_email': recipient_info.get('email'),
                'log_id': str(log.log_id)
            })
            return self._update_log_and_return(
                log, 'FAILED', f"Email sending error: {str(e)}"
            )
    
    def send_templated_email(
        self,
        to_email: str,
        template_name: str,
        context: Dict[str, Any] = None,
        from_email: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send templated email (legacy compatibility method).
        
        Args:
            to_email: Recipient email address
            template_name: Name of the email template
            context: Template context variables
            from_email: Sender email address
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        try:
            # Get template
            template = self._get_template(template_name, 'EMAIL')
            if not template:
                return CustomResponse.error(f"Template '{template_name}' not found")
            
            # Render content
            context = context or {}
            subject = self._render_template_string(template.subject, context)
            body_text = self._render_template_string(template.body_text, context)
            body_html = self._render_template_string(template.body_html, context) if template.body_html else None
            
            # Send email
            result = self._send_email(
                to_email=to_email,
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                from_email=from_email or self.from_email,
                **kwargs
            )
            
            if result['success']:
                return CustomResponse.success({
                    'message': 'Email sent successfully',
                    'recipient': to_email,
                    'template': template_name
                })
            else:
                return CustomResponse.error(result['message'])
                
        except Exception as e:
            custom_logger.log_error(e, extra={
                'template_name': template_name,
                'to_email': to_email
            })
            return CustomResponse.error(f"Failed to send email: {str(e)}")
    
    def send_verification_email(
        self,
        user_email: str,
        verification_code: str,
        verification_url: str = None,
        user=None,
        redirect_path: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send email verification (legacy compatibility method).
        
        Args:
            user_email: User's email address
            verification_code: Verification code
            verification_url: Verification URL
            redirect_path: Optional redirect path
            user: User object
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        # Prepare template context (matching accounts_old pattern)
        context = {
            'url': verification_url,  # Primary URL variable used in template
            'code': verification_code,  # Encrypted verification code
            'email': user.primary_email if user else user_email,  # User's email address
            'redirect_path': redirect_path,  # Optional redirect path
            'password': None,  # Optional password field (not used in verification)
            # Additional variables for compatibility
            'user_name': (user.first_name if user and user.first_name else user_email.split('@')[0]),
            'verification_url': verification_url,
            'verification_code': verification_code,
            'user_email': user.primary_email if user else user_email
        }
        
        return self.send_templated_email(
            to_email=user_email,
            template_name='email_verification',
            context=context
        )
    
    def send_password_reset_email(
        self,
        user_email: str,
        reset_token: str,
        reset_url: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send password reset email (legacy compatibility method).
        
        Args:
            user_email: User's email address
            reset_token: Password reset token
            reset_url: Password reset URL
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'reset_token': reset_token,
            'reset_url': reset_url,
            'user_email': user_email,
            **kwargs
        }
        
        return self.send_templated_email(
            to_email=user_email,
            template_name='password_reset',
            context=context
        )
    
    def send_welcome_email(
        self,
        user_email: str,
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send welcome email (legacy compatibility method).
        
        Args:
            user_email: User's email address
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name,
            'user_email': user_email,
            **kwargs
        }
        
        return self.send_templated_email(
            to_email=user_email,
            template_name='welcome_email',
            context=context
        )
    
    def retry_notification(self, log: NotificationLog) -> Dict[str, Any]:
        """
        Retry a failed email notification.
        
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
            result = self._send_email(
                to_email=log.recipient_email,
                subject=log.subject,
                body_text=log.content,
                body_html=None  # TODO: Store HTML content in log if needed
            )
            
            if result['success']:
                return self._update_log_and_return(
                    log, 'SENT', "Email retry successful",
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
    
    def _send_email(
        self,
        to_email: str,
        subject: str,
        body_text: str,
        body_html: str = None,
        from_email: str = None,
        attachments: List = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send email using Django's email backend.
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body_text: Plain text body
            body_html: HTML body (optional)
            from_email: Sender email
            attachments: List of attachments
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and message
        """
        try:
            from_email = from_email or self.from_email
            
            if body_html:
                # Send multipart email
                msg = EmailMultiAlternatives(
                    subject=subject,
                    body=body_text,
                    from_email=from_email,
                    to=[to_email]
                )
                msg.attach_alternative(body_html, "text/html")
                
                # Add attachments if provided
                if attachments:
                    for attachment in attachments:
                        msg.attach(*attachment)
                
                msg.send()
            else:
                # Send plain text email
                send_mail(
                    subject=subject,
                    message=body_text,
                    from_email=from_email,
                    recipient_list=[to_email],
                    fail_silently=False
                )
            
            logger.info(f"Email sent successfully to {to_email}")
            return {
                'success': True,
                'message': 'Email sent successfully',
                'message_id': f"email_{to_email}_{timezone.now().timestamp()}"
            }
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return {
                'success': False,
                'message': f"Failed to send email: {str(e)}"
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
            # TODO: Implement proper Django template rendering if needed
            return template_string.format(**context)
        except (KeyError, ValueError) as e:
            # Log the error and return original string if formatting fails
            logger.warning(f"Template rendering failed: {str(e)}, context keys: {list(context.keys())}")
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
