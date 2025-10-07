import logging

from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.authentication import CustomJWTAuthentication
from apps.common.helpers.response import CustomResponse
from apps.common.helpers.CloudWatch.formatters import CustomLogger
from apps.profiles.models.user_address import UserAddress
from apps.profiles.serializers.address import UserAddressSerializer
from apps.profiles.services.address_service import (
    get_user_addresses,
    get_user_address,
    create_user_address,
    update_user_address,
    delete_user_address,
    validate_address_data,
    parse_and_validate_types_filter,
    UNIQUE_TYPES
)
from apps.audit.utils.decorators import audit_log_event
from apps.audit.constants.audit_events import AuditEvent
from django.core.exceptions import ValidationError

# Initialize custom response and logger
custom_response = CustomResponse()
custom_logger = CustomLogger()

logger = logging.getLogger(__name__)


class AddressListCreateView(generics.ListCreateAPIView):
    """GET/POST /profiles/me/addresses/ - List or create addresses for the authenticated user."""

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserAddressSerializer

    @swagger_auto_schema(
        operation_summary="List addresses for the user",
        responses={200: UserAddressSerializer(many=True)},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": ["recipient_name", "street_address", "city", "postal_code", "country_code"],
            "count": len(response.data.get('data', [])) if hasattr(response, 'data') and isinstance(response.data, dict) and 'data' in response.data else 0
        }
    )
    def get(self, request, *args, **kwargs):
        try:
            logger.debug(
                f"AddressListCreateView: user {request.user.user_id} listing addresses"
            )
            raw_types = request.query_params.getlist('types')
            raw_type = request.query_params.get('type')
            types_filter = parse_and_validate_types_filter(raw_type=raw_type, raw_types=raw_types)
            addresses = get_user_addresses(request.user.user_id, types=types_filter)
            serializer = self.get_serializer(addresses, many=True)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Addresses retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except ValidationError as e:
            return custom_response.error_response(
                error_message="Invalid query parameters",
                errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressListCreateView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to retrieve addresses",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_summary="Create a new address for the user",
        request_body=UserAddressSerializer,
        responses={201: UserAddressSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.CREATE_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_created": ["recipient_name", "street_address", "city", "postal_code", "country_code"],
            "address_type": request.data.get('address_type')
        }
    )
    def post(self, request, *args, **kwargs):
        try:
            user_id = request.user.user_id
            logger.debug(
                f"AddressListCreateView: user {user_id} creating address with data {request.data}"
            )
            
            # Validate data
            data = {**request.data}
            validate_address_data(data)
            
            # Create through serializer
            serializer = self.get_serializer(data=data)
            serializer.is_valid(raise_exception=True)
            address = create_user_address(data=serializer.validated_data, user_id=user_id)
            result_serializer = self.get_serializer(address)
            
            logger.info(f"AddressListCreateView: address created for user {user_id}")
            
            return custom_response.success_response(
                data=result_serializer.data,
                message="Address created successfully",
                status_code=status.HTTP_201_CREATED
            )
        except ValidationError as e:
            return custom_response.error_response(
                error_message="Invalid address data",
                errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressListCreateView",
                extra={"user_id": str(getattr(request.user, 'user_id', None))}
            )
            return custom_response.error_response(
                error_message="Failed to create address",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    def get_queryset(self):
        return UserAddress.objects.filter(user_id=self.request.user.user_id, deleted_at__isnull=True)


class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /profiles/me/addresses/{address_id}/"""

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = UserAddressSerializer
    lookup_field = "address_id"

    def get_queryset(self):
        return UserAddress.objects.filter(user_id=self.request.user.user_id, deleted_at__isnull=True)

    @swagger_auto_schema(
        operation_summary="Retrieve a user address",
        responses={200: UserAddressSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.READ_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_returned": ["recipient_name", "street_address", "city", "postal_code", "country_code"],
            "address_id": kwargs.get('address_id')
        }
    )
    def get(self, request, *args, **kwargs):
        try:
            addr_id = kwargs.get("address_id")
            logger.debug(
                f"AddressDetailView: user {request.user.user_id} retrieving address {addr_id}"
            )
            address = get_user_address(address_id=addr_id, user_id=request.user.user_id)
            serializer = self.get_serializer(address)
            
            return custom_response.success_response(
                data=serializer.data,
                message="Address retrieved successfully",
                status_code=status.HTTP_200_OK
            )
        except UserAddress.DoesNotExist:
            return custom_response.error_response(
                error_message="Address not found",
                errors={"detail": "The requested address does not exist or you do not have permission to view it."},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressDetailView",
                extra={
                    "user_id": str(getattr(request.user, 'user_id', None)),
                    "address_id": kwargs.get('address_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to retrieve address",
                errors={"detail": str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        operation_summary="Update a user address",
        request_body=UserAddressSerializer,
        responses={200: UserAddressSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys()),
            "address_id": kwargs.get('address_id')
        }
    )
    def patch(self, request, *args, **kwargs):
        try:
            addr_id = kwargs.get("address_id")
            logger.debug(
                f"AddressDetailView: user {request.user.user_id} updating address {addr_id} with data {request.data}"
            )
            
            # Get address and validate data
            address = get_user_address(address_id=addr_id, user_id=request.user.user_id)
            data = request.data
            
            # Update via serializer
            serializer = self.get_serializer(address, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            updated_address = update_user_address(address=address, data=serializer.validated_data)
            result_serializer = self.get_serializer(updated_address)
            
            logger.info(
                f"AddressDetailView: user {request.user.user_id} updated address {addr_id}"
            )
            
            return custom_response.success_response(
                data=result_serializer.data,
                message="Address updated successfully",
                status_code=status.HTTP_200_OK
            )
        except UserAddress.DoesNotExist:
            return custom_response.error_response(
                error_message="Address not found",
                errors={"detail": "The requested address does not exist or you do not have permission to update it."},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except ValidationError as e:
            return custom_response.error_response(
                error_message="Invalid address data",
                errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressDetailView",
                extra={
                    "user_id": str(getattr(request.user, 'user_id', None)),
                    "address_id": kwargs.get('address_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to update address",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @swagger_auto_schema(
        operation_summary="Delete a user address",
        responses={204: "No Content"},
    )
    @audit_log_event(
        event_type=AuditEvent.DELETE_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "address_id": kwargs.get('address_id')
        }
    )
    def delete(self, request, *args, **kwargs):
        try:
            addr_id = kwargs.get("address_id")
            logger.debug(
                f"AddressDetailView: user {request.user.user_id} deleting address {addr_id}"
            )
            
            # Soft delete
            delete_user_address(address_id=addr_id, user_id=request.user.user_id)
            
            logger.info(
                f"AddressDetailView: user {request.user.user_id} deleted address {addr_id}"
            )
            
            return Response(status=status.HTTP_204_NO_CONTENT)
        except UserAddress.DoesNotExist:
            return custom_response.error_response(
                error_message="Address not found",
                errors={"detail": "The requested address does not exist or you do not have permission to delete it."},
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressDetailView",
                extra={
                    "user_id": str(getattr(request.user, 'user_id', None)),
                    "address_id": kwargs.get('address_id')
                }
            )
            return custom_response.error_response(
                error_message="Failed to delete address",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )


class AddressByTypeView(APIView):
    """PATCH/DELETE /profiles/me/addresses/by-type/{address_type}/ for unique types (PRIMARY, BILLING)."""

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get_unique_address_for_type(self, user_id, type_code):
        qs = UserAddress.objects.filter(user_id=user_id, address_type_id=type_code, deleted_at__isnull=True)
        count = qs.count()
        if count == 0:
            return None, []
        ids = list(qs.values_list('address_id', flat=True))
        if count > 1:
            return 'ambiguous', ids
        return qs.first(), ids

    @swagger_auto_schema(
        operation_summary="Partially update unique-type address",
        request_body=UserAddressSerializer,
        responses={200: UserAddressSerializer()},
    )
    @audit_log_event(
        event_type=AuditEvent.UPDATE_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "fields_updated": list(request.data.keys()),
            "address_type": kwargs.get('address_type')
        }
    )
    def patch(self, request, *args, **kwargs):
        try:
            type_code = str(kwargs.get('address_type', '')).upper()
            if type_code not in UNIQUE_TYPES:
                return custom_response.error_response(
                    error_message="Unsupported operation for address type",
                    errors={"address_type": "Only PRIMARY and BILLING can be targeted by type."},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            target, ids = self._get_unique_address_for_type(request.user.user_id, type_code)
            if target is None:
                return custom_response.error_response(
                    error_message="Address not found",
                    errors={"detail": f"No {type_code} address found."},
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if target == 'ambiguous':
                return custom_response.error_response(
                    error_message="Multiple addresses found",
                    errors={"detail": f"Multiple {type_code} addresses found.", "address_ids": ids},
                    status_code=status.HTTP_409_CONFLICT
                )
            serializer = UserAddressSerializer(target, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            updated = update_user_address(target, serializer.validated_data)
            return custom_response.success_response(
                data=UserAddressSerializer(updated).data,
                message="Address updated successfully",
                status_code=status.HTTP_200_OK
            )
        except ValidationError as e:
            return custom_response.error_response(
                error_message="Invalid address data",
                errors=e.message_dict if hasattr(e, 'message_dict') else {"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressByTypeView.patch",
                extra={"user_id": str(getattr(request.user, 'user_id', None)), "address_type": kwargs.get('address_type')}
            )
            return custom_response.error_response(
                error_message="Failed to update address",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @swagger_auto_schema(
        operation_summary="Delete unique-type address",
        responses={204: "No Content"},
    )
    @audit_log_event(
        event_type=AuditEvent.DELETE_ADDRESS,
        log_type='PII',
        get_details=lambda request, response, *args, **kwargs: {
            "address_type": kwargs.get('address_type')
        }
    )
    def delete(self, request, *args, **kwargs):
        try:
            type_code = str(kwargs.get('address_type', '')).upper()
            if type_code not in UNIQUE_TYPES:
                return custom_response.error_response(
                    error_message="Unsupported operation for address type",
                    errors={"address_type": "Only PRIMARY and BILLING can be targeted by type."},
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            target, ids = self._get_unique_address_for_type(request.user.user_id, type_code)
            if target is None:
                return custom_response.error_response(
                    error_message="Address not found",
                    errors={"detail": f"No {type_code} address found."},
                    status_code=status.HTTP_404_NOT_FOUND
                )
            if target == 'ambiguous':
                return custom_response.error_response(
                    error_message="Multiple addresses found",
                    errors={"detail": f"Multiple {type_code} addresses found.", "address_ids": ids},
                    status_code=status.HTTP_409_CONFLICT
                )
            delete_user_address(address_id=target.address_id, user_id=request.user.user_id)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            custom_logger.log_error(
                exception=e,
                request=request,
                service_name="AddressByTypeView.delete",
                extra={"user_id": str(getattr(request.user, 'user_id', None)), "address_type": kwargs.get('address_type')}
            )
            return custom_response.error_response(
                error_message="Failed to delete address",
                errors={"detail": str(e)},
                status_code=status.HTTP_400_BAD_REQUEST
            )
