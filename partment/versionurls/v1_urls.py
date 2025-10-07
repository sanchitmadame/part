from django.urls import include, path




# # Legacy v1 dashboard endpoints
v1_urlpatterns = [
    path("landlord/", include("apps.landlord.urls")),
    path("investor/", include("apps.investor.urls")),
    path("new_investor/", include("apps.new_investor.urls")),
    path("common_dashboard/", include("apps.common_dashboard.urls")),
    path("rental/", include("apps.rental.urls")),
]
