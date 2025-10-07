from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from apps.common.views import home
from partment.indexview import index


urlpatterns = [
    path("", home, name="home"),
    path("local_dev", index, name="local_dev"),
    path("admin/", admin.site.urls),
    path("api/", include("partment.appurls.urls_api")),
    path("api-auth/", include("partment.appurls.urls_auth")),
    path("docs/", include("partment.appurls.urls_docs")),
    path('api-auth/', include('drf_social_oauth2.urls',namespace='drf')),


    
]+static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
# Add static and media only
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

