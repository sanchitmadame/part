import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'partment.settings')

app = Celery('partment')

app.config_from_object('django.conf:settings', namespace='CELERY')

# EXPLICITLY import your task modules
app.autodiscover_tasks(['apps.booking_engine'])

