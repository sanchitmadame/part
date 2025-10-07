"""
Signal handlers for login attempt events.
These handlers demonstrate how to use the signals for monitoring, logging, and notifications.
"""
import logging
import os
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from decouple import config
from django.dispatch import Signal

from apps.accounts.services.login_attempt_service import account_locked, account_unlocked
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.users.models import UserAuth

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()

# Signal for successful login to replicate to legacy system
login_success = Signal()


@receiver(account_locked)
def handle_account_locked(sender, user, email, attempts, lock_duration, **kwargs):
    """
    Handle account locking events.
    
    Args:
        sender: LoginAttemptService class
        user: User instance (can be None if user doesn't exist)
        email: Email address that was locked
        attempts: Number of failed attempts
        lock_duration: Lock duration in seconds
        **kwargs: Additional signal data
    """
    logger.warning(f"Account locked: {email} after {attempts} failed attempts")
    
    # Log to CloudWatch for monitoring
    custom_logger.log_error(
        f"Account locked after {attempts} failed attempts",
        service_name="LoginAttemptSecurity",
        extra={
            "email": email,
            "user_id": str(user.user_id) if user else None,
            "attempts": attempts,
            "lock_duration": lock_duration,
            "event_type": "account_locked"
        }
    )
    
    # Send security notification email (if user exists and email notifications are enabled)
    send_notifications = getattr(settings, 'SEND_SECURITY_NOTIFICATIONS', False) or config("SEND_SECURITY_NOTIFICATIONS", default=False, cast=bool)
    if user and send_notifications:
        try:
            send_security_notification_email(user, email, attempts, lock_duration)
        except Exception as e:
            logger.error(f"Failed to send security notification: {e}")
    
    # You can add more handlers here:
    # - Push notification to admin dashboard
    # - Update security metrics
    # - Trigger additional security measures
    # - Log to external security monitoring system


@receiver(account_unlocked)
def handle_account_unlocked(sender, user, email, **kwargs):
    """
    Handle account unlocking events (after successful login).
    
    Args:
        sender: LoginAttemptService class
        user: User instance
        email: Email address that was unlocked
        **kwargs: Additional signal data
    """
    logger.info(f"Account unlocked: {email} after successful login")
    
    # Log to CloudWatch for monitoring
    custom_logger.log_error(
        f"Account unlocked after successful login",
        service_name="LoginAttemptSecurity",
        extra={
            "email": email,
            "user_id": str(user.user_id) if user else None,
            "event_type": "account_unlocked"
        }
    )
    
    # Send unlock notification email (optional)
    send_unlock_notifications = getattr(settings, 'SEND_UNLOCK_NOTIFICATIONS', False) or config("SEND_UNLOCK_NOTIFICATIONS", default=False, cast=bool)
    if user and send_unlock_notifications:
        try:
            send_unlock_notification_email(user, email)
        except Exception as e:
            logger.error(f"Failed to send unlock notification: {e}")


def send_security_notification_email(user, email, attempts, lock_duration):
    """
    Send security notification email when account is locked.
    """
    subject = "Security Alert: Account Locked"
    message = f"""
    Hello,
    
    Your account ({email}) has been temporarily locked due to {attempts} failed login attempts.
    
    For your security, the account will be unlocked automatically in {lock_duration // 60} minutes.
    
    If this wasn't you, please:
    1. Change your password immediately after the lock expires
    2. Enable two-factor authentication
    3. Contact our support team
    
    If this was you, please wait {lock_duration // 60} minutes before trying again.
    
    Best regards,
    Security Team
    """
    
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
            recipient_list=[email],
            fail_silently=False
        )
        logger.info(f"Security notification sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send security notification to {email}: {e}")


def send_unlock_notification_email(user, email):
    """
    Send notification email when account is unlocked.
    """
    subject = "Account Access Restored"
    message = f"""
    Hello,
    
    Your account ({email}) has been unlocked after a successful login.
    
    If this wasn't you, please change your password immediately and contact support.
    
    Best regards,
    Security Team
    """
    
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
            recipient_list=[email],
            fail_silently=False
        )
        logger.info(f"Unlock notification sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send unlock notification to {email}: {e}")


@receiver(login_success)
def replicate_login_to_legacy(sender, user, **kwargs):
    """
    Replicate successful login to legacy UserAuth by incrementing login_count.
    """
    try:
        with transaction.atomic():
            userauth = UserAuth.objects.filter(email=user.primary_email).first()
            if userauth:
                userauth.login_count += 1
                userauth.save()
                logger.info(f"Updated login_count for legacy user {user.primary_email}")
    except Exception as e:
        logger.error(f"Failed to replicate login to legacy system for user {user.primary_email}: {e}")


# Example of additional monitoring functions you could add:

def track_security_metrics(email, event_type, attempts=None):
    """
    Track security metrics for monitoring dashboards.
    You could send this data to Prometheus, CloudWatch, or other monitoring systems.
    """
    # Example: Send metrics to CloudWatch
    # cloudwatch.put_metric_data(
    #     Namespace='Security/LoginAttempts',
    #     MetricData=[
    #         {
    #             'MetricName': event_type,
    #             'Value': attempts or 1,
    #             'Unit': 'Count'
    #         }
    #     ]
    # )
    pass


def notify_admin_dashboard(email, event_type, details):
    """
    Send real-time notifications to admin dashboard.
    You could use WebSockets, push notifications, etc.
    """
    # Example: Push to admin dashboard via WebSocket
    # channel_layer = get_channel_layer()
    # async_to_sync(channel_layer.group_send)(
    #     "admin_notifications",
    #     {
    #         "type": "security_alert",
    #         "message": {
    #             "email": email,
    #             "event": event_type,
    #             "details": details
    #         }
    #     }
    # )
    pass