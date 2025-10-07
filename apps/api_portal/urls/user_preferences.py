from django.urls import path

from apps.api_portal.views.user_preferences import UserPreferencesView

urlpatterns = [
    # User Preferences API
    path("preferences/", UserPreferencesView.as_view(), name="user-preferences"),
]
