from django.urls import include, path


# Legacy v2 endpoints (unchanged internals)
v2_urlpatterns = [
    # Backwards compatibility: include all user endpoints directly for legacy v2 API
    path("", include("apps.users.urls")),
    path("master/", include("apps.master.urls")),
    path("properties/", include("apps.properties.urls")),
    path("booking/", include("apps.booking.urls")),
    path("users/", include("apps.users.urls")),
    path("referral/", include("apps.referral.urls")),
    path("billing/", include("apps.billing.urls")),
    path("common_api/", include("apps.common_api.urls")),
    path("forex/", include("apps.forex.urls")),
    path("payments/", include("apps.payments.urls")),
    path("emails/", include("apps.emails.urls")),
    path("swap_booking/", include("apps.swap_booking.urls")),
    path("marketplace/", include("apps.marketplace.urls")),
    path("destinations/", include("apps.destinations.urls")),
]