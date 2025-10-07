from celery import shared_task,current_app
import pandas as pd
import datetime

@shared_task
def hit_api_at_midnight():
    try:
        from apps.booking_engine.utils.hostfully import Utils
        from apps.booking_engine.services import PropertyService
        properties = PropertyService.get_properties(for_date=datetime.date.today())
        Utils.save_property(properties)
    except Exception as e:
        from django.conf import settings
        from django.core.mail import EmailMultiAlternatives
        from django.template.loader import get_template
        from apps.rental.models import ErrorLogNotifier
        emails = list(
                ErrorLogNotifier.objects.filter(is_active=True)
                .exclude(email_address__isnull=True)
                .exclude(email_address__exact='')
                .values_list('email_address', flat=True)
            )
        to = emails
        html_template = get_template('email_templates/celery_schedule_failed.html')
        text_template = get_template('email_templates/booking_req.txt')
        subject = "Schedular failed"
        from_email = 'Partment <' + str(settings.DEFAULT_FROM_EMAIL) + ">"
        context = {
            'task_name': "Save Hostfully data in database",
            'time':datetime.date.today(),
            'error_message':e,
            
        }
        text_content = text_template.render(context)
        html_content = html_template.render(context)

        msg = EmailMultiAlternatives(subject, text_content, from_email, to)
        msg.attach_alternative(html_content, "text/html")
        msg.send()



