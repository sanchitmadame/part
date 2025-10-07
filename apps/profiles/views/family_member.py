"""
Views for family member management.
"""

import logging
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.authentication import CustomJWTAuthentication
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.profiles.models.family_member import UserFamilyMember
from apps.profiles.serializers.family_member import (
    UserFamilyMemberSerializer,
    FamilyMemberInviteSerializer,
    FamilyMemberAcceptSerializer,
    FamilyMemberUpdateSerializer,
    FamilyMemberSummarySerializer,
    RelationshipTypeSerializer,
    FamilyMemberPermissionSerializer,
)
from apps.profiles.services.family_member_service import (
    get_user_family_members,
    get_user_family_member,
    get_family_member_invitations,
    create_family_member_invitation,
    accept_family_member_invitation,
    decline_family_member_invitation,
    update_family_member,
    remove_family_member,
    revoke_family_member_access,
    get_available_relationship_types,
    get_family_member_permissions,
)
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent

# Initialize custom response and logger
custom_response = CustomResponse()
custom_logger = CustomLogger()

logger = logging.getLogger(__name__)


class FamilyMemberListCreateView(generics.ListCreateAPIView):
    """
    GET/POST /profiles/me/family-members/
    List family members or create family member invitations.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = FamilyMemberSummarySerializer

    @swagger_auto_schema(
        operation_summary="List user's family members",
        responses={200: FamilyMemberSummarySerializer(many=True)},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "count": len(response.data.get('data', [])) if hasattr(response, 'data') and isinstance(response.data, dict) and 'data' in response.data else 0
        }
    )
    def get(self, request, *args, **kwargs):
        """List all family members for the authenticated user."""
        try:
            logger.debug(f"FamilyMemberListCreateView: user {request.user.user_id} listing family members")
            
            # Get family members with optional status filter
            status_filter = request.query_params.get('status')
            family_members = get_user_family_members(request.user, status_filter)
            
            serializer = self.get_serializer(family_members, many=True)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family members retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberListCreateView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve family members",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_summary="Create a family member invitation",
        request_body=FamilyMemberInviteSerializer,
        responses={201: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.CREATE_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_email": request.data.get('family_member_email'),
            "relationship_type": request.data.get('relationship_type'),
            "permissions_count": len(request.data.get('permissions', []))
        }
    )
    def post(self, request, *args, **kwargs):
        """Create a family member invitation."""
        try:
            logger.debug(f"FamilyMemberListCreateView: user {request.user.user_id} creating family member invitation")
            
            # Validate invitation data
            serializer = FamilyMemberInviteSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            # Create invitation using service
            family_member, created = create_family_member_invitation(
                user=request.user,
                family_member_email=serializer.validated_data['family_member_email'],
                relationship_type=serializer.validated_data['relationship_type'],
                permissions=serializer.validated_data.get('permissions', []),
                context_entity_type=serializer.validated_data.get('context_entity_type'),
                context_entity_id=serializer.validated_data.get('context_entity_id'),
                expires_at=serializer.validated_data.get('expires_at'),
            )
            
            # Serialize response
            response_serializer = UserFamilyMemberSerializer(family_member)
            
            message = "Family member invitation created successfully" if created else "Family member invitation reactivated"
            
            return custom_response.success_response(
                data=response_serializer.data,
                message=message,
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberListCreateView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to create family member invitation",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    def get_queryset(self):
        """Return family members for the authenticated user."""
        return get_user_family_members(self.request.user)


class FamilyMemberDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PATCH/DELETE /profiles/me/family-members/{family_member_id}/
    Retrieve, update, or delete a specific family member relationship.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = FamilyMemberUpdateSerializer
    lookup_field = "family_member_id"

    @swagger_auto_schema(
        operation_summary="Retrieve a family member relationship",
        responses={200: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_id": kwargs.get('family_member_id')
        }
    )
    def get(self, request, *args, **kwargs):
        """Retrieve a specific family member relationship."""
        try:
            logger.debug(f"FamilyMemberDetailView: user {request.user.user_id} retrieving family member {kwargs.get('family_member_id')}")
            
            family_member = get_user_family_member(kwargs.get('family_member_id'), request.user)
            serializer = UserFamilyMemberSerializer(family_member)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberDetailView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve family member",
                errors={"detail": str(e)},
                status_code=status.HTTP_404_NOT_FOUND
            )

    @swagger_auto_schema(
        operation_summary="Update a family member relationship",
        request_body=FamilyMemberUpdateSerializer,
        responses={200: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_id": kwargs.get('family_member_id'),
            "fields_updated": list(request.data.keys())
        }
    )
    def patch(self, request, *args, **kwargs):
        """Update a family member relationship."""
        try:
            logger.debug(f"FamilyMemberDetailView: user {request.user.user_id} updating family member {kwargs.get('family_member_id')}")
            
            family_member = get_user_family_member(kwargs.get('family_member_id'), request.user)
            updated_family_member = update_family_member(kwargs.get('family_member_id'), request.user, request.data)
            
            serializer = UserFamilyMemberSerializer(updated_family_member)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member updated successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberDetailView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to update family member",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        """Update a family member relationship (full update)."""
        try:
            logger.debug(f"FamilyMemberDetailView: user {request.user.user_id} updating family member {kwargs.get('family_member_id')}")
            
            family_member = get_user_family_member(kwargs.get('family_member_id'), request.user)
            updated_family_member = update_family_member(kwargs.get('family_member_id'), request.user, request.data)
            
            serializer = UserFamilyMemberSerializer(updated_family_member)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member updated successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberDetailView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to update family member",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @swagger_auto_schema(
        operation_summary="Delete a family member relationship",
        responses={204: "No Content"},
    )
    @audit_log_event(
        event_type=AuditEvent.DELETE_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_id": kwargs.get('family_member_id')
        }
    )
    def delete(self, request, *args, **kwargs):
        """Delete a family member relationship (soft delete)."""
        try:
            logger.debug(f"FamilyMemberDetailView: user {request.user.user_id} deleting family member {kwargs.get('family_member_id')}")
            
            remove_family_member(kwargs.get('family_member_id'), request.user)
            
            return custom_response.success_response(
                data=None,
                message="Family member removed successfully",
                status_code=status.HTTP_204_NO_CONTENT
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberDetailView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to remove family member",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    def get_queryset(self):
        """Return family members for the authenticated user."""
        return get_user_family_members(self.request.user)


class FamilyMemberInviteView(APIView):
    """
    POST /profiles/me/family-members/invite/
    Send invitation to a new family member.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Send family member invitation",
        request_body=FamilyMemberInviteSerializer,
        responses={201: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.FAMILY_MEMBER_INVITE_SENT,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_email": request.data.get('family_member_email'),
            "relationship_type": request.data.get('relationship_type')
        }
    )
    def post(self, request, *args, **kwargs):
        """Send invitation to a new family member."""
        try:
            logger.debug(f"FamilyMemberInviteView: user {request.user.user_id} sending invitation")
            
            # Validate invitation data
            serializer = FamilyMemberInviteSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            # Create invitation using service
            family_member, created = create_family_member_invitation(
                user=request.user,
                family_member_email=serializer.validated_data['family_member_email'],
                relationship_type=serializer.validated_data['relationship_type'],
                permissions=serializer.validated_data.get('permissions', []),
                context_entity_type=serializer.validated_data.get('context_entity_type'),
                context_entity_id=serializer.validated_data.get('context_entity_id'),
                expires_at=serializer.validated_data.get('expires_at'),
            )
            
            # Serialize response
            response_serializer = UserFamilyMemberSerializer(family_member)
            
            message = "Family member invitation sent successfully" if created else "Family member invitation reactivated"
            
            return custom_response.success_response(
                data=response_serializer.data,
                message=message,
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberInviteView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to send family member invitation",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )


class FamilyMemberAcceptView(APIView):
    """
    POST /profiles/me/family-members/{family_member_id}/accept/
    Accept a family member invitation.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Accept family member invitation",
        responses={200: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.FAMILY_MEMBER_INVITE_ACCEPTED,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_id": kwargs.get('family_member_id')
        }
    )
    def post(self, request, *args, **kwargs):
        """Accept a family member invitation."""
        try:
            logger.debug(f"FamilyMemberAcceptView: user {request.user.user_id} accepting invitation {kwargs.get('family_member_id')}")
            
            # Accept invitation using service
            family_member = accept_family_member_invitation(kwargs.get('family_member_id'), request.user)
            
            # Serialize response
            serializer = UserFamilyMemberSerializer(family_member)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member invitation accepted successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberAcceptView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to accept family member invitation",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )


class FamilyMemberInvitationsView(APIView):
    """
    GET /profiles/me/family-members/invitations/
    List pending invitations for the authenticated user.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="List pending family member invitations",
        responses={200: FamilyMemberSummarySerializer(many=True)},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "count": len(response.data.get('data', [])) if hasattr(response, 'data') and isinstance(response.data, dict) and 'data' in response.data else 0
        }
    )
    def get(self, request, *args, **kwargs):
        """List pending invitations for the authenticated user."""
        try:
            logger.debug(f"FamilyMemberInvitationsView: user {request.user.user_id} listing invitations")
            
            # Get pending invitations
            invitations = get_family_member_invitations(request.user)
            
            # Serialize response
            serializer = FamilyMemberSummarySerializer(invitations, many=True)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member invitations retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberInvitationsView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve family member invitations",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FamilyMemberRevokeView(APIView):
    """
    POST /profiles/me/family-members/{family_member_id}/revoke/
    Revoke access for an active family member.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Revoke family member access",
        responses={200: UserFamilyMemberSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_FAMILY_MEMBER,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "family_member_id": kwargs.get('family_member_id'),
            "action": "revoke_access"
        }
    )
    def post(self, request, *args, **kwargs):
        """Revoke access for an active family member."""
        try:
            logger.debug(f"FamilyMemberRevokeView: user {request.user.user_id} revoking access for {kwargs.get('family_member_id')}")
            
            # Revoke access using service
            family_member = revoke_family_member_access(kwargs.get('family_member_id'), request.user)
            
            # Serialize response
            serializer = UserFamilyMemberSerializer(family_member)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Family member access revoked successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberRevokeView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to revoke family member access",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )


class RelationshipTypesView(APIView):
    """
    GET /profiles/me/family-members/relationship-types/
    List available relationship types.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="List available relationship types",
        responses={200: RelationshipTypeSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        """List available relationship types."""
        try:
            logger.debug(f"RelationshipTypesView: user {request.user.user_id} listing relationship types")
            
            # Get available relationship types
            relationship_types = get_available_relationship_types()
            
            return custom_response.success_response(
                data=relationship_types,
                message="Relationship types retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="RelationshipTypesView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve relationship types",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FamilyMemberPermissionsView(APIView):
    """
    GET /profiles/me/family-members/permissions/
    List available family member permissions.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="List available family member permissions",
        responses={200: FamilyMemberPermissionSerializer()},
    )
    def get(self, request, *args, **kwargs):
        """List available family member permissions."""
        try:
            logger.debug(f"FamilyMemberPermissionsView: user {request.user.user_id} listing permissions")
            
            # Get available permissions
            permissions = get_family_member_permissions()
            
            return custom_response.success_response(
                data={"permissions": permissions},
                message="Family member permissions retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="FamilyMemberPermissionsView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve family member permissions",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 