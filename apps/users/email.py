import random
from datetime import timedelta

from django.utils import timezone

from apps.users.notification import EmailNotification


def otp_send(base, user):
    user_otp = random.randint(100000, 999999)
    obj_otp = timezone.now()
    expire_time = obj_otp + timedelta(minutes=5)
    obj_notification = EmailNotification()
    details = {'email_address': str(user), 'Otp': user_otp}
    email_status = obj_notification.send_email(user, 'Otp-Verification', '', 'otp-verification', details)
    return email_status