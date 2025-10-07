import logging

from django.core.exceptions import ValidationError
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated

from apps.accounts.authentication import CustomJWTAuthentication
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.profiles.models.user_special_occasion import UserSpecialOccasion
from apps.profiles.serializers.occasion import UserSpecialOccasionSerializer
from apps.profiles.services.occasion_service import (
    get_user_occasions, 
    get_user_occasion,
    create_user_occasion, 
    update_user_occasion, 
    delete_user_occasion,
    validate_occasion_data
)

# Initialize custom response and logger
custom_response = CustomResponse()
custom_logger = CustomLogger()

logger = logging.getLogger(__name__)

def get_user_model_instance(request_user):
    """
    Helper function to get the proper User model instance.
    
    Args:
        request_user: The user object from request.user (accounts.User)
        
    Returns:
        The User model instance to use with service functions
    """
    # Only support new accounts.User system
    return request_user


class UserSpecialOccasionListCreateView(generics.ListCreateAPIView):
    """
    GET/POST /profiles/me/occasions/ - List or create special occasions for the user.
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserSpecialOccasionSerializer

    def get_queryset(self):
        user = get_user_model_instance(self.request.user)
        return get_user_occasions(user)

    @swagger_auto_schema(
        operation_summary="List all special occasions for the user",
        responses={200: UserSpecialOccasionSerializer(many=True)},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "action": "list_occasions",
            "count": len(response.data.get('data', [])) if hasattr(response, 'data') and isinstance(response.data, dict) and 'data' in response.data and isinstance(response.data.get('data'), list) else 0
        }
    )
    def get(self, request, *args, **kwargs):
        try:
            logger.debug(
                f"UserSpecialOccasionListCreateView: user {request.user.user_id} listing occasions"
            )
            queryset = self.filter_queryset(self.get_queryset())
            serializer = self.get_serializer(queryset, many=True)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Occasions retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserSpecialOccasionListCreateView",
                extra={"user_id": str(request.user.user_id)}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve occasions",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_summary="Create a new special occasion for the user",
        request_body=UserSpecialOccasionSerializer,
        responses={201: UserSpecialOccasionSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "action": "create_occasion",
            "occasion_type": request.data.get('occasion_type') if hasattr(request, 'data') and request.data else None
        }
    )
    def post(self, request, *args, **kwargs):
        try:
            logger.debug(
                f"UserSpecialOccasionListCreateView: user {request.user.user_id} creating occasion {request.data}"
            )
            
            # Validate the data
            try:
                validate_occasion_data(request.data, user_id=request.user.user_id)
            except ValidationError as e:
                return custom_response.error_response(
                    error_message="Validation error",
                    errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate using the serializer
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            # Get the proper User instance
            user = get_user_model_instance(request.user)
            
            # Create the occasion using the service
            occasion = create_user_occasion(serializer.validated_data, user)
            
            # Serialize the result
            result = self.get_serializer(occasion)
            
            logger.info(
                f"UserSpecialOccasionListCreateView: occasion created for user {request.user.user_id}"
            )
            
            return custom_response.success_response(
                data=result.data,
                message="Occasion created successfully",
                status_code=status.HTTP_201_CREATED
            )
        except ValueError as e:
            # Handle specific errors like legacy user not found
            return custom_response.error_response(
                error_message="Failed to create occasion",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserSpecialOccasionListCreateView",
                extra={"user_id": str(request.user.user_id)}
            )
            return custom_response.error_response(
                error_message="Failed to create occasion",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )


class UserSpecialOccasionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PATCH/DELETE /profiles/me/occasions/{occasion_id}/
    """

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserSpecialOccasionSerializer
    lookup_field = "id"  # UUID
    lookup_url_kwarg = "occasion_id"  # Match URL parameter name

    def get_object(self):
        occasion_id = self.kwargs.get(self.lookup_url_kwarg)
        user = get_user_model_instance(self.request.user)
        return get_user_occasion(occasion_id, user)

    @swagger_auto_schema(
        operation_summary="Retrieve a special occasion by ID",
        responses={200: UserSpecialOccasionSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "action": "get_occasion",
            "occasion_id": kwargs.get('occasion_id') if kwargs else None
        }
    )
    def get(self, request, *args, **kwargs):
        try:
            logger.debug(
                f"UserSpecialOccasionDetailView: user {request.user.user_id} retrieving occasion {kwargs.get('occasion_id')}"
            )
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Occasion retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except UserSpecialOccasion.DoesNotExist as e:
            return custom_response.error_response(
                error_message="Occasion not found",
                errors={"detail": str(e)},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserSpecialOccasionDetailView",
                extra={
                    "user_id": str(request.user.user_id),
                    "occasion_id": kwargs.get('occasion_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to retrieve occasion",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_summary="Update a special occasion",
        request_body=UserSpecialOccasionSerializer,
        responses={200: UserSpecialOccasionSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "action": "update_occasion",
            "occasion_id": kwargs.get('occasion_id') if kwargs else None,
            "fields_updated": list(request.data.keys()) if hasattr(request, 'data') and request.data else []
        }
    )
    def patch(self, request, *args, **kwargs):
        try:
            occ_id = kwargs.get("occasion_id")
            logger.debug(
                f"UserSpecialOccasionDetailView: user {request.user.user_id} updating occasion {occ_id} with {request.data}"
            )
            
            # Get the occasion
            instance = self.get_object()
            
            # Validate the data
            try:
                validate_occasion_data(request.data, user_id=request.user.user_id)
            except ValidationError as e:
                return custom_response.error_response(
                    error_message="Validation error",
                    errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate using the serializer
            serializer = self.get_serializer(instance, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            
            # Update the occasion using the service
            updated_instance = update_user_occasion(instance, serializer.validated_data)
            
            # Serialize the result
            result = self.get_serializer(updated_instance)
            
            logger.info(
                f"UserSpecialOccasionDetailView: user {request.user.user_id} updated occasion {occ_id}"
            )
            
            return custom_response.success_response(
                data=result.data,
                message="Occasion updated successfully",
                status_code=status.HTTP_200_OK
            )
        except UserSpecialOccasion.DoesNotExist as e:
            return custom_response.error_response(
                error_message="Occasion not found",
                errors={"detail": str(e)},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserSpecialOccasionDetailView",
                extra={
                    "user_id": str(request.user.user_id),
                    "occasion_id": kwargs.get('occasion_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to update occasion",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @swagger_auto_schema(
        operation_summary="Soft-delete a special occasion",
        responses={204: "No Content"},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_PROFILE_DETAILS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "action": "delete_occasion",
            "occasion_id": kwargs.get('occasion_id') if kwargs else None
        }
    )
    def delete(self, request, *args, **kwargs):
        try:
            occ_id = kwargs.get("occasion_id")
            logger.debug(
                f"UserSpecialOccasionDetailView: user {request.user.user_id} deleting occasion {occ_id}"
            )
            
            # Get the proper User instance
            user = get_user_model_instance(request.user)
            
            # Delete the occasion using the service
            success = delete_user_occasion(occ_id, user)
            
            if success:
                logger.info(
                    f"UserSpecialOccasionDetailView: user {request.user.user_id} deleted occasion {occ_id}"
                )
                
                return custom_response.success_response(
                    data=None,
                    message="Occasion deleted successfully",
                    status_code=status.HTTP_204_NO_CONTENT
                )
            else:
                return custom_response.error_response(
                    error_message="Failed to delete occasion",
                    errors={"detail": "The occasion could not be deleted."},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        except UserSpecialOccasion.DoesNotExist as e:
            return custom_response.error_response(
                error_message="Occasion not found",
                errors={"detail": str(e)},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserSpecialOccasionDetailView",
                extra={
                    "user_id": str(request.user.user_id),
                    "occasion_id": kwargs.get('occasion_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to delete occasion",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
