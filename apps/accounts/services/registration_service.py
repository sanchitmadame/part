"""
Registration service for user signup and email verification business logic.
"""
import logging
import random
import string
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import get_template
from django.utils import timezone

from apps.accounts.models import EmailLog, VerificationCode
from apps.common.crypto.fernet import ManageFernet
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.reference.models import EmailType

logger = logging.getLogger(__name__)
custom_logger = CustomLogger()

CODE_LENGTH = 6
CODE_TTL_MINUTES = 15


class EmailNotification:
    """
    Email notification helper class.
    """
    def send_email(self, email_id, email_subject, code, email_type, data):
        """
        Send email with template
        :param email_id:
        :param email_subject:
        :param code:
        :param email_type:
        :param data:
        :return:
        """
        try:
            if email_type == "welcome":  # welcome page
                html_template = get_template("email_templates/welcome.html")
                text_template = get_template("email_templates/verify_email.txt")
                url = settings.USER_URL + "/auth/verify_email/?code=" + code
                if data.get("redirect_path"):
                    url += f"&redirect={data['redirect_path']}"
            else:
                html_template = None
                text_template = None
                url = ""

            if not html_template:
                raise Exception("Error: Invalid email_type.")

            context = {"url": url, "code": code, "email": email_id, **data}

            html_content = html_template.render(context)
            text_content = text_template.render(context) if text_template else ""

            # Send email
            email_status = send_mail(
                subject=email_subject,
                message=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email_id],
                html_message=html_content,
                fail_silently=False,
            )

            return email_status

        except Exception as e:
            custom_logger.log_error(e, service_name="EmailNotification")
            return False


class RegistrationService:
    """
    Service class for handling user registration business logic.
    """
    
    @staticmethod
    def generate_verification_code(length=CODE_LENGTH):
        """
        Generate a random verification code.
        """
        return "".join(random.choices(string.digits, k=length))
    
    @staticmethod
    def create_and_send_email_code(user, email):
        """
        Generate and send email verification code.
        """
        code = RegistrationService.generate_verification_code()
        expires = timezone.now() + timedelta(minutes=CODE_TTL_MINUTES)
        VerificationCode.objects.create(
            user=user,
            code=code,
            type="EMAIL",
            expires_at=expires,
        )
        subject = "Your Email Verification Code"
        message = (
            f"Your verification code is {code}. It expires in {CODE_TTL_MINUTES} minutes."
        )
        send_mail(subject, message, None, [email])
    
    @staticmethod
    def create_and_send_phone_code(user, phone_number, ttl_minutes=15):
        """
        Generate a numeric code, persist it as a VerificationCode of type 'SMS_2FA',
        and (for now) log or console-print it for local testing.
        """
        code = RegistrationService.generate_verification_code()
        expires = timezone.now() + timedelta(minutes=ttl_minutes)
        VerificationCode.objects.create(
            user=user,
            type="SMS_2FA",
            code=code,
            expires_at=expires,
            used=False,
        )
        # SMS provider
        logger.info(f"Sent phone verification code to {phone_number}: {code}")
        return code
    
    @staticmethod
    def register_user(user_data):
        """
        Register a new user.
        """
        # TODO: Implement user registration logic
        pass
    
    @staticmethod
    def send_verification_email(user, email):
        """
        Send email verification.
        """
        # TODO: Implement email verification sending
        pass
    
    @staticmethod
    def verify_email(token):
        """
        Verify email with token.
        """
        # TODO: Implement email verification logic
        pass
    
    @staticmethod
    def send_signup_email_notification(user, password, redirect_path=None):
        """
        Send signup verification email
        :param user: User object
        :param password: User password
        :param redirect_path: Optional redirect path after verification
        :return: (email_status, message)
        """
        try:
            # Encrypt user ID and email
            mf = ManageFernet()
            code = mf.encrypt(user.user_id, user.primary_email)
            code = code.decode("utf-8")

            # Send verification email
            en = EmailNotification()
            data = {
                "code": code,
                "email": user.primary_email,
                "password": password,
                "redirect_path": redirect_path,
            }
            email_status = en.send_email(
                user.primary_email, "Partment - Welcome", code, "welcome", data
            )

            # Create an EmailLog entry
            expires_at = timezone.now() + timezone.timedelta(hours=4)

            email_type_obj = EmailType.objects.get(email_type="EMAIL_VERIFICATION")

            email_log, created = EmailLog.objects.get_or_create(
                user_email=user.primary_email,
                defaults={
                    "status": email_status,
                    "unique_code": code,
                    "email_type": email_type_obj,
                    "expires_at": expires_at,
                    "remarks": "Email verification code sent successfully",
                },
            )

            # Update existing record if it already exists
            if not created:
                email_log.status = email_status
                email_log.unique_code = code
                email_log.email_type = email_type_obj
                email_log.expires_at = expires_at
                email_log.remarks = "Email verification code sent successfully"
                email_log.save()
            return email_status, "success"
        except Exception as e:
            return None, str(e) 