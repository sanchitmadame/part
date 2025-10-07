"""
SMS-related Celery tasks for accounts module.
"""

from celery import shared_task
from apps.accounts.services.sms_service import SMSService


@shared_task(bind=True, max_retries=3)
def send_sms_verification_code(self, phone_number: str, code: str):
    """
    Send SMS verification code asynchronously.
    
    Args:
        phone_number: Phone number in E.164 format
        code: 6-digit verification code
        
    Returns:
        Dict with success status and message
    """
    try:
        sms_service = SMSService()
        result = sms_service.send_verification_code(phone_number, code)
        
        if not result.get('success'):
            # Retry on failure
            raise Exception(result.get('message', 'SMS sending failed'))
        
        return result
        
    except Exception as exc:
        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        else:
            # Final failure - log and return error
            return {
                "success": False,
                "message": f"Failed to send SMS after {self.max_retries} retries: {str(exc)}",
                "phone_number": phone_number
            }


@shared_task(bind=True, max_retries=3)
def send_sms_notification(self, phone_number: str, message: str):
    """
    Send SMS notification asynchronously.
    
    Args:
        phone_number: Phone number in E.164 format
        message: Message content
        
    Returns:
        Dict with success status and message
    """
    try:
        sms_service = SMSService()
        result = sms_service.send_notification(phone_number, message)
        
        if not result.get('success'):
            raise Exception(result.get('message', 'SMS notification failed'))
        
        return result
        
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        else:
            return {
                "success": False,
                "message": f"Failed to send SMS notification after {self.max_retries} retries: {str(exc)}",
                "phone_number": phone_number
            }
