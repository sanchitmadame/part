from django.urls import path

from .views import (
    AddressTypeListView,
    ConsentTypeListView,
    CountryListView,
    CurrencyListView,
    NotificationTypeListView,
    PersonaListView,
    ProfileListView,
    AccountRoleListView,
)

urlpatterns = [
    path("personas/", PersonaListView.as_view(), name="persona-list"),
    path("account-roles/", AccountRoleListView.as_view(), name="account-role-list"),
    path("profiles/", ProfileListView.as_view(), name="profile-list"),
    path("countries/", CountryListView.as_view(), name="country-list"),
    path("currencies/", CurrencyListView.as_view(), name="currency-list"),
    path("address-types/", AddressTypeListView.as_view(), name="addresstype-list"),
    path(
        "notification-types/",
        NotificationTypeListView.as_view(),
        name="notificationtype-list",
    ),
    path("consent-types/", ConsentTypeListView.as_view(), name="consenttype-list"),
]
