"""
Relationships Views Package

This package contains all the views for the relationships app, organized into:
- relationship_views.py: Basic relationship CRUD operations
- role_views.py: Role management and permissions
- familybooking_views.py: Family member booking operations
"""

# Import all views for easy access
from .relationship_views import (
    RelationshipAppCreateView,
    RelationshipAppListView,
    RelationshipAppUpdateView,
    RelationshipAppDeleteView,
    RelationshipInvitationView,
    FamilyMemberAcceptView,
    FamilyMemberRegisterView,
    FamilyMemberDashboardView
)

from .role_views import (
    RelationshipRoleListView,
    RelationshipRoleEditView,
    RelationshipRoleCreateView,
    RelationshipRoleDeleteView
)

from .familybooking_views import (
    FamilyMemberBookingsListView,
    FamilyMemberBookingCreateView,
    FamilyMemberBookingListView,
    FamilyMemberBookingDeleteView,
    FamilyMemberBookingDebugView
)

__all__ = [
    # Relationship views
    'RelationshipAppCreateView',
    'RelationshipAppListView', 
    'RelationshipAppUpdateView',
    'RelationshipAppDeleteView',
    'RelationshipInvitationView',
    'FamilyMemberAcceptView',
    'FamilyMemberRegisterView',
    'FamilyMemberDashboardView',
    
    # Role views
    'RelationshipRoleListView',
    'RelationshipRoleEditView',
    'RelationshipRoleCreateView',
    
    # Family booking views
    'FamilyMemberBookingsListView',
    'FamilyMemberBookingCreateView',
    'FamilyMemberBookingListView',
    'FamilyMemberBookingDeleteView',
    'FamilyMemberBookingDebugView'
]