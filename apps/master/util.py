import random

import requests
from django.conf import settings
from django.utils import timezone
from rest_framework import status

from apps.users.models import UserAuth, UserEmailChangeLog, ProfileTable
from apps.users.notification import EmailNotification


def is_unique_err_message(exc_msg):
    exc_msg = str(exc_msg).lower()
    return ('must' in exc_msg and 'unique' in exc_msg) or ('already exists' in exc_msg)


def format_serializer_errors(ser_errors):
    errors = []
    if isinstance(ser_errors, list):
        for i in ser_errors:
            for field, error in i.items():
                try:
                    errors.append(f'{field}: {error[0]}')
                except:
                    errors.append(f'{field}: {error}')

    elif isinstance(ser_errors, dict):
        for field, error in ser_errors.items():
            try:
                errors.append(f'{field}: {error[0]}')
            except:
                errors.append(f'{field}: {error}')
    return ', '.join(errors)


def success(self, msg):
    response = {
        "message": msg,
        "status": "success",
        "code": status.HTTP_200_OK
    }
    return response


def error(self, msg, errmsg=None):
    response = {
        "errmsg": str(errmsg),
        "message": str(msg),
        "status": "failed",
        "code": status.HTTP_400_BAD_REQUEST
    }
    return response


def otp_send(base, user):
    user_otp = random.randint(100000, 999999)
    now = timezone.now()
    # expire_at = now + timedelta(minutes = 10)
    expire_at = now + timedelta(hours=24)
    obj_user = UserAuth.objects.get(email=user)
    obj_user.otp = user_otp
    obj_user.otp_expire_at = expire_at
    obj_user.save()
    profileobj = ProfileTable.objects.get(user_auth=obj_user)

    # Send Email to user
    en = EmailNotification()
    detail = {'email': str(user), 'Otp': user_otp, 'username': profileobj.first_name}
    email_status = en.send_email(user, 'Otp-Verification', '', 'otp-verification', detail)
    return email_status


def otp_send_password(base, user):
    user_otp = random.randint(100000, 999999)
    now = timezone.now()
    # expire_at = now + timedelta(minutes = 10)
    expire_at = now + timedelta(hours=4)
    obj_user = UserAuth.objects.get(email=user)
    obj_user.otp = user_otp
    obj_user.otp_expire_at = expire_at
    obj_user.save()
    profileobj = ProfileTable.objects.get(user_auth=obj_user)

    # Send Email to user
    en = EmailNotification()
    detail = {'email': str(user), 'Otp': user_otp, 'username': profileobj.first_name}
    email_status = en.send_email(user, 'Otp-Verification password', '', 'otp-verification password', detail)
    return email_status


from datetime import timedelta  # Import timedelta from the datetime module


def otpsend(base, user):
    user_otp = random.randint(100000, 999999)
    now = timezone.now()
    expire_at = now + timedelta(minutes=10)
    UserEmailChangeLog.objects.filter(new_email=user).update(otp=user_otp, otp_expire_at=expire_at)
    en = EmailNotification()
    detail = {'email': str(user), 'Otp': user_otp}
    email_status = en.send_email(user, 'Otp-Verification', '', 'otp-verification', detail)
    return user_otp, email_status


def otp_send_sharetransfer(base, user):
    user_otp = random.randint(100000, 999999)
    now = timezone.now()
    expire_at = now + timedelta(days=2)
    obj_user = UserAuth.objects.get(email=user)
    profileobj = ProfileTable.objects.get(user_auth=obj_user)
    obj_user.otp = user_otp
    obj_user.otp_expire_at = expire_at
    obj_user.save()
    # Send Email to user
    en = EmailNotification()
    detail = {'email': str(user), 'Otp': user_otp, 'username': profileobj.first_name}

    email_status = en.send_email(user, 'Share transfer otp-verification', '', 'share transfer otp-verification', detail)
    return email_status


def send_acc_del_react_otp_email(record):
    """
    record: UserDeleteAndReactiveRequest
    request_type: str # ['0', '1']  '0' for Delete, '1' for Reactive
    returns: tuple(is_email_sent: bool, msg: str, record: UserDeleteAndReactiveRequest)
    """
    user = record.user
    otp = ''.join([random.choice('0123456789') for _ in range(6)])
    now = timezone.now()
    expire_at = now + timedelta(hours=4)

    en = EmailNotification()

    # need to create 2 templates for account-deletion-otp and account-creation-otp,
    # & need to add email-types in send_email of EmailNotification
    detail = {'email': user.email, 'Otp': otp}

    if record.request_type == '0':
        email_status = en.send_email(
            email_id=user.email, email_subject='Account Deletion Request', code='', data=detail,
            email_type='Account Delete OTP-Verification'
        )
    elif record.request_type == '1':
        email_status = en.send_email(
            email_id=user.email, email_subject='Account Re-activation Request', code='', data=detail,
            email_type='Account Reactivate OTP-Verification'
        )
    else:
        return False, 'Invalid request-type', record

    if email_status:
        record.otp = otp
        record.otp_expiry_date = expire_at
        record.requested_at = now
        record.is_email_sent = True
        record.save()
        return True, 'Email sent successfully.', record
    else:
        return False, 'Unable to send email.', record


def hubspot_contact_creation(record, creation_type):
    # 1: record: UserAuth
    # 2: record: WebsiteLead
    # 3: record: ContactUs
    try:
        # Save contact in HubSpot if the ACCESS_TOKEN is valid
        access_token = settings.HUBSPOT_ACCESS_TOKEN
        hubspot_endpoint = settings.HUBSPOTBASEURL + '/contacts/v1/contact'

        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        }

        if creation_type == 1:
            profile = record.profiletable
            phone = f'{profile.phone_number_country_code}{profile.phone_number}' if profile.phone_number_country_code else f'{profile.phone_number}'

            hubspot_data = {
                'properties': [
                    {'property': 'email', 'value': record.email},
                    {'property': 'firstname', 'value': profile.first_name},
                    {'property': 'lastname', 'value': profile.last_name},
                    {'property': 'phone', 'value': phone},
                    # Add additional properties as needed
                ],
            }

        elif creation_type in (2, 3):
            name_list = record.full_name.split()
            if len(name_list) >= 2:
                first_name, last_name = name_list[0], name_list[1]
            elif len(name_list) == 1:
                first_name, last_name = name_list[0], ''
            else:
                first_name, last_name = '', ''

            phone = ''

            hubspot_data = {
                'properties': [
                    {'property': 'email', 'value': record.email},
                    {'property': 'firstname', 'value': first_name},
                    {'property': 'lastname', 'value': last_name},
                    {'property': 'phone', 'value': phone},
                    # Add additional properties as needed
                ],
            }

        else:
            raise Exception('Invalid creation-type in hubspot-contact-creation.')

        hubspot_response = requests.post(hubspot_endpoint, headers=headers, json=hubspot_data)

        if hubspot_response.status_code in (200, 201):
            hubspot_response_json = hubspot_response.json()
            if 'vid' in hubspot_response_json:
                record.hubspot_vid = str(hubspot_response_json.get('vid', None))
                if creation_type in (2, 3):
                    record.is_synced_with_hubspot = True
                record.save()
            return hubspot_response, 'success'

        elif hubspot_response.status_code == 409:
            if creation_type in (2, 3):
                record.is_synced_with_hubspot = True
                record.save()
            return hubspot_response, 'success'
        else:
            return hubspot_response, hubspot_response.json().get('message', 'error')

    except Exception as e:
        return None, str(e)
