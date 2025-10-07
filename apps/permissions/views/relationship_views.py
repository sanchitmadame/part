"""
Family Member Permission Management Views.

These views provide REST API endpoints for managing family members and co-owner permissions.
"""

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.permissions.services.relationship_service import FamilyPermissionService
from apps.accounts.decorators import require_active_profile
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger


class FamilyMemberCreateView(APIView):
    """Create family member users with custom permissions."""
    
    permission_classes = [IsAuthenticated]
    logger = CustomLogger()
    
    @require_active_profile()
    def post(self, request):
        """
        Create a family member user.
        
        Expected payload:
        {
            "email": "family@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "phone_number": "+1234567890",
            "role_group_name": "Property Manager",
            "custom_permissions": [
                {
                    "name": "property_access",
                    "description": "Access to specific properties",
                    "actions": ["view", "book"]
                }
            ]
        }
        """
        try:
            data = request.data
            
            # Validate required fields
            required_fields = ['email', 'first_name', 'last_name', 'role_group_name']
            for field in required_fields:
                if not data.get(field):
                    return CustomResponse.error(f"Field '{field}' is required")
            
            # Create family member
            result = FamilyPermissionService.create_family_member(
                email=data['email'],
                first_name=data['first_name'],
                last_name=data['last_name'],
                co_owner=request.user,
                role_group_name=data['role_group_name'],
                custom_permissions=data.get('custom_permissions', []),
                phone_number=data.get('phone_number')
            )
            
            return CustomResponse.success(
                data=result,
                message="Family member created successfully"
            )
            
        except ValidationError as e:
            return CustomResponse.error(str(e))
        except Exception as e:
            self.logger.error(f"Failed to create family member: {str(e)}")
            return CustomResponse.error("Failed to create family member")


class FamilyMemberListView(APIView):
    """List family members for a co-owner."""
    
    permission_classes = [IsAuthenticated]
    
    @require_active_profile()
    def get(self, request):
        """Get list of family members for the current co-owner."""
        try:
            search = request.query_params.get('search')
            
            # Get family members
            family_members = FamilyPermissionService.get_family_members(request.user)
            
            # Apply search filter if provided
            if search:
                filtered_members = []
                for member in family_members:
                    if (search.lower() in member['email'].lower() or 
                        search.lower() in member['first_name'].lower() or 
                        search.lower() in member['last_name'].lower()):
                        filtered_members.append(member)
                family_members = filtered_members
            
            # Pagination
            items_per_page = 10
            paginator = PageNumberPagination()
            paginator.page_size = items_per_page
            
            # Manual pagination for list
            page = int(request.query_params.get('page', 1))
            start_idx = (page - 1) * items_per_page
            end_idx = start_idx + items_per_page
            paginated_members = family_members[start_idx:end_idx]
            
            return CustomResponse.success(
                data={
                    'family_members': paginated_members,
                    'total_count': len(family_members),
                    'page': page,
                    'page_size': items_per_page
                },
                message="Family members retrieved successfully"
            )
            
        except Exception:
            return CustomResponse.error("Failed to retrieve family members")


class FamilyMemberDetailView(APIView):
    """Get or suspend specific family member."""
    
    permission_classes = [IsAuthenticated]
    
    @require_active_profile()
    def get(self, request, user_id):
        """Get detailed family member information."""
        try:
            family_user = User.objects.get(user_id=user_id)
            family_info = FamilyPermissionService.get_family_permissions(family_user)
            
            # Verify co-owner relationship
            is_co_owner = any(
                co_owner['co_owner_id'] == str(request.user.user_id) 
                for co_owner in family_info.get('co_owners', [])
            )
            
            if not is_co_owner:
                return CustomResponse.error("Access denied", status_code=403)
            
            return CustomResponse.success(
                data=family_info,
                message="Family member details retrieved successfully"
            )
            
        except User.DoesNotExist:
            return CustomResponse.error("Family member not found", status_code=404)
        except Exception:
            return CustomResponse.error("Failed to retrieve family member details")


