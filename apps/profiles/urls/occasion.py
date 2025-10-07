from django.urls import path
from apps.profiles.views.occasion import (
    UserSpecialOccasionDetailView,
    UserSpecialOccasionListCreateView,
)

urlpatterns = [
    path(
        "me/occasions/",
        UserSpecialOccasionListCreateView.as_view(),
        name="occasion-list-create",
    ),
    path(
        "me/occasions/<uuid:occasion_id>/",
        UserSpecialOccasionDetailView.as_view(),
        name="occasion-detail",
    ),
]
