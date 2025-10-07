from django.urls import path
from apps.pms.apis.webhook import PmsWebhookView

urlpatterns = [
path('register/',
         PmsWebhookView.as_view({'post': 'register_webhook'}),
         name='pms-webhook-register'),
]


