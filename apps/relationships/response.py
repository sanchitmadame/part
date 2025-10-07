from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

class ResponseMixin:
    """Unified response handler - DRY principle"""
    
    def success_response(self, data=None, message="Success", code=200, extra=None):
        response_data = {"status": "success", "code": code, "message": message}
        
        if isinstance(data, list):
            response_data["count"] = len(data)
        if data is not None:
            response_data["data"] = data
        if extra:
            response_data.update(extra)
            
        return Response(response_data, status=code)

    def error_response(self, error, message="Something went wrong", code=400, log_error=True):
        if log_error:
            logger.error(f"{self.__class__.__name__}: {message}", exc_info=True, 
                        extra={"error": str(error), "request_id": getattr(getattr(self, 'request', None), "id", None)})

        return Response({"status": "error", "code": code, "message": message, "error": str(error)}, status=code)

    def validation_error_response(self, validation_errors):
        error_dict = {}
        errors = validation_errors.detail if hasattr(validation_errors, 'detail') else validation_errors
        
        for field, errors_list in errors.items():
            error_dict[field] = errors_list[0] if isinstance(errors_list, list) else str(errors_list)
            
        return Response({"status": "error", "code": 400, "message": "Validation failed", "errors": error_dict}, 
                       status=status.HTTP_400_BAD_REQUEST)
    
    # Unified helper methods - DRY principle
    def _format_instance_data(self, instance, fields_map):
        """Generic formatter for model instances"""
        data = {}
        for key, value in fields_map.items():
            if callable(value):
                data[key] = value(instance)
            else:
                attr_value = getattr(instance, value, None)
                data[key] = str(attr_value) if attr_value else None
        return data
    
    # Specific response methods using unified approach
    def role_response(self, role_instance, action="assigned", email_sent=None):
        data = self._format_instance_data(role_instance, {
            'id': lambda x: str(x.id),
            'user_id': lambda x: str(x.user_id),
            'name': lambda x: x.relationship.name if x.relationship and x.relationship.name else "Unknown",
            'role': 'role',
            'relationship_id': lambda x: str(x.relationship.relationship_id),
            'created_at': lambda x: x.created_at.isoformat(),
            'updated_at': lambda x: x.updated_at.isoformat()
        })
        if email_sent is not None:
            data['email_sent'] = email_sent
        
        message = f"Role {action} successfully"
        if email_sent is not None:
            message += " and invitation email sent" if email_sent else " but email sending failed"
        
        return self.success_response(data=data, message=message, code=201 if action == "assigned" else 200)

    def relationship_response(self, relationship, action="created", extra_data=None):
        data = self._format_instance_data(relationship, {
            'relationship_id': lambda x: str(x.relationship_id),
            'name': 'name',
            'email_address': 'email_address',
            'relationship_type': 'relationship',
            'personal_message': 'personal_message'
        })
        if extra_data:
            data.update(extra_data)
        return self.success_response(data=data, message=f"Relationship {action} successfully", code=201 if action == "created" else 200)

    def booking_list_response(self, bookings_data, status_filter=None):
        return self.success_response({
            'bookings': bookings_data,
            'total_count': len(bookings_data),
            'filtered_by_status': status_filter
        }, message="Bookings retrieved successfully")

    def booking_create_response(self, booking_result, user_role):
        booking_result.update({
            'family_member_role': user_role,
            'requires_approval': (user_role == 'BOOK_WITH_APPROVAL')
        })
        approval_msg = " (requires approval)" if user_role == 'BOOK_WITH_APPROVAL' else " (no approval required)"
        message = booking_result.get('message', 'Booking created') + approval_msg
        return self.success_response(data=booking_result, message=message, code=201)

    def booking_delete_response(self, booking_info):
        return self.success_response(data=booking_info, message="Booking deleted successfully")

    def format_booking_data(self, booking):
        return self._format_instance_data(booking, {
            'booking_id': lambda x: str(x.booking_id),
            'uuid': lambda x: str(x.uuid),
            'property_id': 'property_id',
            'start_date': lambda x: x.start_date.strftime('%Y-%m-%d'),
            'end_date': lambda x: x.end_date.strftime('%Y-%m-%d'),
            'booking_status': 'booking_status',
            'requires_approval': 'requires_approval',
            'created_at': lambda x: x.created_at.isoformat(),
            'updated_at': lambda x: x.updated_at.isoformat(),
            'main_user_id': lambda x: str(x.main_user.user_id) if x.main_user else None
        })

    # Consolidated response methods
    def dashboard_response(self, family_member_email, main_user_id, properties_data, role=None, bookings_data=None, permissions=None):
        data = {
            'family_member_email': family_member_email,
            'main_user_id': str(main_user_id),
            'properties': properties_data,
            'role': role,
            'permissions': permissions or {}
        }
        if bookings_data is not None:
            data.update({'bookings': bookings_data, 'total_bookings': len(bookings_data)})
        
        message = "Dashboard loaded successfully"
        if bookings_data:
            message += f" with {len(bookings_data)} bookings"
        return self.success_response(data=data, message=message)

    def family_invitation_found_response(self, relationship):
        return self.success_response(self._format_instance_data(relationship, {
            'relationship_id': lambda x: str(x.relationship_id),
            'name': 'name',
            'email_address': 'email_address',
            'relationship_type': 'relationship',
            'personal_message': 'personal_message'
        }), message="Invitation found successfully")

    def registration_success_response(self, user_id, email):
        return self.success_response({'user_id': str(user_id), 'email': email, 'account_created': True}, 
                                   message="Registration successful", code=201)