class FamilyMemberSuspendView(APIView):
    """Suspend or reactivate family members."""
    
    permission_classes = [IsAuthenticated]
    
    @require_active_profile()
    def post(self, request, user_id):
        """Suspend or reactivate a family member."""
        try:
            result = FamilyPermissionService.suspend_family_member(
                co_owner=request.user,
                family_user_id=user_id
            )
            
            return CustomResponse.success(
                data=result,
                message=f"Family member {'suspended' if result['status'] == 'suspended' else 'reactivated'} successfully"
            )
            
        except ValidationError as e:
            return CustomResponse.error(str(e), status_code=403)
        except Exception:
            return CustomResponse.error("Failed to update family member status")


class RoleGroupListView(APIView):
    """List and create role groups for family members."""
    
    permission_classes = [IsAuthenticated]
    
    @require_active_profile()
    def get(self, request):
        """Get list of role groups created by the current co-owner."""
        try:
            role_groups = FamilyPermissionService.get_role_groups(request.user)
            
            return CustomResponse.success(
                data={'role_groups': role_groups},
                message="Role groups retrieved successfully"
            )
            
        except Exception as e:
            return CustomResponse.error("Failed to retrieve role groups")
    
    @require_active_profile()
    def post(self, request):
        """
        Create a new role group.
        
        Expected payload:
        {
            "role_name": "Property Manager",
            "custom_permissions": [
                {
                    "name": "property_management",
                    "description": "Manage properties",
                    "actions": ["view", "edit"]
                }
            ]
        }
        """
        try:
            data = request.data
            
            if not data.get('role_name'):
                return CustomResponse.error("Field 'role_name' is required")
            
            # Create role group by creating a dummy family member entry
            # This will create the role group as a side effect
            role_group = FamilyPermissionService._create_role_group(
                co_owner=request.user,
                role_name=data['role_name'],
                custom_permissions=data.get('custom_permissions', [])
            )
            
            return CustomResponse.success(
                data={
                    'role_group_id': str(role_group.account_role_id),
                    'role_name': data['role_name'],
                    'display_name': role_group.display_name,
                    'custom_permissions': data.get('custom_permissions', [])
                },
                message="Role group created successfully"
            )
            
        except Exception:
            return CustomResponse.error("Failed to create role group")


class RoleGroupDetailView(APIView):
    """Get, update, or delete specific role group."""
    
    permission_classes = [IsAuthenticated]
    
    @require_active_profile()
    def put(self, request, role_group_id):
        """
        Update role group permissions.
        
        Expected payload:
        {
            "custom_permissions": [
                {
                    "name": "property_management",
                    "description": "Manage properties",
                    "actions": ["view", "edit", "delete"]
                }
            ]
        }
        """
        try:
            data = request.data
            
            if 'custom_permissions' not in data:
                return CustomResponse.error("Field 'custom_permissions' is required")
            
            result = FamilyPermissionService.update_role_group(
                co_owner=request.user,
                role_group_id=role_group_id,
                custom_permissions=data['custom_permissions']
            )
            
            return CustomResponse.success(
                data=result,
                message="Role group updated successfully"
            )
            
        except ValidationError as e:
            return CustomResponse.error(str(e), status_code=403)
        except Exception:
            return CustomResponse.error("Failed to update role group")


class FamilyPermissionCheckView(APIView):
    """Check family member permissions for the current user."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get current user's family member permissions."""
        try:
            family_info = FamilyPermissionService.get_family_permissions(request.user)
            
            if 'error' in family_info:
                return CustomResponse.error("No family member permissions found")
            
            return CustomResponse.success(
                data=family_info,
                message="Family permissions retrieved successfully"
            )
            
        except Exception:
            return CustomResponse.error("Failed to retrieve family permissions")
