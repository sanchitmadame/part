"""
Relationship Views - Basic relationship CRUD operations and family member management

This module contains views for:
- Basic relationship CRUD operations
- Invitation management
- Family member acceptance and registration
- Family member dashboard
"""

import logging
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from ..models import RelationshipApp
from ..serializers import RelationshipAppSerializer
from ..response import ResponseMixin
from ..services import RelationshipService

logger = logging.getLogger(__name__)


# Basic CRUD Views for Relationships
class RelationshipAppCreateView(ResponseMixin, generics.CreateAPIView):
    serializer_class = RelationshipAppSerializer
    permission_classes = [permissions.AllowAny]

    @swagger_auto_schema(operation_summary="Create relationship", request_body=RelationshipAppSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return self.validation_error_response(serializer.errors)
        
        instance = serializer.save()
        return self.relationship_response(instance, action="created")


class RelationshipAppListView(ResponseMixin, generics.ListAPIView):
    serializer_class = RelationshipAppSerializer
    permission_classes = [permissions.AllowAny]
    queryset = RelationshipApp.objects.all()

    def list(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return self.success_response(data=serializer.data, message="Fetched relationship list successfully")


class RelationshipAppUpdateView(ResponseMixin, generics.UpdateAPIView):
    serializer_class = RelationshipAppSerializer
    permission_classes = [permissions.AllowAny]
    queryset = RelationshipApp.objects.all()
    lookup_field = "relationship_id"

    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if not serializer.is_valid():
            return self.validation_error_response(serializer.errors)
        serializer.save()
        return self.success_response(data=serializer.data, message="Relationship updated successfully")


class RelationshipAppDeleteView(ResponseMixin, generics.DestroyAPIView):
    serializer_class = RelationshipAppSerializer
    permission_classes = [permissions.AllowAny]
    queryset = RelationshipApp.objects.all()
    lookup_field = "relationship_id"

    def delete(self, request, *args, **kwargs):
        relationship_id = kwargs.get("relationship_id")
        self.get_object().delete()
        return self.success_response(message="Relationship deleted successfully", extra={"relationship_id": str(relationship_id)})


# Invitation Management
class RelationshipInvitationView(ResponseMixin, APIView):
    permission_classes = [permissions.AllowAny]
    
    @swagger_auto_schema(operation_summary="Send invitation email to family member")
    def post(self, request, relationship_id, *args, **kwargs):
        try:
            relationship = RelationshipApp.objects.get(relationship_id=relationship_id)
            email_result = RelationshipService.send_invitation_email(relationship)
            
            return self.invitation_sent_response(relationship) if email_result else self.error_response("Failed to send invitation email")
            
        except RelationshipApp.DoesNotExist:
            return self.error_response("Relationship not found", code=status.HTTP_404_NOT_FOUND)


# Family Member Views
class FamilyMemberAcceptView(ResponseMixin, APIView):
    """Handle family member invitation acceptance"""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        relationship_id = request.GET.get('code')
        
        if not relationship_id:
            return self.error_response("Invalid invitation link", code=status.HTTP_400_BAD_REQUEST)
        
        try:
            relationship = RelationshipApp.objects.get(relationship_id=relationship_id)
            return self.family_invitation_found_response(relationship)
            
        except RelationshipApp.DoesNotExist:
            return self.error_response("Invalid or expired invitation", code=status.HTTP_404_NOT_FOUND)


class FamilyMemberRegisterView(ResponseMixin, APIView):
    """Family member registration"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        relationship_id = request.data.get('relationship_id')
        password = request.data.get('password')
        
        if not relationship_id or not password:
            return self.error_response("relationship_id and password required")
        
        try:
            user = RelationshipService.register_family_member(relationship_id, password)
            return self.registration_success_response(user.user_id, user.primary_email)
            
        except ValidationError as e:
            return self.error_response(str(e))
        except Exception as e:
            return self.error_response(f"Registration failed: {str(e)}")


class FamilyMemberDashboardView(ResponseMixin, APIView):
    """Family member dashboard with booking integration"""
    permission_classes = [permissions.AllowAny]
    
    @swagger_auto_schema(
        operation_description="Family member dashboard with properties and bookings",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'email': openapi.Schema(type=openapi.TYPE_STRING, description='Family member email'),
                'password': openapi.Schema(type=openapi.TYPE_STRING, description='Family member password')
            },
            required=['email', 'password']
        )
    )
    def post(self, request):
        try:
            email, password = request.data.get('email'), request.data.get('password')
            
            if not email or not password:
                return self.error_response("Email and password are required")
            
            # Use service method
            dashboard_data = RelationshipService.get_family_member_dashboard(email, password)
            
            if 'error' in dashboard_data:
                return self.error_response(dashboard_data['error'])
            
            return self.dashboard_response(
                family_member_email=dashboard_data['family_member_email'],
                main_user_id=dashboard_data['main_user_id'],
                properties_data=dashboard_data['properties'],
                role=dashboard_data['role'],
                bookings_data=dashboard_data['bookings'],
                permissions=dashboard_data['permissions']
            )
            
        except Exception as e:
            logger.error(f"Dashboard error for {email}: {str(e)}")
            return self.error_response(f"Error loading dashboard: {str(e)}")