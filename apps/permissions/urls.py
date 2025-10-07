"""
Main URLs for Permissions app.
"""

from django.urls import path, include

app_name = 'permissions'

urlpatterns = [
    path('admin/', include('apps.permissions.urls.admin_urls')),
    path('relationships/', include('apps.permissions.urls.relationship_urls')),
    # path('audit/', include('apps.permissions.urls.audit_urls')),  # Future feature
]
