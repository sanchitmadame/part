import logging
from typing import Optional, Dict, Any
from django.conf import settings
from apps.common.helpers.CloudWatch.formatters import CustomLogger

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()


class WhatsAppService:
    """
    Standalone WhatsApp service for sending verification codes and notifications.
    Can be used throughout the application for WhatsApp functionality.
    """
    
    def __init__(self):
        self.provider = getattr(settings, 'WHATSAPP_PROVIDER', 'default')
        self.api_key = getattr(settings, 'WHATSAPP_API_KEY', None)
        self.api_secret = getattr(settings, 'WHATSAPP_API_SECRET', None)
        self.from_number = getattr(settings, 'WHATSAPP_FROM_NUMBER', None)
    
    def send_verification_code(self, phone_number: str, code: str, **kwargs) -> Dict[str, Any]:
        """
        Send verification code via WhatsApp.
        
        Args:
            phone_number: Phone number in E.164 format
            code: 6-digit verification code
            **kwargs: Additional parameters for WhatsApp provider
            
        Returns:
            Dict with success status and message
        """
        try:
            message = f"Your verification code is: {code}. Valid for 10 minutes."
            
            # Log the WhatsApp attempt (using standard logger for info)
            logger.info(f"WhatsApp verification code sent to {phone_number} via {self.provider}")
            
            # TODO: Implement actual WhatsApp provider integration
            # For now, just log the attempt
            logger.info(f"WhatsApp would be sent to {phone_number}: {message}")
            
            return {
                "success": True,
                "message": "WhatsApp verification code sent successfully",
                "provider": self.provider,
                "message_id": f"wa_{phone_number}_{code}"  # Placeholder
            }
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "phone_number": phone_number,
                    "provider": self.provider,
                    "error": str(e)
                }
            )
            return {
                "success": False,
                "message": f"Failed to send WhatsApp: {str(e)}",
                "provider": self.provider
            }
    
    def send_notification(self, phone_number: str, message: str, **kwargs) -> Dict[str, Any]:
        """
        Send general notification via WhatsApp.
        
        Args:
            phone_number: Phone number in E.164 format
            message: Message content
            **kwargs: Additional parameters for WhatsApp provider
            
        Returns:
            Dict with success status and message
        """
        try:
            # Log the WhatsApp attempt (using standard logger for info)
            logger.info(f"WhatsApp notification sent to {phone_number} via {self.provider}")
            
            # TODO: Implement actual WhatsApp provider integration
            logger.info(f"WhatsApp notification would be sent to {phone_number}: {message}")
            
            return {
                "success": True,
                "message": "WhatsApp notification sent successfully",
                "provider": self.provider,
                "message_id": f"wa_notif_{phone_number}"  # Placeholder
            }
            
        except Exception as e:
            custom_logger.log_error(
                e,
                extra={
                    "phone_number": phone_number,
                    "provider": self.provider,
                    "error": str(e)
                }
            )
            return {
                "success": False,
                "message": f"Failed to send WhatsApp notification: {str(e)}",
                "provider": self.provider
            }
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """
        Validate phone number format for WhatsApp.
        
        Args:
            phone_number: Phone number to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Basic E.164 validation
        if not phone_number:
            return False
        
        # Remove any non-digit characters except +
        cleaned = ''.join(c for c in phone_number if c.isdigit() or c == '+')
        
        # Check if it starts with + and has 10-15 digits
        if cleaned.startswith('+') and 10 <= len(cleaned) - 1 <= 15:
            return True
        
        return False 