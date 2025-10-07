from django.urls import path
from apps.profiles.views.user_role_profile import ProfileDetailView, ProfileListView

urlpatterns = [
    path(
        "user-role-profiles/", ProfileListView.as_view(), name="user-role-profile-list"
    ),
    path(
        "user-role-profiles/<str:pk>/",
        ProfileDetailView.as_view(),
        name="user-role-profile-detail",
    ),
]
