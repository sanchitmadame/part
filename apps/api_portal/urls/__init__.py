from django.urls import include, path

urlpatterns = [
    path("security/", include("apps.api_portal.urls.security")),
    path("", include("apps.api_portal.urls.user_preferences")),
]

__all__ = ["urlpatterns"]
