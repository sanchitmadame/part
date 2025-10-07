"""
Admin views for staff operations including user management, role management, and impersonation.
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.custom_exception import CustomAPIException
from apps.accounts.services.admin_service import AdminService
from apps.accounts.permissions import IsStaffUser

# Initialize common helpers
custom_response = CustomResponse()
custom_logger = CustomLogger()


@swagger_auto_schema(
    method='get',
    operation_description="Get detailed user information for admin view",
    responses={
        200: openapi.Response(
            description="User details retrieved successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "user": {
                            "user_id": "123e4567-e89b-12d3-a456-426614174000",
                            "primary_email": "user@example.com",
                            "email_verified": True,
                            "primary_phone": "+1234567890",
                            "phone_verified": True,
                            "is_active": True,
                            "is_staff": False,
                            "is_2fa_globally_enabled": False,
                            "date_joined": "2023-01-01T00:00:00Z",
                            "last_login": "2023-12-01T10:00:00Z"
                        },
                        "roles": [],
                        "authentication_methods": [],
                        "recent_activity": []
                    }
                }
            }
        ),
        404: "User not found",
        403: "Staff access required"
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated, IsStaffUser])
def get_user_details(request, user_id):
    """Get detailed user information for admin view."""
    service = AdminService(request=request, user=request.user)
    result = service.get_user_details(user_id)
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='get',
    operation_description="List users with filtering and pagination",
    manual_parameters=[
        openapi.Parameter('page', openapi.IN_QUERY, description="Page number", type=openapi.TYPE_INTEGER, default=1),
        openapi.Parameter('page_size', openapi.IN_QUERY, description="Items per page", type=openapi.TYPE_INTEGER, default=20),
        openapi.Parameter('search', openapi.IN_QUERY, description="Search term for email/phone", type=openapi.TYPE_STRING),
        openapi.Parameter('is_active', openapi.IN_QUERY, description="Filter by active status", type=openapi.TYPE_BOOLEAN),
        openapi.Parameter('is_staff', openapi.IN_QUERY, description="Filter by staff status", type=openapi.TYPE_BOOLEAN),
    ],
    responses={
        200: openapi.Response(
            description="Users listed successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "users": [],
                        "pagination": {
                            "page": 1,
                            "page_size": 20,
                            "total_count": 0,
                            "total_pages": 0
                        }
                    }
                }
            }
        ),
        403: "Staff access required"
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated, IsStaffUser])
def list_users(request):
    """List users with filtering and pagination."""
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 20))
    search = request.GET.get('search')
    is_active = request.GET.get('is_active')
    is_staff = request.GET.get('is_staff')
    
    # Convert string booleans to actual booleans
    if is_active is not None:
        is_active = is_active.lower() == 'true'
    if is_staff is not None:
        is_staff = is_staff.lower() == 'true'
    
    service = AdminService(request=request, user=request.user)
    result = service.list_users(
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        is_staff=is_staff
    )
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='patch',
    operation_description="Update user status flags",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'is_active': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='New active status'),
            'is_staff': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='New staff status'),
        }
    ),
    responses={
        200: openapi.Response(
            description="User status updated successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "changes": {"is_active": True}
                    },
                    "message": "User status updated successfully"
                }
            }
        ),
        400: "Invalid request data",
        403: "Staff access required",
        404: "User not found"
    }
)
@api_view(['PATCH'])
@permission_classes([IsAuthenticated, IsStaffUser])
def update_user_status(request, user_id):
    """Update user status flags."""
    is_active = request.data.get('is_active')
    is_staff = request.data.get('is_staff')
    
    service = AdminService(request=request, user=request.user)
    result = service.update_user_status(
        user_id=user_id,
        is_active=is_active,
        is_staff=is_staff
    )
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='get',
    operation_description="Get list of available roles that can be assigned",
    responses={
        200: openapi.Response(
            description="Available roles retrieved successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "roles": [
                            {
                                "profile_id": "123e4567-e89b-12d3-a456-426614174000",
                                "profile_name": "Basic User",
                                "profile_type": "USER",
                                "description": "Basic user role",
                                "permissions": []
                            }
                        ]
                    }
                }
            }
        ),
        403: "Staff access required"
    }
)
@api_view(['GET'])
@permission_classes([IsAuthenticated, IsStaffUser])
def get_available_roles(request):
    """Get list of available roles that can be assigned."""
    service = AdminService(request=request, user=request.user)
    result = service.get_available_roles()
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='post',
    operation_description="Assign a role to a user",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['profile_id'],
        properties={
            'profile_id': openapi.Schema(type=openapi.TYPE_STRING, description='UUID of the account role/profile'),
            'metadata': openapi.Schema(type=openapi.TYPE_OBJECT, description='Optional metadata for the role assignment'),
        }
    ),
    responses={
        200: openapi.Response(
            description="Role assigned successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "role_id": "456e7890-e89b-12d3-a456-426614174000",
                        "profile_name": "Basic User"
                    },
                    "message": "Role assigned successfully"
                }
            }
        ),
        400: "Invalid request data or user already has this role",
        403: "Staff access required",
        404: "User or role not found"
    }
)
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsStaffUser])
def assign_user_role(request, user_id):
    """Assign a role to a user."""
    profile_id = request.data.get('profile_id')
    metadata = request.data.get('metadata', {})
    
    if not profile_id:
        return custom_response.error_response(
            error_message="profile_id is required",
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    service = AdminService(request=request, user=request.user)
    result = service.assign_user_role(
        user_id=user_id,
        profile_id=profile_id,
        metadata=metadata
    )
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='delete',
    operation_description="Revoke a role from a user",
    responses={
        200: openapi.Response(
            description="Role revoked successfully",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "role_id": "456e7890-e89b-12d3-a456-426614174000"
                    },
                    "message": "Role revoked successfully"
                }
            }
        ),
        403: "Staff access required or cannot revoke own admin role",
        404: "User or role not found"
    }
)
@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsStaffUser])
def revoke_user_role(request, user_id, role_id):
    """Revoke a role from a user."""
    service = AdminService(request=request, user=request.user)
    result = service.revoke_user_role(user_id=user_id, role_id=role_id)
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='post',
    operation_description="Start impersonating another user",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['target_user_id'],
        properties={
            'target_user_id': openapi.Schema(type=openapi.TYPE_STRING, description='UUID of the user to impersonate'),
        }
    ),
    responses={
        200: openapi.Response(
            description="Impersonation session started",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "session_id": "789e0123-e89b-12d3-a456-426614174000",
                        "target_user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "target_email": "user@example.com",
                        "started_at": "2023-12-01T10:00:00Z"
                    },
                    "message": "Impersonation session started"
                }
            }
        ),
        400: "Cannot impersonate staff users or yourself",
        403: "Staff access required",
        404: "User not found"
    }
)
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsStaffUser])
def start_impersonation(request):
    """Start impersonating another user."""
    target_user_id = request.data.get('target_user_id')
    
    if not target_user_id:
        return custom_response.error_response(
            error_message="target_user_id is required",
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    service = AdminService(request=request, user=request.user)
    result = service.start_impersonation(target_user_id=target_user_id)
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )


@swagger_auto_schema(
    method='post',
    operation_description="Stop an impersonation session",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['session_id'],
        properties={
            'session_id': openapi.Schema(type=openapi.TYPE_STRING, description='UUID of the impersonation session'),
        }
    ),
    responses={
        200: openapi.Response(
            description="Impersonation session ended",
            examples={
                "application/json": {
                    "success": True,
                    "data": {
                        "session_id": "789e0123-e89b-12d3-a456-426614174000",
                        "ended_at": "2023-12-01T11:00:00Z"
                    },
                    "message": "Impersonation session ended"
                }
            }
        ),
        403: "Staff access required or unauthorized to stop this session",
        404: "Session not found"
    }
)
@api_view(['POST'])
@permission_classes([IsAuthenticated, IsStaffUser])
def stop_impersonation(request):
    """Stop an impersonation session."""
    session_id = request.data.get('session_id')
    
    if not session_id:
        return custom_response.error_response(
            error_message="session_id is required",
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    service = AdminService(request=request, user=request.user)
    result = service.stop_impersonation(session_id=session_id)
    
    return custom_response.success_response(
        data=result.get('data'),
        message=result.get('message'),
        status_code=result.get('status_code', status.HTTP_200_OK)
    )
