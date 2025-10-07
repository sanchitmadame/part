from django.urls import include, path
from ..versionurls.v1_urls import v1_urlpatterns
from ..versionurls.v2_urls import v2_urlpatterns


# New v3 API — include ALL legacy + new modules
v3_urlpatterns = [
    *v2_urlpatterns,
    *v1_urlpatterns,
    path(
        "accounts/",
        include(("apps.accounts.urls.main", "accounts"), namespace="accounts"),
    ),
    path(
        "pms/",
        include(("apps.pms.urls", "pms"), namespace="pms")
    ),
    path(
        "data_sync/",
        include(("apps.common_data_sync.urls", "common_data_sync"), namespace="common_data_sync")
    ),
    path("profiles/", include("apps.profiles.urls")),
    path("relationships/", include("apps.relationships.urls")),
    path("permissions/", include("apps.permissions.urls")),
    path(
        "relationships/",
        include(
            ("apps.relationships.urls", "relationships"), namespace="relationships"
        ),
    ),
    path(
        "consents/",
        include(("apps.consents.urls", "consents"), namespace="consents"),
    ),
    path(
        "admin/audit/",
        include(("apps.audit.urls", "audit"), namespace="audit"),
    ),
    path(
        "reference/",
        include(("apps.reference.urls", "reference"), namespace="reference"),
    ),
    path(
        "portal/",
        include(("apps.api_portal.urls", "api_portal"), namespace="api_portal"),
    ),
]