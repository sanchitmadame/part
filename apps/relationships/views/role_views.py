"""
Role Views - Family member role management and permissions

This module contains views for:
- Role listing and creation
- Role editing and updates
- Role permission management
"""

import logging
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework import generics, permissions
from rest_framework.views import APIView

from ..models import RelationshipApp, RelationshipRole
from ..serializers import RelationshipRoleSerializer
from ..response import ResponseMixin
from ..services import RelationshipService

logger = logging.getLogger(__name__)


class RelationshipRoleListView(ResponseMixin, generics.ListAPIView):
    serializer_class = RelationshipRoleSerializer
    permission_classes = [permissions.AllowAny]
    queryset = RelationshipRole.objects.all()

    @swagger_auto_schema(
        operation_summary="List all family member roles",
        operation_description="""
        Get all assigned family member roles.
        
        **Available Roles & Permissions:**
        - `VIEW_ALL_BOOKING`: Can view all main user's bookings, ❌ cannot create bookings
        - `BOOK_WITH_APPROVAL`: Can view bookings + ✅ create bookings (requires approval)
        - `BOOK_WITHOUT_APPROVAL`: Can view bookings + ✅ create bookings (no approval needed)
        """
    )
    def list(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return self.success_response(data=serializer.data, message="Fetched roles successfully")


class RelationshipRoleEditView(ResponseMixin, APIView):
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(
        operation_description="Update a relationship role by relationship_id",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'role': openapi.Schema(type=openapi.TYPE_STRING, enum=['VIEW_ALL_BOOKING', 'BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']),
                'relationship_id': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID)
            },
            required=['role', 'relationship_id']
        )
    )
    def put(self, request):
        """Update a relationship role by relationship_id"""
        try:
            role = request.data.get('role')
            relationship_id = request.data.get('relationship_id')
            
            if not role or not relationship_id:
                return self.error_response("Both 'role' and 'relationship_id' are required", code=400)
            
            # Validate role choice
            valid_roles = [choice[0] for choice in RelationshipRole.ROLE_CHOICES]
            if role not in valid_roles:
                return self.error_response(f"Invalid role. Valid choices are: {', '.join(valid_roles)}", code=400)
            
            # Update role using service
            updated_role = RelationshipService.update_relationship_role(relationship_id, role)
            return self.role_response(updated_role, action="updated")
            
        except RelationshipRole.DoesNotExist:
            return self.error_response("No relationship role found for this relationship", code=404)
        except RelationshipApp.DoesNotExist:
            return self.error_response("Relationship not found", code=404)
        except Exception as e:
            logger.error(f"Error updating role: {str(e)}")
            return self.error_response("Failed to update role", code=500)


class RelationshipRoleCreateView(ResponseMixin, generics.ListCreateAPIView):
    serializer_class = RelationshipRoleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = RelationshipRole.objects.all()
        user_id = self.request.query_params.get('user_id')
        relationship_id = self.request.query_params.get('relationship_id')
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if relationship_id:
            queryset = queryset.filter(relationship_id=relationship_id)
        return queryset

    @swagger_auto_schema(operation_summary="List role assignments", responses={200: RelationshipRoleSerializer(many=True)})
    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return self.success_response(data=serializer.data, message="Fetched role assignments successfully")

    @swagger_auto_schema(operation_summary="Assign a role and send invitation email", request_body=RelationshipRoleSerializer, responses={201: RelationshipRoleSerializer()})
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return self.validation_error_response(serializer.errors)
        
        role_instance = serializer.save()
        email_result = RelationshipService.send_invitation_email(role_instance.relationship)
        role_instance = RelationshipRole.objects.get(id=serializer.data['id'])
        return self.role_response(role_instance, action="assigned", email_sent=email_result)


class RelationshipRoleDeleteView(ResponseMixin, APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, relationship_id):
        """Delete a relationship role by relationship_id"""
        try:
            role = RelationshipRole.objects.get(relationship__relationship_id=relationship_id)
            role.delete()
            return self.success_response(message="Role deleted successfully")
        except RelationshipRole.DoesNotExist:
            return self.error_response("Role not found", code=404)