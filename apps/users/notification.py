import socket

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template


class EmailNotification(object):

    def send_email(self, email_id, email_subject, code, email_type, data):
        """
        Sent Mail
        :param email_id:
        :param email_subject:
        :param code:
        :param email_type:
        :param data:
        :return status:
        """

        hostname = socket.gethostname()
        send_email_status = True
        email_list = [email_id]
        to = email_list

        url, text_template = '', None

        if email_type == 'reset password':  # forgot password
            html_template = get_template('email_templates/password-mail.html')
            text_template = get_template('email_templates/reset_password.txt')
            url = settings.SITE_URL + "/auth/reset_password/?code=" + code
        if email_type == 'user reset password':  # forgot password
            html_template = get_template('email_templates/password-mail.html')
            text_template = get_template('email_templates/reset_password.txt')
            url = settings.USER_URL + "/auth/set_password/?code=" + code
        elif email_type == 'admin reset password':  # admin reset password
            html_template = get_template('email_templates/admin_password_reset.html')
            text_template = get_template('email_templates/reset_password.txt')
            url = settings.ADMIN_URL + "/auth/set_password/?code=" + code
        elif email_type == 'admin user reset password':  # admin set password
            html_template = get_template('email_templates/password_reset.html')
            text_template = get_template('email_templates/reset_password.txt')
            url = settings.ADMIN_URL + "/auth/set_password/?code=" + code
        elif email_type == 'verification':  # email verify
            html_template = get_template('email_templates/verify-mail.html')
            text_template = get_template('email_templates/verify_email.txt')
            url = settings.SITE_URL + "/auth/verify_email/?code=" + code
        elif email_type == 'welcome':  # welcome page
            html_template = get_template('email_templates/welcome.html')
            text_template = get_template('email_templates/verify_email.txt')
            url = settings.USER_URL + "/auth/verify_email/?code=" + code

        elif email_type == 'family member accept invitation':
            html_template = get_template('email_templates/family_member_welcome.html')
            text_template = get_template('email_templates/verify_email.txt')
            new_user = data.get('new_user')
            if new_user == True:
                co_owner = data.get('co_owner')
                url = settings.USER_URL + "/auth/new_password/?code=" + code + "&co_owner=" + co_owner
            else:
                url = settings.USER_URL + "/"

        elif email_type == 'family member booking request':
            html_template = get_template('email_templates/family_member_booking_req.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = settings.USER_URL + "/"

        elif email_type == 'family member booking request approved':
            html_template = get_template('email_templates/family_member_booking_req_accept.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'family member booking request rejected':
            html_template = get_template('email_templates/family_member_booking_req_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""

        elif email_type == 'Booking request':
            html_template = get_template('email_templates/booking_req.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Booking request approved':
            html_template = get_template('email_templates/purchasereq_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Booking request reject':
            html_template = get_template('email_templates/holidaybooking_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Swap request':
            html_template = get_template('email_templates/swap_holidayreq.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Swap request admin':
            html_template = get_template('email_templates/swap_holidayreq_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Swap request approved':
            html_template = get_template('email_templates/swapbooking_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Swap request reject':
            html_template = get_template('email_templates/swapbooking_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Holiday Booking request':
            html_template = get_template('email_templates/holidaybooking_req.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Holiday Booking approved':
            html_template = get_template('email_templates/holidaybooking_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Holiday Booking reject':
            html_template = get_template('email_templates/holidaybooking_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Cancel request':
            html_template = get_template('email_templates/cancel_holidayreq.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Cancel request admin':
            html_template = get_template('email_templates/cancel_holidayreq_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Cancel request approved':
            html_template = get_template('email_templates/cancelbooking_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Cancel request reject':
            html_template = get_template('email_templates/cancelbooking_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'otp-verification':
            html_template = get_template('email_templates/otp.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'otp-verification password':
            html_template = get_template('email_templates/password_otp.html')
            url = ""
        elif email_type == 'share transfer otp-verification':
            html_template = get_template('email_templates/otp_sharetransfer.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'refferal-code':
            html_template = get_template('email_templates/admin_referral.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'refferal-code-user':
            html_template = get_template('email_templates/user_referral.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = settings.USER_URL + "/referral/" + code

        elif email_type == 'referee':
            html_template = get_template('email_templates/referee.html')
            text_template = get_template('email_templates/booking_req.txt')

        elif email_type == 'referral':
            html_template = get_template('email_templates/referral.html')
            text_template = get_template('email_templates/booking_req.txt')

        elif email_type == 'code regenration req':
            html_template = get_template('email_templates/code_regenaration_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'code regenration approved':
            html_template = get_template('email_templates/code_regenaration_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'code extension req':
            html_template = get_template('email_templates/extension_req.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'code extension approved':
            html_template = get_template('email_templates/extension_req_approved.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Assign Coupon':
            html_template = get_template('email_templates/assign_coupon.html')
            text_template = get_template('email_templates/assign_couopn.txt')
            url = ""
        elif email_type == 'Edit Booking':
            html_template = get_template('email_templates/edit_booking_req.html')
            text_template = get_template('email_templates/edit_booking.txt')
            url = ""
        elif email_type == 'Edit Booking Approved':
            html_template = get_template('email_templates/edit_booking_approved.html')
            text_template = get_template('email_templates/edit_booking.txt')
            url = ""
        elif email_type == 'Edit Booking Reject':
            html_template = get_template('email_templates/edit_booking_reject.html')
            text_template = get_template('email_templates/edit_booking.txt')
            url = ""
        elif email_type == 'New Generate Access Code':
            html_template = get_template('email_templates/new_generate_access_code.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Booking request admin':
            html_template = get_template('email_templates/booking_req_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Booking request approved admin':
            html_template = get_template('email_templates/purchasereq_approved_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Share Booking request reject':
            html_template = get_template('email_templates/share_booking_request_reject.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Holiday Booking request admin':
            html_template = get_template('email_templates/holidaybooking_req_admin.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
        elif email_type == 'Account Delete OTP-Verification':
            html_template = get_template('email_templates/user_acc_deletion.html')
        elif email_type == 'Account Reactivate OTP-Verification':
            html_template = get_template('email_templates/user_acc_reactivation.html')

        elif email_type == 'Rental Booking Confirmed':
            html_template = get_template('email_templates/booking_payment_confirmation.html')
            url = ""

        elif email_type == 'Rental Booking Failed':
            html_template = get_template('email_templates/booking_payment_failed.html')

        elif email_type == 'Stay User Account Creation':
            html_template = get_template('email_templates/stay_account_creation.html')
            url = settings.USER_URL + "/stays"

        elif email_type == 'Become Landlord':
            html_template = get_template('email_templates/become_landlord.html')
            url = ""

        else:
            html_template = None
            text_template = None

        if not html_template:
            raise Exception('Error: Invalid email_type.')

        subject = email_subject
        from_email = 'Partment <' + str(settings.DEFAULT_FROM_EMAIL) + ">"
        context = {
            'data': data,
            'url': url
        }
        text_content = text_template.render(context) if text_template else ''
        html_content = html_template.render(context)

        # Rich email message -  text and HTML
        msg = EmailMultiAlternatives(subject, text_content, from_email, to)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
        return True

    def send_emails(self, emails, email_subject, data_list):
        # to = emails
        for data in data_list:
            to = [data['email']]
            html_template = get_template('email_templates/property_resale.html')
            text_template = get_template('email_templates/booking_req.txt')
            url = ""
            subject = email_subject
            from_email = 'Partment <' + str(settings.DEFAULT_FROM_EMAIL) + ">"
            context = {
                'data': data,
                'url': url
            }
            text_content = text_template.render(context)
            html_content = html_template.render(context)

            msg = EmailMultiAlternatives(subject, text_content, from_email, to)
            msg.attach_alternative(html_content, "text/html")
            msg.send()