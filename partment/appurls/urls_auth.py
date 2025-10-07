from django.urls import include, path


urlpatterns = [
    path("auth/", include("rest_framework.urls")),
    # path("auth/", include("drf_social_oauth2.urls", namespace="drf")), # TODO: Uncomment this when we have social auth working
]
