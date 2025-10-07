from django.core.exceptions import ObjectDoesNotExist
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.api_portal.serializers.user_preferences import UserPreferencesSerializer
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.common.helpers.response import CustomResponse
from apps.profiles.services.profile_service import get_user_profile

custom_response = CustomResponse()
custom_logger = CustomLogger()


class UserPreferencesView(generics.RetrieveUpdateAPIView):
    """
    API view for managing user preferences (language, timezone, currency).

    GET: Retrieve current user preferences
    PATCH: Update user preferences (partial update supported)
    """

    serializer_class = UserPreferencesSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        """
        Get the user's profile object. Auto-creates if it doesn't exist.
        """
        try:
            profile, created = get_user_profile(self.request.user)
            if created:
                custom_logger.log_error(
                    f"Auto-created profile for user {self.request.user.user_id}",
                    request=self.request,
                    service_name="UserPreferencesView",
                    extra={"profile_created": True},
                )
            return profile
        except Exception as e:
            custom_logger.log_error(
                f"Error getting user profile: {str(e)}",
                request=self.request,
                service_name="UserPreferencesView",
            )
            raise ObjectDoesNotExist("User profile not found")

    def get(self, request, *args, **kwargs):
        """
        GET /api/v3/portal/preferences/
        Retrieve current user preferences
        """
        try:
            profile = self.get_object()
            serializer = self.get_serializer(profile)
            return custom_response.success_response(
                data=serializer.data, message="User preferences retrieved successfully"
            )
        except Exception as e:
            custom_logger.log_error(
                f"Error retrieving user preferences: {str(e)}",
                request=request,
                service_name="UserPreferencesView",
            )
            return custom_response.error_response(
                error_message="Failed to retrieve user preferences",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def patch(self, request, *args, **kwargs):
        """
        PATCH /api/v3/portal/preferences/
        Update user preferences (partial update)
        """
        try:
            profile = self.get_object()
            serializer = self.get_serializer(profile, data=request.data, partial=True)

            serializer.is_valid(raise_exception=True)
            serializer.save()
            return custom_response.success_response(
                data=serializer.data,
                message="User preferences updated successfully",
            )

        except Exception as e:
            custom_logger.log_error(
                f"Error updating user preferences: {str(e)}",
                request=request,
                service_name="UserPreferencesView",
            )
            return custom_response.error_response(
                error_message="Failed to update user preferences",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
