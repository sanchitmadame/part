from django.urls import include, path
from ..versionurls.v1_urls import v1_urlpatterns
from ..versionurls.v2_urls import v2_urlpatterns
from ..versionurls.v3_urls import v3_urlpatterns



urlpatterns = [
    path("v1/", include((v1_urlpatterns, "v1"), namespace="v1")),
    path("v2/", include((v2_urlpatterns, "v2"), namespace="v2")),
    path("v3/", include((v3_urlpatterns, "v3"), namespace="v3")),
]
