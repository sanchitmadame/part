"""
Admin permission management URLs.
"""

from django.urls import path
from apps.accounts.views.admin_permission_views import (
    AdminUserCreateView,
    AdminUserListView,
    AdminUserDetailView,
    AdminUserSuspendView,
    AdminRolesListView,
    AdminPermissionCheckView
)

urlpatterns = [
    # Admin user management
    path('admin-users/', AdminUserListView.as_view(), name='admin-user-list'),
    path('admin-users/create/', AdminUserCreateView.as_view(), name='admin-user-create'),
    path('admin-users/<uuid:user_id>/', AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('admin-users/<uuid:user_id>/suspend/', AdminUserSuspendView.as_view(), name='admin-user-suspend'),
    
    # Admin roles and permissions
    path('admin-roles/', AdminRolesListView.as_view(), name='admin-roles-list'),
    path('admin-permissions/', AdminPermissionCheckView.as_view(), name='admin-permissions-check'),
]
