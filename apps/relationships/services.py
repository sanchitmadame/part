"""
Relationship Services - Centralized business logic for relationship operations
"""
import logging
import random
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError

from .models import RelationshipApp, RelationshipRole
from apps.users.notification import EmailNotification
from apps.accounts.models import User
from apps.accounts.helpers.account_helper import save_authentication_method
from apps.users.models import AccountType
from apps.properties.models import PropertyPurchaseLead

logger = logging.getLogger(__name__)


class RelationshipService:
    """Centralized service for relationship operations"""
    
    @staticmethod
    def send_invitation_email(relationship):
        """Send invitation email - DRY method"""
        try:
            email_service = EmailNotification()
            return email_service.send_email(
                email_id=relationship.email_address,
                email_subject=f"Family Member Invitation - Welcome {relationship.name}!",
                code=str(relationship.relationship_id),
                email_type='family member accept invitation',
                data={
                    'name': relationship.name,
                    'relationship': relationship.relationship,
                    'personal_message': relationship.personal_message,
                    'new_user': True,
                    'co_owner': str(relationship.relationship_id)
                }
            )
        except Exception as e:
            logger.error(f"Failed to send invitation email: {str(e)}")
            return False
    
    @staticmethod
    def authenticate_user(email, password):
        """Authenticate user with email/password - DRY method"""
        try:
            user = User.objects.get(primary_email=email)
            if user.check_password(password):
                return user
            return None
        except User.DoesNotExist:
            return None
    
    @staticmethod
    def update_relationship_role(relationship_id, role):
        """Update relationship role by relationship_id - DRY method"""
        # First get the relationship
        relationship = RelationshipApp.objects.get(relationship_id=relationship_id)
        
        # Get the relationship role (always get the latest if multiple exist)
        try:
            relationship_role = RelationshipRole.objects.filter(relationship=relationship).latest('updated_at')
        except RelationshipRole.DoesNotExist:
            raise RelationshipRole.DoesNotExist("No role found for this relationship")
        
        relationship_role.role = role
        relationship_role.save()
        
        logger.info(f"Role updated for relationship {relationship_id}: {role}")
        return relationship_role
    
    @staticmethod
    def get_user_properties(user_id):
        """Get properties for user - DRY method"""
        try:
            # Get the main user's properties through PropertyPurchaseLead
            main_user_properties = PropertyPurchaseLead.objects.filter(
                user__user_id=user_id
            ).select_related('property_id', 'property_id__city_id')
            
            properties_data = []
            for lead in main_user_properties:
                property_obj = lead.property_id
                properties_data.append({
                    'property_id': str(property_obj.id),
                    'property_name': property_obj.title,
                    'location': f"{property_obj.city_id.city_name if property_obj.city_id else 'N/A'}"
                })
            
            return properties_data
        except Exception as e:
            logger.error(f"Error getting user properties: {str(e)}")
            return []
    
    @staticmethod
    def register_family_member(relationship_id, password):
        """Register a new family member user"""
        try:
            relationship = RelationshipApp.objects.get(relationship_id=relationship_id)
            
            if User.objects.filter(primary_email=relationship.email_address).exists():
                raise ValidationError("User already exists")
            
            # Create user
            user = User.objects.create(
                primary_email=relationship.email_address,
                primary_phone=f"00000{random.randint(10000, 99999)}",
                is_active=True,
                email_verified=True
            )
            
            # Set password and account type
            save_authentication_method(user.user_id, make_password(password), "PASSWORD")
            
            try:
                account_type = AccountType.objects.get(user_type=3)
                user.user_account_type_id = account_type
                user.save()
            except AccountType.DoesNotExist:
                pass
            
            # Note: Roles should be assigned separately via the role assignment API
            # No default role is created during registration
            
            return user
            
        except RelationshipApp.DoesNotExist:
            raise ValidationError("Invalid relationship_id")
    
    @staticmethod
    def check_family_member_permission(family_member_email, required_permission):
        """Check if family member has required booking permission - DRY method"""
        try:
            # Get relationship for family member
            relationship = RelationshipApp.objects.filter(email_address=family_member_email).first()
            if not relationship:
                return False, None, "Family member relationship not found"
            
            # Get relationship role
            relationship_role = relationship.roles.order_by('-updated_at').first()
            if not relationship_role:
                return False, None, "No role assigned to family member"
            
            # Check permission matrix
            booking_permissions = {
                'VIEW_ALL_BOOKING': ['VIEW_ALL_BOOKING'],
                'BOOK_WITH_APPROVAL': ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL'],
                'BOOK_WITHOUT_APPROVAL': ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']
            }
            
            role = relationship_role.role
            allowed_permissions = booking_permissions.get(role, [])
            has_permission = required_permission in allowed_permissions
            
            return has_permission, relationship_role, f"Role '{role}' {'has' if has_permission else 'does not have'} '{required_permission}' permission"
            
        except Exception as e:
            logger.error(f"Error checking booking permission: {str(e)}")
            return False, None, f"Permission check failed: {str(e)}"
    
    @staticmethod
    def get_family_member_dashboard(email, password):
        """Get dashboard data for family member using FamilyPermissionService"""
        from apps.permissions.services.relationship_service import FamilyPermissionService
        return FamilyPermissionService.get_dashboard_data(email, password)
    
    @staticmethod
    def get_family_member_bookings(email, password, property_id=None, status_filter=None):
        """Get bookings for family member with optional filters"""
        from apps.permissions.services.relationship_service import FamilyPermissionService
        
        # Get relationship and check role
        relationship = RelationshipApp.objects.filter(email_address=email).first()
        if not relationship:
            raise ValidationError("Family member relationship not found")
        
        relationship_role = relationship.roles.order_by('-updated_at').first()
        if not relationship_role:
            raise ValidationError("No role assigned to family member")
        
        # Check if role can view bookings
        roles_that_can_view_bookings = ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']
        if relationship_role.role not in roles_that_can_view_bookings:
            raise ValidationError(f"Access denied: Role '{relationship_role.role}' cannot view bookings")
        
        # Get bookings
        bookings_data = FamilyPermissionService.get_main_user_bookings(
            relationship_role.user_id, 
            relationship_role.role, 
            email
        )
        
        # Apply filters
        filters_applied = {}
        if property_id:
            bookings_data = [b for b in bookings_data if b['property_id'] == property_id]
            filters_applied['property_id'] = property_id
        
        if status_filter:
            bookings_data = [b for b in bookings_data if status_filter.lower() in b['booking_status'].lower()]
            filters_applied['status'] = status_filter
        
        return {
            'family_member_email': email,
            'main_user_id': str(relationship_role.user_id),
            'role': relationship_role.role,
            'bookings': bookings_data,
            'total_bookings': len(bookings_data),
            'filters_applied': filters_applied
        }

