from django.urls import path
from apps.permissions.views.relationship_views import (
    FamilyMemberCreateView,
    FamilyMemberListView,
    FamilyMemberDetailView,
    FamilyMemberSuspendView,
    RoleGroupListView,
    RoleGroupDetailView,
    FamilyPermissionCheckView,
)

urlpatterns = [
    path("family-members/", FamilyMemberCreateView.as_view(), name="family-member-create"),
    path("family-members/list/", FamilyMemberListView.as_view(), name="family-member-list"),
    path("family-members/<uuid:id>/", FamilyMemberDetailView.as_view(), name="family-member-detail"),
    path("family-members/<uuid:id>/suspend/", FamilyMemberSuspendView.as_view(), name="family-member-suspend"),
    path("role-groups/", RoleGroupListView.as_view(), name="role-group-list-create"),
    path("role-groups/<uuid:id>/", RoleGroupDetailView.as_view(), name="role-group-detail"),
    path("permissions/check/", FamilyPermissionCheckView.as_view(), name="family-permission-check"),
]
