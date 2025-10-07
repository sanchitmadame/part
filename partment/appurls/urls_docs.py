from django.urls import include, path
from django.conf import settings
from rest_framework import permissions

from drf_yasg.views import get_schema_view
from drf_yasg import openapi


if settings.DEBUG is False:
    URL = "https://devdevapi.partment.co/"
else:
    URL = ""

schema_view = get_schema_view(
    openapi.Info(
        title="Partment Platform API",
        default_version="",
        description="Partment Platform API",
        terms_of_service=None,
        contact=None,
        license=None,
    ),
    url=URL,
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]
