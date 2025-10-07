from django.urls import include, path

urlpatterns = [
    path("", include("apps.profiles.urls.profile")),
    path("", include("apps.profiles.urls.address")),
    path("", include("apps.profiles.urls.occasion")),
    path("", include("apps.profiles.urls.payment_method")),
    path("", include("apps.profiles.urls.user_verification")),
    # KYC document URLs must come before user_document to avoid conflicts
    path("", include("apps.profiles.urls.kyc_document")),
    path("", include("apps.profiles.urls.user_document")),
    path("", include("apps.profiles.urls.user_notification_preference")),
    path("", include("apps.profiles.urls.user_nominee")),
    path("", include("apps.profiles.urls.gdpr")),
    path("", include("apps.profiles.urls.family_member")),
]
