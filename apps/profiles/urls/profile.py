from django.urls import path
from apps.profiles.views.profile_detail import ProfileDetailView

urlpatterns = [
    path("me/", ProfileDetailView.as_view(), name="profile-detail"),
]
