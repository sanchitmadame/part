from rest_framework import viewsets, status
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from apps.accounts.authentication import CustomJWTAuthentication
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger

from apps.profiles.models.user_nominee import UserNominee
from apps.profiles.serializers.user_nominee import (
    UserNomineeSummarySerializer,
    UserNomineeDetailSerializer,
    UserNomineeCreateUpdateSerializer,
)

custom_response = CustomResponse()
custom_logger = CustomLogger()

class UserNomineeViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing user nominees
    """
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        # Only support new accounts.User system
        return UserNominee.objects.filter(
            user=user,
            deleted_at__isnull=True
        )
    
    def get_serializer_class(self):
        if self.action == 'list':
            return UserNomineeSummarySerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return UserNomineeCreateUpdateSerializer
        return UserNomineeDetailSerializer
    
    def list(self, request, *args, **kwargs):
        """List all nominees for the authenticated user."""
        try:
            queryset = self.filter_queryset(self.get_queryset())
            serializer = self.get_serializer(queryset, many=True)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Nominees retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserNomineeViewSet",
                extra={"user_id": str(request.user.user_id)}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve nominees",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve a specific nominee."""
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Nominee retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserNomineeViewSet",
                extra={
                    "user_id": str(getattr(request.user, 'user_id', getattr(request.user, 'id', None))),
                    "nominee_id": kwargs.get('pk')
                }
            )
            return custom_response.error_response(
                error_message="Failed to retrieve nominee",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def create(self, request, *args, **kwargs):
        """Create a new nominee."""
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Nominee created successfully",
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserNomineeViewSet",
                extra={
                    "user_id": str(request.user.user_id),
                    "request_data": request.data
                }
            )
            return custom_response.error_response(
                error_message="Failed to create nominee",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def update(self, request, *args, **kwargs):
        """Update a nominee."""
        try:
            partial = kwargs.pop('partial', False)
            instance = self.get_object()
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Nominee updated successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserNomineeViewSet",
                extra={
                    "user_id": str(request.user.user_id),
                    "nominee_id": kwargs.get('pk'),
                    "request_data": request.data
                }
            )
            return custom_response.error_response(
                error_message="Failed to update nominee",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete a nominee."""
        try:
            instance = self.get_object()
            self.perform_destroy(instance)
            
            return custom_response.success_response(
                data={"message": "Nominee deleted successfully"},
                message="Nominee deleted successfully",
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="UserNomineeViewSet",
                extra={
                    "user_id": str(getattr(request.user, 'user_id', getattr(request.user, 'id', None))),
                    "nominee_id": kwargs.get('pk')
                }
            )
            return custom_response.error_response(
                error_message="Failed to delete nominee",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def perform_create(self, serializer):
        user = self.request.user
        
        # Only support new accounts.User system
        nominee = serializer.save(user=user)
        
        # Log audit event if available
        if hasattr(self, 'log_pii_event'):
            actor_id = str(user.user_id)
            self.log_pii_event(
                actor_user_id=actor_id,
                target_user_id=actor_id,
                event_type='CREATE_NOMINEE',
                target_entity_type='UserNominee',
                target_entity_id=str(nominee.nominee_id),
                details={"fields": ["full_legal_name", "relationship", "date_of_birth", 
                                  "nationality", "email_address", "phone_number", 
                                  "id_document_type", "id_number", "id_expiry_date"]}
            )
    
    def perform_update(self, serializer):
        user = self.request.user
        nominee = serializer.save()
        
        # Log audit event if available
        if hasattr(self, 'log_pii_event'):
            actor_id = str(user.user_id) if hasattr(user, 'user_id') else str(user.id)
            self.log_pii_event(
                actor_user_id=actor_id,
                target_user_id=actor_id,
                event_type='UPDATE_NOMINEE',
                target_entity_type='UserNominee',
                target_entity_id=str(nominee.nominee_id),
                details={"fields_updated": list(serializer.validated_data.keys())}
            )
    
    def perform_destroy(self, instance):
        user = self.request.user
        
        # Soft delete by setting deleted_at
        instance.deleted_at = timezone.now()
        instance.save()
        
        # Log audit event if available
        if hasattr(self, 'log_pii_event'):
            actor_id = str(user.user_id) if hasattr(user, 'user_id') else str(user.id)
            self.log_pii_event(
                actor_user_id=actor_id,
                target_user_id=actor_id,
                event_type='DELETE_NOMINEE',
                target_entity_type='UserNominee',
                target_entity_id=str(instance.nominee_id)
            ) 