"""
Family member permission management URLs.
"""

from django.urls import path
from apps.accounts.views.family_permission_views import (
    FamilyMemberCreateView,
    FamilyMemberListView,
    FamilyMemberDetailView,
    FamilyMemberSuspendView,
    RoleGroupListView,
    RoleGroupDetailView,
    FamilyPermissionCheckView
)

urlpatterns = [
    # Family member management
    path('family-members/', FamilyMemberListView.as_view(), name='family-member-list'),
    path('family-members/create/', FamilyMemberCreateView.as_view(), name='family-member-create'),
    path('family-members/<uuid:user_id>/', FamilyMemberDetailView.as_view(), name='family-member-detail'),
    path('family-members/<uuid:user_id>/suspend/', FamilyMemberSuspendView.as_view(), name='family-member-suspend'),
    
    # Role group management
    path('role-groups/', RoleGroupListView.as_view(), name='role-group-list'),
    path('role-groups/<uuid:role_group_id>/', RoleGroupDetailView.as_view(), name='role-group-detail'),
    
    # Family permissions
    path('family-permissions/', FamilyPermissionCheckView.as_view(), name='family-permissions-check'),
]
