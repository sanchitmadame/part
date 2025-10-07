"""
Compatibility wrapper for existing email services.
Provides backward compatibility while migrating to the unified notifications module.
"""
from typing import Dict, Any, Optional
from apps.common.helpers.response import CustomResponse
from .services import NotificationService


class EmailNotificationCompat:
    """
    Compatibility wrapper that mimics the interface of existing EmailNotification classes.
    This allows existing code to work unchanged while using the new unified system.
    """
    
    def __init__(self):
        self.notification_service = NotificationService()
        self.response_helper = CustomResponse()
    
    def send_verification_email(
        self,
        user_email: str,
        verification_code: str,
        verification_url: str = None,
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send email verification (compatible with existing interface).
        
        Args:
            user_email: User's email address
            verification_code: Verification code
            verification_url: Verification URL
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name or 'User',
            'verification_code': verification_code,
            'verification_url': verification_url,
            'url': verification_url,  # Template expects 'url' key
            'code': verification_code,  # Template expects 'code' key
            'email': user_email,  # Template expects 'email' key
            'user_email': user_email,
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='email_verification',
            recipient={'email': user_email, 'name': user_name},
            context=context,
            channel='EMAIL'
        )
        
        if result.get('success'):
            return CustomResponse().success_response(
                data={
                    'message': 'Verification email sent successfully',
                    'recipient': user_email
                }
            )
        else:
            return CustomResponse().error_response(
                error_message=result.get('message', 'Failed to send verification email')
            )
    
    def send_password_reset_email(
        self,
        user_email: str,
        reset_token: str,
        reset_url: str = None,
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send password reset email (compatible with existing interface).
        
        Args:
            user_email: User's email address
            reset_token: Password reset token
            reset_url: Password reset URL
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name or 'User',
            'reset_token': reset_token,
            'reset_url': reset_url,
            'user_email': user_email,
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='password_reset',
            recipient={'email': user_email, 'name': user_name},
            context=context,
            channel='EMAIL'
        )
        
        if result['success']:
            return self.response_helper.success_response({
                'message': 'Password reset email sent successfully',
                'recipient': user_email
            }, message='Password reset email sent successfully')
        else:
            return self.response_helper.error_response(result['message'])
    
    def send_welcome_email(
        self,
        user_email: str,
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send welcome email (compatible with existing interface).
        
        Args:
            user_email: User's email address
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name or 'User',
            'user_email': user_email,
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='welcome_email',
            recipient={'email': user_email, 'name': user_name},
            context=context,
            channel='EMAIL'
        )
        
        if result['success']:
            return self.response_helper.success_response({
                'message': 'Welcome email sent successfully',
                'recipient': user_email
            }, message='Welcome email sent successfully')
        else:
            return self.response_helper.error_response(result['message'])
    
    def send_booking_confirmation_email(
        self,
        user_email: str,
        booking_details: Dict[str, Any],
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send booking confirmation email.
        
        Args:
            user_email: User's email address
            booking_details: Dictionary with booking information
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name or 'User',
            'user_email': user_email,
            **booking_details,
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='booking_confirmation',
            recipient={'email': user_email, 'name': user_name},
            context=context,
            channel='EMAIL'
        )
        
        if result['success']:
            return self.response_helper.success_response({
                'message': 'Booking confirmation email sent successfully',
                'recipient': user_email
            }, message='Booking confirmation email sent successfully')
        else:
            return self.response_helper.error_response(result['message'])
    
    def send_payment_confirmation_email(
        self,
        user_email: str,
        payment_details: Dict[str, Any],
        user_name: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send payment confirmation email.
        
        Args:
            user_email: User's email address
            payment_details: Dictionary with payment information
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        context = {
            'user_name': user_name or 'User',
            'user_email': user_email,
            **payment_details,
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='payment_confirmation',
            recipient={'email': user_email, 'name': user_name},
            context=context,
            channel='EMAIL'
        )
        
        if result['success']:
            return self.response_helper.success_response({
                'message': 'Payment confirmation email sent successfully',
                'recipient': user_email
            }, message='Payment confirmation email sent successfully')
        else:
            return self.response_helper.error_response(result['message'])
    
    def send_templated_email(
        self,
        to_email: str,
        template_name: str,
        context: Dict[str, Any] = None,
        from_email: str = None,
        **kwargs
    ) -> CustomResponse:
        """
        Send templated email (generic method for any template).
        
        Args:
            to_email: Recipient email address
            template_name: Name of the email template
            context: Template context variables
            from_email: Sender email address (ignored, uses system default)
            **kwargs: Additional parameters
            
        Returns:
            CustomResponse with success status
        """
        result = self.notification_service.send_notification(
            template_name=template_name,
            recipient={'email': to_email},
            context=context or {},
            channel='EMAIL',
            **kwargs
        )
        
        if result['success']:
            return self.response_helper.success_response({
                'message': f'Email sent successfully using template: {template_name}',
                'recipient': to_email,
                'template': template_name
            }, message=f'Email sent successfully using template: {template_name}')
        else:
            return self.response_helper.error_response(result['message'])


class SMSNotificationCompat:
    """
    Compatibility wrapper for SMS services.
    """
    
    def __init__(self):
        self.notification_service = NotificationService()
        self.response_helper = CustomResponse()
    
    def send_verification_code(
        self,
        phone_number: str,
        code: str,
        user_name: str = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send SMS verification code (compatible with existing interface).
        
        Args:
            phone_number: Phone number in E.164 format
            code: 6-digit verification code
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and message
        """
        context = {
            'verification_code': code,
            'user_name': user_name or 'User',
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='sms_verification',
            recipient={'phone': phone_number, 'name': user_name},
            context=context,
            channel='SMS'
        )
        
        return {
            'success': result['success'],
            'message': result['message'] if result['success'] else f"Failed to send SMS: {result['message']}",
            'provider': 'unified_notifications'
        }
    
    def send_2fa_code(
        self,
        phone_number: str,
        code: str,
        user_name: str = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send SMS 2FA code.
        
        Args:
            phone_number: Phone number in E.164 format
            code: 6-digit 2FA code
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and message
        """
        context = {
            'verification_code': code,
            'user_name': user_name or 'User',
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='sms_2fa',
            recipient={'phone': phone_number, 'name': user_name},
            context=context,
            channel='SMS'
        )
        
        return {
            'success': result['success'],
            'message': result['message'] if result['success'] else f"Failed to send SMS: {result['message']}",
            'provider': 'unified_notifications'
        }


class WhatsAppNotificationCompat:
    """
    Compatibility wrapper for WhatsApp services.
    """
    
    def __init__(self):
        self.notification_service = NotificationService()
        self.response_helper = CustomResponse()
    
    def send_verification_code(
        self,
        phone_number: str,
        code: str,
        user_name: str = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send WhatsApp verification code (compatible with existing interface).
        
        Args:
            phone_number: Phone number in E.164 format
            code: 6-digit verification code
            user_name: User's name
            **kwargs: Additional parameters
            
        Returns:
            Dict with success status and message
        """
        context = {
            'verification_code': code,
            'user_name': user_name or 'User',
            **kwargs
        }
        
        result = self.notification_service.send_notification(
            template_name='whatsapp_verification',
            recipient={'phone': phone_number, 'name': user_name},
            context=context,
            channel='WHATSAPP'
        )
        
        return {
            'success': result['success'],
            'message': result['message'] if result['success'] else f"Failed to send WhatsApp: {result['message']}",
            'provider': 'unified_notifications'
        }


# Legacy aliases for backward compatibility
EmailNotification = EmailNotificationCompat
SMSService = SMSNotificationCompat
WhatsAppService = WhatsAppNotificationCompat
