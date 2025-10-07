from django.urls import path

from .views import ExternalSystemView, GenericWebhookIngressView

urlpatterns = [
    path(
        "create-external-system/",
        ExternalSystemView.as_view({"post": "register_pms_system"}),
        name="create-external-system",
    ),
    path(
        "ingress/<str:adapter_name>/",
        GenericWebhookIngressView.as_view({"post": "webhook_ingress"}),
        name="webhook-ingress",
    ),

]
