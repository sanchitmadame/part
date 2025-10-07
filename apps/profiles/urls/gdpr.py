from django.urls import path
from apps.profiles.views.gdpr import DataExportView, AccountDeletionView

urlpatterns = [
    path(
        "me/data-export/request/",
        DataExportView.as_view(),
        name="data-export-request",
    ),
    path(
        "me/delete/",
        AccountDeletionView.as_view(),
        name="account-deletion-request",
    ),
] 