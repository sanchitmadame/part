from django.urls import path

from .views import UserConsentListCreateView

urlpatterns = [
    path("me/", UserConsentListCreateView.as_view(), name="user-consent-list-create"),
]
