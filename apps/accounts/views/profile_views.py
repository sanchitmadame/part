"""
Profile views for user profiles, roles, and personas.
"""
import logging

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.jwt_settings import DynamicRefreshToken

from apps.accounts.serializers.profile_serializers import (
    PersonaSwitchSerializer,
    UserPermissionsSerializer,
    ImpersonationStatusSerializer,
)
from apps.reference.models.profile import Profile
from apps.accounts.models.user_role import UserRole
from apps.common.helpers.response import CustomResponse
from apps.accounts.services.permission_service import PermissionService

logger = logging.getLogger(__name__)
class PersonaSwitchView(APIView):
    """
    View for switching user personas/profiles.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PersonaSwitchSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        account_role_id = serializer.validated_data["account_role_id"]
        
        # Update the last_active timestamp for the UserRole
        from apps.accounts.models.user_role import UserRole
        from django.utils import timezone
        
        try:
            user_role = UserRole.objects.get(
                user=user,
                profile__account_role_id=account_role_id,
                status="ACTIVE"
            )
            user_role.last_active = timezone.now()
            user_role.save()
        except UserRole.DoesNotExist:
            return Response({"error": "User role not found or inactive"}, status=status.HTTP_404_NOT_FOUND)
        
        refresh = DynamicRefreshToken.for_user(user)
        refresh["user_id"] = str(user.user_id)
        refresh["primary_email"] = user.primary_email
        refresh["active_profile"] = str(account_role_id)
        
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user_id": str(user.user_id),
            "active_profile": str(account_role_id),
        }, status=status.HTTP_200_OK)


class UserPermissionsView(APIView):
    """
    View for getting user permissions.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        # Get user permissions using the new permission service
        permissions = PermissionService.get_user_permissions(request.user)
        permission_names = list(PermissionService.get_user_permission_names(request.user))
        
        return Response({
            "permissions": permissions,
            "permission_names": permission_names
        }, status=status.HTTP_200_OK)


class ImpersonationStatusView(APIView):
    """
    View for checking impersonation status.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        # Placeholder logic, update as per your impersonation implementation
        return Response({"is_impersonating": False, "original_user_id": None}, status=status.HTTP_200_OK)


class MeView(APIView):
    """
    View for getting current user details.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        custom_response = CustomResponse()
        user = request.user
        active_profile_data = None
        if user.last_active_profile:
            try:
                profile = Profile.objects.select_related("persona").get(
                    id=user.last_active_profile
                )
                active_profile_data = {
                    "id": profile.id,
                    "name": profile.name,
                    "persona": profile.persona.name,
                }
            except Profile.DoesNotExist:
                active_profile_data = {"id": user.last_active_profile}
        return custom_response.success_response(
            {
                "user_id": str(user.user_id),
                "primary_email": user.primary_email,
                "auth_method": getattr(user, "auth_method", None),
                "active_profile": active_profile_data,
            },
            "User details fetched successfully.",
            200
        )


class UserPersonasView(APIView):
    """
    GET /api/v3/accounts/auth/personas/assigned/ - List all personas assigned to current user.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Get all active user roles with related data
        user_roles = UserRole.objects.filter(
            user=user,
            status="ACTIVE"
        ).select_related('profile__persona').order_by('-last_active')
        
        # Group by persona
        personas_dict = {}
        for user_role in user_roles:
            persona = user_role.profile.persona
            if persona.persona_id not in personas_dict:
                personas_dict[persona.persona_id] = {
                    'persona_id': str(persona.persona_id),
                    'display_name': persona.display_name,
                    'description': persona.description,
                    'roles': [],
                    'is_active': False
                }
            
            personas_dict[persona.persona_id]['roles'].append({
                'profile_id': str(user_role.profile.account_role_id),
                'display_name': user_role.profile.display_name,
                'description': user_role.profile.description,
                'last_active': user_role.last_active.isoformat() if user_role.last_active else None,
                'granted_at': user_role.granted_at.isoformat()
            })
        
        personas_list = list(personas_dict.values())
        
        # Mark active persona based on user's most recent active role
        most_recent_role = UserRole.objects.filter(
            user=user,
            status="ACTIVE"
        ).order_by("-last_active").first()
        
        if most_recent_role:
            active_profile_id = most_recent_role.profile.account_role_id
            # Find which persona contains the active profile and mark it
            for persona in personas_list:
                for role in persona['roles']:
                    if role['profile_id'] == str(active_profile_id):
                        persona['is_active'] = True
                        break
                else:
                    persona['is_active'] = False
        
        logger.debug(f"UserPersonasView: Found {len(personas_list)} personas for user {user.user_id}")
        return Response(personas_list, status=status.HTTP_200_OK)


class AssignPersonaView(APIView):
    """
    POST /api/v3/accounts/auth/personas/assign/ - Assign a persona to current user.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        from apps.accounts.serializers.profile_serializers import PersonaAssignSerializer
        from apps.accounts.services.profile_service import ProfileService
        
        serializer = PersonaAssignSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        
        profile_service = ProfileService()
        result = profile_service.assign_user_role(
            user=request.user,
            account_role_id=serializer.validated_data['account_role_id'],
            metadata=serializer.validated_data.get('metadata', {})
        )
        
        if result.get('success'):
            logger.info(f"User {request.user.user_id} assigned new profile {result.get('profile_id')}")
            return Response(result, status=status.HTTP_201_CREATED)
        
        logger.warning(f"Failed to assign profile to user {request.user.user_id}: {result.get('error')}")
        return Response(result, status=status.HTTP_400_BAD_REQUEST)
