from django.urls import path
from apps.profiles.views.family_member import (
    FamilyMemberListCreateView,
    FamilyMemberDetailView,
    FamilyMemberInviteView,
    FamilyMemberAcceptView,
    FamilyMemberInvitationsView,
    FamilyMemberRevokeView,
    RelationshipTypesView,
    FamilyMemberPermissionsView,
)

urlpatterns = [
    # Main family member CRUD operations
    path(
        "me/family-members/",
        FamilyMemberListCreateView.as_view(),
        name="family-members-list-create",
    ),
    path(
        "me/family-members/<uuid:family_member_id>/",
        FamilyMemberDetailView.as_view(),
        name="family-members-detail",
    ),
    
    # Family member invitation operations
    path(
        "me/family-members/invite/",
        FamilyMemberInviteView.as_view(),
        name="family-members-invite",
    ),
    path(
        "me/family-members/<uuid:family_member_id>/accept/",
        FamilyMemberAcceptView.as_view(),
        name="family-members-accept",
    ),
    path(
        "me/family-members/invitations/",
        FamilyMemberInvitationsView.as_view(),
        name="family-members-invitations",
    ),
    
    # Family member access control
    path(
        "me/family-members/<uuid:family_member_id>/revoke/",
        FamilyMemberRevokeView.as_view(),
        name="family-members-revoke",
    ),
    
    # Reference data endpoints
    path(
        "me/family-members/relationship-types/",
        RelationshipTypesView.as_view(),
        name="family-members-relationship-types",
    ),
    path(
        "me/family-members/permissions/",
        FamilyMemberPermissionsView.as_view(),
        name="family-members-permissions",
    ),
] 