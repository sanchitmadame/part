"""
Family Member Permission Service for managing co-owner and family member permissions.

This service handles:
1. Family member user creation with custom roles
2. Co-owner permission management
3. Role group creation and assignment
4. Permission inheritance from co-owners
"""

from typing import List, Dict, Optional
from django.db import transaction, models
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.models.user_role import UserRole
from apps.profiles.models import UserProfileDetail
from apps.reference.models import AccountRole, Persona
from apps.accounts.services.permission_service import PermissionService
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.users.mange_fernet import ManageFernet
from apps.users.notification import EmailNotification
from apps.users.models import EmailLog
import logging


class FamilyPermissionService:
    """Service for managing family member and co-owner permissions."""
    
    logger = CustomLogger()
    standard_logger = logging.getLogger(__name__)
    
    @staticmethod
    @transaction.atomic
    def create_family_member(email: str, first_name: str, last_name: str, co_owner: User, 
                           role_group_name: str, booking_permission: str = "with_approval") -> Dict:
        """Create a family member user with permissions."""
        try:
            # Get or create user
            family_user, new_user = FamilyPermissionService._get_or_create_user(
                email, first_name, last_name
            )
            
            # Create role and permissions
            role_group = FamilyPermissionService._create_role_group(
                co_owner, role_group_name, booking_permission
            )
            
            family_role = FamilyPermissionService._assign_family_role(
                family_user, co_owner, role_group
            )
            
            # Send invitation
            invitation_sent = FamilyPermissionService._send_invitation(family_user, co_owner, new_user)
            
            return {
                'user_id': str(family_user.user_id),
                'email': family_user.primary_email,
                'full_name': f"{first_name} {last_name}",
                'is_new_user': new_user,
                'invitation_sent': invitation_sent
            }
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            raise
    
    @staticmethod
    def _get_or_create_user(email: str, first_name: str, last_name: str) -> tuple:
        """Get existing user or create new one."""
        existing_user = User.objects.filter(email=email.lower()).first()
        if existing_user:
            return existing_user, False
        
        user = User.objects.create_user(email=email.lower(), is_active=True)
        UserProfileDetail.objects.create(
            user=user, first_name=first_name, last_name=last_name, is_verified=False
        )
        return user, True

    @staticmethod
    def _create_role_group(co_owner: User, role_name: str, booking_permission: str) -> AccountRole:
        """Create role group with booking permissions."""
        persona, _ = Persona.objects.get_or_create(
            display_name="Co-Owner", defaults={'description': 'Family member access', 'is_active': True}
        )
        
        permissions = [{
            'name': 'property_booking_create',
            'description': f'Booking {"with" if booking_permission == "with_approval" else "without"} approval',
            'actions': ['book_with_approval'] if booking_permission == "with_approval" else ['book_without_approval']
        }]
        
        role_group, _ = AccountRole.objects.get_or_create(
            display_name=f"Family - {role_name} ({co_owner.primary_email})",
            persona=persona,
            defaults={
                'description': f"Family member role: {role_name}",
                'is_active': True,
                'metadata': {
                    'role_type': 'family_member',
                    'co_owner_id': str(co_owner.user_id),
                    'custom_permissions': permissions
                }
            }
        )
        return role_group
    
    @staticmethod
    def _assign_family_role(family_user: User, co_owner: User, role_group: AccountRole) -> UserRole:
        """Assign family member role to user."""
        existing_role = UserRole.objects.filter(
            user=family_user, profile=role_group, status="ACTIVE"
        ).first()
        
        if existing_role:
            return existing_role
        
        return UserRole.objects.create(
            user=family_user,
            profile=role_group,
            status="ACTIVE",
            metadata={
                'role_type': 'family_member',
                'co_owner_id': str(co_owner.user_id),
                'invite_status': False
            }
        )
    
    @staticmethod
    def _send_invitation(family_user: User, co_owner: User, new_user: bool) -> bool:
        """Send invitation email to family member."""
        try:
            mf = ManageFernet()
            code = mf.encrypt(family_user.user_id, family_user.primary_email).decode('utf-8')
            
            profile = UserProfileDetail.objects.get(user=family_user)
            email_data = {
                'username': profile.first_name,
                'code': code,
                'new_user': new_user,
                'co_owner': co_owner.primary_email
            }
            
            en = EmailNotification()
            email_status = en.send_email(
                family_user.primary_email,
                'Partment - Accept Invitation',
                code,
                'family member accept invitation',
                email_data
            )
            
            EmailLog.objects.get_or_create(
                sent_to=family_user,
                email_sent_status=email_status,
                unique_code=code,
                email_type="family_invitation",
                expires_at=timezone.now() + timezone.timedelta(hours=4)
            )
            
            return email_status
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            return False
    
    @staticmethod
    def get_family_members(co_owner: User) -> List[Dict]:
        """Get all family members for a co-owner."""
        try:
            family_roles = UserRole.objects.filter(
                status="ACTIVE",
                metadata__role_type="family_member",
                metadata__co_owner_id=str(co_owner.user_id)
            ).select_related('user')
            
            members = []
            for role in family_roles:
                try:
                    profile = UserProfileDetail.objects.get(user=role.user)
                    members.append({
                        'user_id': str(role.user.user_id),
                        'email': role.user.primary_email,
                        'first_name': profile.first_name,
                        'last_name': profile.last_name,
                        'is_active': role.user.is_active
                    })
                except UserProfileDetail.DoesNotExist:
                    continue
            return members
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            return []
    

    

    
    @staticmethod
    @transaction.atomic
    def create_family_booking(family_user: User, relationship_id: str, start_date: str, 
                            end_date: str, property_id: str = None, user_role: str = None) -> Dict:
        """Create a booking request for a family member."""
        try:
            from apps.relationships.models import RelationshipApp, RelationshipRole, FamilyMemberBooking
            from apps.properties.models import PropertyPurchaseLead
            from datetime import datetime
            
            # Get and validate relationship
            relationship = RelationshipApp.objects.get(relationship_id=relationship_id)
            if not (relationship.email_address == family_user.primary_email or 
                   RelationshipRole.objects.filter(relationship=relationship, user_id=family_user.user_id).exists()):
                raise ValidationError("You don't have permission to book for this relationship")
            
            # Get relationship role and main user
            relationship_role = RelationshipRole.objects.filter(relationship=relationship).first()
            if not relationship_role:
                raise ValidationError("No relationship role found")
            
            main_user = User.objects.get(user_id=relationship_role.user_id)
            
            # Get property if not provided
            if not property_id:
                main_user_property = PropertyPurchaseLead.objects.filter(user__user_id=relationship_role.user_id).first()
                if not main_user_property:
                    raise ValidationError("No properties found for main user")
                property_id = str(main_user_property.property_id)
            
            # Check approval requirement using passed role or relationship role
            actual_role = user_role or relationship_role.role
            requires_approval = actual_role != 'BOOK_WITHOUT_APPROVAL'
            
            # Validate dates
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            if start_dt >= end_dt:
                raise ValidationError("End date must be after start date")
            if start_dt < datetime.now().date():
                raise ValidationError("Start date cannot be in the past")
            
            # Create booking
            booking = FamilyMemberBooking.objects.create(
                family_member=family_user,
                main_user=main_user,
                relationship=relationship,
                property_id=property_id,
                start_date=start_dt,
                end_date=end_dt,
                requires_approval=requires_approval,
                booking_status='PENDING_APPROVAL' if requires_approval else 'CONFIRMED'
            )
            
            # Send approval notification if needed
            if requires_approval:
                FamilyPermissionService._notify_approval_required(booking, family_user)
            
            return {
                'booking_id': str(booking.booking_id),
                'status': 'success',
                'booking_status': booking.booking_status,
                'property_id': property_id,
                'start_date': start_date,
                'end_date': end_date,
                'requires_approval': requires_approval,
                'created_at': booking.created_at.isoformat(),
                'message': f"Booking {'request submitted for approval' if requires_approval else 'confirmed successfully'}"
            }
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            raise
    
    @staticmethod
    def _notify_approval_required(booking, family_user: User):
        """Send booking approval notification to main user."""
        try:
            # Get family member name from profile or fallback to email
            family_name = family_user.primary_email
            try:
                profile = UserProfileDetail.objects.get(user=family_user)
                family_name = profile.first_name or family_user.primary_email
            except UserProfileDetail.DoesNotExist:
                pass
            
            email_data = {
                'family_member_name': family_name,
                'property_id': booking.property_id,
                'start_date': booking.start_date.strftime('%Y-%m-%d'),
                'end_date': booking.end_date.strftime('%Y-%m-%d'),
                'booking_id': str(booking.booking_id)
            }
            
            EmailNotification().send_email(
                booking.main_user.primary_email,
                'Family Member Booking Approval Required',
                str(booking.booking_id),
                'family member booking request',
                email_data
            )
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
    
    @staticmethod
    def get_family_bookings(family_user: User, status_filter: str = None) -> List[Dict]:
        """Get all bookings for a family member."""
        try:
            from apps.relationships.models import FamilyMemberBooking
            
            bookings_query = FamilyMemberBooking.objects.filter(family_member=family_user)
            if status_filter:
                bookings_query = bookings_query.filter(booking_status__iexact=status_filter)
            
            return [{
                'booking_id': str(booking.booking_id),
                'property_id': booking.property_id,
                'start_date': booking.start_date.strftime('%Y-%m-%d'),
                'end_date': booking.end_date.strftime('%Y-%m-%d'),
                'booking_status': booking.booking_status,
                'requires_approval': booking.requires_approval,
                'created_at': booking.created_at.isoformat()
            } for booking in bookings_query]
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            return []
    
    @staticmethod
    def get_main_user_bookings(main_user_id: str, family_member_role: str = None, family_member_email: str = None) -> List[Dict]:
        """Get main user's bookings from bookingapp_booking table with role-based filtering - DRY method for dashboard integration."""
        try:
            from apps.booking.booking_model import Booking
            from apps.accounts.models import User
            
            # Get the main user object
            main_user = User.objects.get(user_id=main_user_id)
            FamilyPermissionService.standard_logger.info(f"Getting bookings for main user: {main_user.primary_email} (ID: {main_user_id}) with role: {family_member_role}")
            
            # Base query: Get bookings where the main user is the property owner
            bookings_queryset = Booking.objects.filter(
                user=main_user  # Main user is the property owner
            ).exclude(
                booking_status__in=[0, 3, 4, 5]  # Exclude rejected, cancelled
            ).select_related('property_id').order_by('-created_date')
            
            # Apply role-based filtering
            if family_member_role == 'VIEW_ALL_BOOKING':
                # VIEW_ALL_BOOKING: Can see ALL main user's bookings
                FamilyPermissionService.standard_logger.info("VIEW_ALL_BOOKING role: Showing all main user bookings")
                pass  # No additional filtering needed
                
            elif family_member_role == 'BOOK_WITH_APPROVAL':
                # BOOK_WITH_APPROVAL: Can see bookings that need approval OR bookings they created
                family_member_user = None
                if family_member_email:
                    family_member_user = User.objects.filter(primary_email=family_member_email).first()
                
                if family_member_user:
                    # Show bookings with pending approval status OR bookings created by this family member
                    bookings_queryset = bookings_queryset.filter(
                        models.Q(booking_status=1) |  # Pending approval
                        models.Q(family_member=family_member_user)  # Created by this family member
                    )
                    FamilyPermissionService.standard_logger.info("BOOK_WITH_APPROVAL role: Filtering for pending approval or family member's bookings")
                else:
                    # If family member not found, show only pending approval bookings
                    bookings_queryset = bookings_queryset.filter(booking_status=1)
                    FamilyPermissionService.standard_logger.info("BOOK_WITH_APPROVAL role: Showing only pending approval bookings")
                    
            elif family_member_role == 'BOOK_WITHOUT_APPROVAL':
                # BOOK_WITHOUT_APPROVAL: Can see only bookings they created
                family_member_user = None
                if family_member_email:
                    family_member_user = User.objects.filter(primary_email=family_member_email).first()
                
                if family_member_user:
                    bookings_queryset = bookings_queryset.filter(family_member=family_member_user)
                    FamilyPermissionService.standard_logger.info("BOOK_WITHOUT_APPROVAL role: Showing only family member's own bookings")
                else:
                    # If family member not found, show no bookings
                    bookings_queryset = bookings_queryset.none()
                    FamilyPermissionService.standard_logger.info("BOOK_WITHOUT_APPROVAL role: Family member not found, showing no bookings")
            
            booking_count = bookings_queryset.count()
            FamilyPermissionService.standard_logger.info(f"After role filtering: {booking_count} bookings for family member with role {family_member_role}")
            
            if booking_count == 0:
                FamilyPermissionService.standard_logger.warning(f"No bookings found for family member with role {family_member_role}")
                return []
            
            # Convert queryset to list to avoid multiple evaluations
            bookings_list = list(bookings_queryset)
            FamilyPermissionService.standard_logger.info(f"Converting {len(bookings_list)} bookings to formatted data")
            
            return FamilyPermissionService._format_booking_data(bookings_list)
            
        except User.DoesNotExist:
            FamilyPermissionService.standard_logger.error(f"Main user not found: {main_user_id}")
            return []
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            FamilyPermissionService.standard_logger.error(f"Error getting main user bookings: {str(e)}")
            return []
    
    @staticmethod
    def _format_booking_data(bookings) -> List[Dict]:
        """Format booking data consistently - DRY method."""
        bookings_data = []
        FamilyPermissionService.standard_logger.info(f"Formatting {len(list(bookings))} bookings")
        
        for booking in bookings:
            try:
                booking_data = {
                    'booking_id': str(booking.id),
                    'property_id': str(booking.property_id.id) if booking.property_id else 'N/A',
                    'property_name': booking.property_id.title if booking.property_id else 'N/A',
                    'start_date': booking.start_date.strftime('%Y-%m-%d'),
                    'end_date': booking.end_date.strftime('%Y-%m-%d'),
                    'star_nights': booking.star_nights or 0,
                    'booking_status': booking.get_booking_status_display() if hasattr(booking, 'get_booking_status_display') else str(booking.booking_status),
                    'booking_number': booking.booking_number or 'N/A',
                    'lock_code': booking.lock_code or 'N/A',
                    'created_at': booking.created_date.strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Add family member info if booking was made by family member
                if booking.family_member_id:
                    try:
                        from apps.accounts.models import User
                        family_member = User.objects.get(user_id=booking.family_member_id)
                        booking_data['family_member'] = {
                            'user_id': str(family_member.user_id),
                            'email': family_member.primary_email
                        }
                    except:
                        booking_data['family_member'] = {
                            'user_id': str(booking.family_member_id),
                            'email': 'Unknown'
                        }
                else:
                    booking_data['family_member'] = None
                
                bookings_data.append(booking_data)
                
            except Exception as e:
                FamilyPermissionService.standard_logger.error(f"Error formatting booking {booking.id}: {str(e)}")
                continue
        
        FamilyPermissionService.standard_logger.info(f"Successfully formatted {len(bookings_data)} bookings")
        return bookings_data
    
    @staticmethod
    def check_booking_permission(family_member_email: str, required_permission: str) -> tuple:
        """Check family member booking permissions - DRY method."""
        try:
            from apps.relationships.models import RelationshipApp, RelationshipRole
            
            relationship = RelationshipApp.objects.filter(email_address=family_member_email).first()
            if not relationship:
                return False, None, "Family member relationship not found"
            
            relationship_role = relationship.roles.first()
            if not relationship_role:
                return False, None, "No role assigned to family member"
            
            # Permission mapping - DRY approach
            # Each role includes all permissions it can perform
            booking_permissions = {
                'VIEW_ALL_BOOKING': ['VIEW_ALL_BOOKING'],
                'BOOK_WITH_APPROVAL': ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL'],
                'BOOK_WITHOUT_APPROVAL': ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']
            }
            
            role = relationship_role.role
            allowed_permissions = booking_permissions.get(role, [])
            has_permission = required_permission in allowed_permissions
            
            FamilyPermissionService.standard_logger.info(f"Permission check: Role '{role}' requesting '{required_permission}' - Result: {has_permission}")
            FamilyPermissionService.standard_logger.info(f"Role '{role}' has permissions: {allowed_permissions}")
            
            return has_permission, relationship_role, f"Role '{role}' {'has' if has_permission else 'does not have'} '{required_permission}' permission"
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            FamilyPermissionService.standard_logger.error(f"Permission check error: {str(e)}")
            return False, None, f"Permission check failed: {str(e)}"
    
    @staticmethod
    def get_dashboard_data(family_member_email: str, family_member_password: str) -> Dict:
        """Get complete dashboard data for family member - DRY integration method."""
        try:
            from apps.relationships.models import RelationshipApp, RelationshipRole
            from apps.properties.models import PropertyPurchaseLead
            from apps.accounts.models import User
            
            # Authenticate and get relationship
            family_user = User.objects.filter(primary_email=family_member_email).first()
            if not family_user or not family_user.check_password(family_member_password):
                return {'error': 'Invalid credentials'}
            
            relationship = RelationshipApp.objects.filter(email_address=family_member_email).first()
            if not relationship:
                return {'error': 'Family member relationship not found'}
            
            # Get the most recent role for this relationship
            relationship_role = relationship.roles.order_by('-updated_at').first()
            if not relationship_role:
                return {'error': 'No role assigned to family member'}
            
            main_user_id = str(relationship_role.user_id)
            FamilyPermissionService.standard_logger.info(f"Dashboard for family member {family_member_email}, main user: {main_user_id}")
            
            # Get properties
            properties_data = FamilyPermissionService._get_user_properties(relationship_role.user_id)
            
            # Check if family member can view bookings (any of the three roles can view)
            role = relationship_role.role
            roles_that_can_view_bookings = ['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']
            has_booking_permission = role in roles_that_can_view_bookings
            
            FamilyPermissionService.standard_logger.info(f"Role '{role}' can view bookings: {has_booking_permission}")
            
            dashboard_data = {
                'family_member_email': family_member_email,
                'main_user_id': main_user_id,
                'role': relationship_role.role,
                'properties': properties_data,
                'permissions': FamilyPermissionService._get_role_permissions(relationship_role.role),
                'bookings': [],
                'total_bookings': 0
            }
            
            if has_booking_permission:
                FamilyPermissionService.standard_logger.info(f"Family member has booking permission, fetching main user's bookings with role filtering")
                bookings_data = FamilyPermissionService.get_main_user_bookings(relationship_role.user_id, relationship_role.role, family_member_email)
                dashboard_data['bookings'] = bookings_data
                dashboard_data['total_bookings'] = len(bookings_data)
                FamilyPermissionService.standard_logger.info(f"Returning {len(bookings_data)} bookings for main user with role {relationship_role.role}")
            else:
                FamilyPermissionService.standard_logger.info(f"Family member does not have booking permission")
            
            return dashboard_data
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            FamilyPermissionService.standard_logger.error(f"Dashboard error: {str(e)}")
            return {'error': f'Dashboard loading failed: {str(e)}'}
    
    @staticmethod
    def _get_user_properties(user_id: str) -> List[Dict]:
        """Get user properties - DRY method."""
        try:
            from apps.properties.models import PropertyPurchaseLead
            
            properties = PropertyPurchaseLead.objects.filter(
                user__user_id=user_id
            ).select_related('property_id', 'property_id__city_id')
            
            return [{
                'property_id': str(lead.property_id.id),
                'property_name': lead.property_id.title,
                'location': f"{lead.property_id.city_id.city_name if lead.property_id.city_id else 'N/A'}"
            } for lead in properties]
            
        except Exception as e:
            FamilyPermissionService.logger.log_error(e, service_name="FamilyPermissionService")
            return []
    
    @staticmethod
    def _get_role_permissions(role: str) -> Dict:
        """Get permissions for role - DRY method."""
        permission_matrix = {
            'VIEW_ALL_BOOKING': {
                'can_view_bookings': True,
                'can_book_with_approval': False,
                'can_book_without_approval': False,
                'can_update_bookings': False
            },
            'BOOK_WITH_APPROVAL': {
                'can_view_bookings': True,
                'can_book_with_approval': True,
                'can_book_without_approval': False,
                'can_update_bookings': False
            },
            'BOOK_WITHOUT_APPROVAL': {
                'can_view_bookings': True,
                'can_book_with_approval': True,
                'can_book_without_approval': True,
                'can_update_bookings': False
            },
            'VIEW_ALL_BOOKING': {
                'can_view_bookings': True,
                'can_book_with_approval': False,
                'can_book_without_approval': False,
                'can_update_bookings': False
            }
        }
        return permission_matrix.get(role, {
            'can_view_bookings': False,
            'can_book_with_approval': False,
            'can_book_without_approval': False,
            'can_update_bookings': False
        })
