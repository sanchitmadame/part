from django.urls import path

# Import from the new organized views package
from .views import (
    # Relationship views
    RelationshipAppCreateView,
    RelationshipAppListView,
    RelationshipAppDeleteView,
    RelationshipAppUpdateView,
    RelationshipInvitationView,
    FamilyMemberAcceptView,
    FamilyMemberRegisterView,
    FamilyMemberDashboardView,
    
    # Role views
    RelationshipRoleCreateView,
    RelationshipRoleEditView,
    RelationshipRoleListView,
    RelationshipRoleDeleteView,
    
    # Family booking views
    FamilyMemberBookingCreateView,
    FamilyMemberBookingListView,
    FamilyMemberBookingDeleteView,
    FamilyMemberBookingDebugView,
    FamilyMemberBookingsListView
)

urlpatterns = [
    path("", RelationshipAppCreateView.as_view(), name="relationship-app-create"),
    path("list/", RelationshipAppListView.as_view(), name="relationship-app-list"),
    path("delete/<uuid:relationship_id>/", RelationshipAppDeleteView.as_view(), name="relationship-app-delete"),
    path("update/<uuid:relationship_id>/", RelationshipAppUpdateView.as_view(), name="relationship-app-update"),
    
    # Role management endpoints
    path("roles/", RelationshipRoleCreateView.as_view(), name="relationship-role-create"),
    path("roles/list/", RelationshipRoleListView.as_view(), name="relationship-role-list"),
    path("roles/edit/", RelationshipRoleEditView.as_view(), name="relationship-role-edit"),
    path("roles/delete/<uuid:relationship_id>/", RelationshipRoleDeleteView.as_view(), name="relationship-role-delete"),
    
    # Invitation management
    path("invite/<uuid:relationship_id>/", RelationshipInvitationView.as_view(), name="relationship-send-invitation"),
    
    # Family member acceptance
    path("register/", FamilyMemberRegisterView.as_view(), name="family-member-register"),
    path("dashboard/", FamilyMemberDashboardView.as_view(), name="family-member-dashboard"),
    
    # Family member booking management
    path("booking/create/", FamilyMemberBookingCreateView.as_view(), name="family-member-booking-create"),
    path("booking/list/", FamilyMemberBookingListView.as_view(), name="family-member-booking-list"),
    path("booking/delete/", FamilyMemberBookingDeleteView.as_view(), name="family-member-booking-delete"),
    path("booking/debug/", FamilyMemberBookingDebugView.as_view(), name="family-member-booking-debug"),
    path("bookings/", FamilyMemberBookingsListView.as_view(), name="family-member-bookings-list"),
]
