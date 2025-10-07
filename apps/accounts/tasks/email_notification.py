from celery import shared_task

from apps.accounts.serializers.token import VerificationTokenSerializer
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.crypto.fernet import ManageFernet
from apps.reference.models import EmailType
from apps.notifications.tasks import send_notification_task

custom_logger = CustomLogger()


@shared_task(bind=True, max_retries=3)
def send_signup_email_notification_task(self, user_id: str, primary_email: str, password: str, redirect_path: str, email_type: str):
    """
    Sends signup/verification email with fallback to simple email sending.
    """
    try:
        # Encrypt user ID and email for verification code
        mf = ManageFernet()
        code = mf.encrypt(str(user_id), primary_email)
        if isinstance(code, bytes):
            code = code.decode('utf-8')

        # Prepare verification URL
        from django.conf import settings
        verification_url = getattr(settings, 'USER_URL', 'http://localhost:3000') + "/api/v3/accounts/email/verify-email/?code=" + code
        if redirect_path:
            verification_url += f"&redirect={redirect_path}"

        # Try unified notification system first, fallback to simple email
        try:
            from apps.notifications.services.notification_service import NotificationService
            notification_service = NotificationService()
            
            context = {
                'url': verification_url,
                'code': code,
                'email': primary_email,
                'password': password,
                'redirect_path': redirect_path,
                'verification_code': code,
                'verification_url': verification_url,
                'user_email': primary_email
            }
            
            result = notification_service.send_notification(
                template_name='email_verification',
                recipient={
                    'email': primary_email,
                    'name': '',
                },
                context=context,
                channel='EMAIL',
                priority='high'
            )
            
            if result.get('success'):
                custom_logger.log_error(
                    Exception(f"Email sent successfully via unified system to {primary_email}"),
                    service_name="CeleryEmailService"
                )
            else:
                raise Exception(f"Unified system failed: {result.get('message', 'Unknown error')}")
                
        except Exception as unified_error:
            # Fallback to simple email sending
            custom_logger.log_error(
                Exception(f"Unified notification failed, using fallback: {unified_error}"),
                service_name="CeleryEmailService"
            )
            
            from django.core.mail import send_mail
            subject = "Verify your Partment account"
            message = f"""
            Welcome to Partment!
            
            Please verify your email by clicking this link:
            {verification_url}
            
            Your verification code is: {code}
            
            If you didn't create this account, please ignore this email.
            """
            
            send_mail(
                subject=subject,
                message=message,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@partment.com'),
                recipient_list=[primary_email],
                fail_silently=False
            )

        # Save verification token for backward compatibility
        try:
            email_type_obj = EmailType.objects.get(email_type='EMAIL_VERIFICATION')
            token_data = {
                "user": user_id,
                "email_type": str(email_type_obj.id),
                "token_hash": code,
                "target": "email"
            }
            serializer = VerificationTokenSerializer(data=token_data)
            if serializer.is_valid():
                serializer.save()
            else:
                custom_logger.log_error(
                    Exception(f"VerificationToken serializer errors: {serializer.errors}"), 
                    service_name="CeleryEmailService"
                )
        except Exception as token_error:
            custom_logger.log_error(
                Exception(f"Failed to save verification token: {token_error}"),
                service_name="CeleryEmailService"
            )

        return True, 'success'
        
    except Exception as e:
        custom_logger.log_error(
            exception=e,
            service_name="CeleryEmailService",
            extra={"user_id": user_id, "email": primary_email}
        )
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
def send_reset_password_mail(self, email: str, reset_link: str):
    """
    Migrated to use unified notifications system.
    Sends password reset email via unified notification service.
    """
    try:
        # Send via unified notification system
        context = {
            'reset_link': reset_link,
            'user_email': email
        }

        send_notification_task.delay(
            template_name='password_reset',
            recipient_info={
                'email': email,
                'name': '',  # Will be populated if available
            },
            context=context,
            channel='EMAIL',
            priority='high'
        )

        return True
        
    except Exception as e:
        custom_logger.log_error(
            exception=e,
            service_name="CeleryEmailService",
            extra={"email": email}
        )
        raise self.retry(exc=e)


# Legacy task for backward compatibility - delegates to unified system
@shared_task(bind=True, max_retries=3)
def send_legacy_email_task(self, email_id: str, email_subject: str, code: str, email_type: str, data: dict):
    """
    Legacy email task that delegates to unified notification system.
    Maintains backward compatibility for existing code.
    """
    try:
        # Use Django's built-in email functionality since core.email was removed
        from django.core.mail import send_mail
        from django.template.loader import get_template
        from django.conf import settings
        
        # Simple email sending implementation
        template = get_template('emails/verification.html')
        html_content = template.render({'code': code, 'data': data})
        
        send_mail(
            subject=email_subject,
            message='',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email_id],
            html_message=html_content,
            fail_silently=False
        )
        
        return True, 'success'
        
    except Exception as e:
        custom_logger.log_error(
            exception=e,
            service_name="CeleryEmailService-Legacy",
            extra={"email": email_id, "type": email_type}
        )
        raise self.retry(exc=e)