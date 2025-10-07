"""
Admin Permission Management Views.

These views provide REST API endpoints for managing admin users and their permissions.
"""

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.permissions.services.admin_service import AdminPermissionService
from apps.permissions.decorators import has_permission
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger

# Initialize common helpers
custom_response = CustomResponse()
custom_logger = CustomLogger()


class AdminUserCreateView(APIView):
    """Create new admin users with specific roles."""
    
    permission_classes = [IsAuthenticated]
    
    @has_permission('admin_management', 'create')
    def post(self, request):
        """
        Create a new admin user.
        
        Expected payload:
        {
            "email": "admin@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "admin_roles": ["User Manager", "Support Agent"],
            "phone_number": "+1234567890"
        }
        """
        try:
            data = request.data
            
            # Validate required fields
            required_fields = ['email', 'first_name', 'last_name', 'admin_roles']
            for field in required_fields:
                if not data.get(field):
                    return custom_response.error_response(
                        error_message=f"Field '{field}' is required"
                    )
            
            # Create admin user
            result = AdminPermissionService.create_admin_user(
                email=data['email'],
                first_name=data['first_name'],
                last_name=data['last_name'],
                admin_roles=data['admin_roles'],
                phone_number=data.get('phone_number'),
                created_by=request.user
            )
            
            return custom_response.success_response(
                data=result,
                message="Admin user created successfully"
            )
            
        except ValidationError as e:
            return custom_response.error_response(str(e), status_code=403)
        except Exception as e:
            custom_logger.log_error(e, request=request, service_name="AdminUserCreate")
            return custom_response.error_response(
                error_message="Failed to create admin user"
            )


class AdminUserListView(APIView):
    """List and search admin users."""
    
    permission_classes = [IsAuthenticated]
    
    @has_permission('admin_management', 'view')
    def get(self, request):
        """Get list of admin users with their permissions."""
        try:
            # Get all admin users
            admin_users = User.objects.filter(is_staff=True).order_by('-created_at')
            
            admin_list = []
            for admin_user in admin_users:
                admin_info = AdminPermissionService.get_admin_permissions(admin_user)
                admin_list.append(admin_info)
            
            return custom_response.success_response(
                data={
                    'admin_users': admin_list,
                    'total_count': len(admin_list)
                },
                message="Admin users retrieved successfully"
            )
            
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to retrieve admin users"
            )


class AdminUserDetailView(APIView):
    """Get, update, or suspend specific admin user."""
    
    permission_classes = [IsAuthenticated]
    
    @has_permission('admin_management', 'view')
    def get(self, request, user_id):
        """Get detailed admin user information."""
        try:
            admin_user = User.objects.get(user_id=user_id, is_staff=True)
            admin_info = AdminPermissionService.get_admin_permissions(admin_user)
            
            return custom_response.success_response(
                data=admin_info,
                message="Admin user details retrieved successfully"
            )
            
        except User.DoesNotExist:
            return custom_response.error_response(
                error_message="Admin user not found",
                status_code=404
            )
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to retrieve admin user details"
            )
    
    @has_permission('admin_management', 'edit')
    def put(self, request, user_id):
        """
        Update admin user roles.
        
        Expected payload:
        {
            "admin_roles": ["User Manager", "Property Manager"]
        }
        """
        try:
            admin_user = User.objects.get(user_id=user_id, is_staff=True)
            data = request.data
            
            if 'admin_roles' not in data:
                return custom_response.error_response(
                    error_message="Field 'admin_roles' is required"
                )
            
            result = AdminPermissionService.update_admin_status(
                user=admin_user,
                new_role_names=data['admin_roles'],
                updated_by=request.user
            )
            
            return custom_response.success_response(
                data=result,
                message="Admin roles updated successfully"
            )
            
        except User.DoesNotExist:
            return custom_response.error_response(
                error_message="Admin user not found",
                status_code=404
            )
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to update admin roles"
            )


class AdminUserSuspendView(APIView):
    """Suspend or reactivate admin users."""
    
    permission_classes = [IsAuthenticated]
    
    @has_permission('admin_management', 'suspend')
    def post(self, request, user_id):
        """Suspend or reactivate an admin user."""
        try:
            admin_user = User.objects.get(user_id=user_id, is_staff=True)
            
            result = AdminPermissionService.suspend_admin(
                user=admin_user,
                suspended_by=request.user
            )
            
            return custom_response.success_response(
                data=result,
                message=f"Admin user {'suspended' if result['status'] == 'suspended' else 'reactivated'} successfully"
            )
            
        except User.DoesNotExist:
            return custom_response.error_response(
                error_message="Admin user not found",
                status_code=404
            )
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to update admin user status"
            )


class AdminRolesListView(APIView):
    """Get available admin roles."""
    
    permission_classes = [IsAuthenticated]
    
    @has_permission('admin_management', 'view')
    def get(self, request):
        """Get list of available admin roles with their permissions."""
        try:
            roles = AdminPermissionService.get_available_admin_roles()
            
            return custom_response.success_response(
                data={'available_roles': roles},
                message="Available admin roles retrieved successfully"
            )
            
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to retrieve admin roles"
            )


class AdminPermissionCheckView(APIView):
    """Check admin permissions for the current user."""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get current user's admin permissions."""
        try:
            if not request.user.is_staff:
                return custom_response.error_response(
                    error_message="User is not an admin",
                    status_code=403
                )
            
            admin_info = AdminPermissionService.get_admin_permissions(request.user)
            
            return custom_response.success_response(
                data=admin_info,
                message="Admin permissions retrieved successfully"
            )
            
        except Exception as e:
            return custom_response.error_response(
                error_message="Failed to retrieve admin permissions"
            )
