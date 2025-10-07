"""
Family Booking Views - Family member booking operations

This module contains views for:
- Family member booking creation with role-based permissions
- Booking listing and filtering
- Booking deletion and management
- Debug and troubleshooting views
"""

import logging
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework import permissions, status
from rest_framework.views import APIView
from django.core.exceptions import ValidationError

from ..models import RelationshipApp
from ..response import ResponseMixin
from ..services import RelationshipService

logger = logging.getLogger(__name__)


class FamilyMemberBookingsListView(ResponseMixin, APIView):
    """Family member view for main user's bookings"""
    permission_classes = [permissions.AllowAny]
    
    @swagger_auto_schema(
        operation_description="Get main user's bookings visible to family member",
        manual_parameters=[
            openapi.Parameter('email', openapi.IN_QUERY, description="Family member email", type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('password', openapi.IN_QUERY, description="Family member password", type=openapi.TYPE_STRING, required=True),
            openapi.Parameter('property_id', openapi.IN_QUERY, description="Filter by property ID", type=openapi.TYPE_STRING, required=False),
            openapi.Parameter('status', openapi.IN_QUERY, description="Filter by booking status", type=openapi.TYPE_STRING, required=False)
        ]
    )
    def get(self, request):
        try:
            email = request.GET.get('email')
            password = request.GET.get('password')
            property_id = request.GET.get('property_id')
            status_filter = request.GET.get('status')
            
            if not email or not password:
                return self.error_response("Email and password are required")
            
            # Use service method
            response_data = RelationshipService.get_family_member_bookings(
                email, password, property_id, status_filter
            )
            
            return self.success_response(
                data=response_data,
                message=f"Retrieved {response_data['total_bookings']} bookings for family member"
            )
            
        except ValidationError as e:
            return self.error_response(str(e))
        except Exception as e:
            logger.error(f"Error retrieving bookings for family member {email}: {str(e)}")
            return self.error_response(f"Failed to retrieve bookings: {str(e)}")


class FamilyMemberBookingCreateView(ResponseMixin, APIView):
    """Family member property booking creation"""
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_summary="Create family member booking",
        operation_description="Create a new booking for a family member. Requires BOOK_WITH_APPROVAL or BOOK_WITHOUT_APPROVAL role.",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['start_date', 'end_date', 'property_id'],
            properties={
                'relationship_id': openapi.Schema(type=openapi.TYPE_STRING, description='Relationship ID (optional)'),
                'start_date': openapi.Schema(type=openapi.TYPE_STRING, format='date', description='Booking start date (YYYY-MM-DD)'),
                'end_date': openapi.Schema(type=openapi.TYPE_STRING, format='date', description='Booking end date (YYYY-MM-DD)'),
                'property_id': openapi.Schema(type=openapi.TYPE_STRING, description='Property ID to book'),
            }
        ),
        responses={
            201: openapi.Response(description="Booking created successfully"),
            403: openapi.Response(description="Permission denied - family member role does not allow booking"),
            400: openapi.Response(description="Validation error")
        }
    )
    def post(self, request):
        try:
            from apps.permissions.services.relationship_service import FamilyPermissionService
            
            # Validate required fields
            required_fields = ['start_date', 'end_date', 'property_id']
            if not all(request.data.get(field) for field in required_fields):
                return self.error_response("start_date, end_date, and property_id are required")
            
            # Get family member's role to check booking permissions
            family_member_email = request.user.primary_email
            relationship = RelationshipApp.objects.filter(email_address=family_member_email).first()
            
            if not relationship:
                return self.error_response("Family member relationship not found", code=404)
            
            relationship_role = relationship.roles.order_by('-updated_at').first()
            if not relationship_role:
                return self.error_response("No role assigned to family member", code=404)
            
            # Check if family member can book based on their role
            user_role = relationship_role.role
            
            if user_role == 'VIEW_ALL_BOOKING':
                return self.error_response(
                    f"Booking permission denied. Your role is '{user_role}' which only allows viewing bookings. You need 'BOOK_WITH_APPROVAL' or 'BOOK_WITHOUT_APPROVAL' role to create bookings.",
                    code=403
                )
            elif user_role not in ['BOOK_WITH_APPROVAL', 'BOOK_WITHOUT_APPROVAL']:
                return self.error_response(
                    f"Invalid role '{user_role}'. Only family members with BOOK_WITH_APPROVAL or BOOK_WITHOUT_APPROVAL roles can create bookings.",
                    code=403
                )
            
            logger.info(f"Family member {family_member_email} has booking permission with role: {user_role}")
            
            # Create booking using service
            booking_result = self._create_booking_service(request.user, relationship, request.data, user_role)
            return self.booking_create_response(booking_result, user_role)
            
        except ValidationError as e:
            return self.error_response(str(e), code=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return self.error_response(f"Booking creation failed: {str(e)}")

    def _create_booking_service(self, family_user, relationship, data, user_role):
        """Create booking in relationship table"""
        from datetime import datetime
        from ..models import FamilyMemberBooking
        from apps.accounts.models import User
        
        relationship_role = relationship.roles.order_by('-updated_at').first()
        main_user = User.objects.get(user_id=relationship_role.user_id)
        
        start_dt = datetime.strptime(data.get('start_date'), '%Y-%m-%d').date()
        end_dt = datetime.strptime(data.get('end_date'), '%Y-%m-%d').date()
        
        if start_dt >= end_dt:
            raise ValidationError("End date must be after start date")
        if start_dt < datetime.now().date():
            raise ValidationError("Start date cannot be in the past")
        
        booking_status = 'PENDING_APPROVAL' if user_role == 'BOOK_WITH_APPROVAL' else 'CONFIRMED'
        requires_approval = (user_role == 'BOOK_WITH_APPROVAL')
        
        booking = FamilyMemberBooking.objects.create(
            family_member=family_user,
            main_user=main_user,
            relationship=relationship,
            property_id=data.get('property_id'),
            start_date=start_dt,
            end_date=end_dt,
            booking_status=booking_status,
            requires_approval=requires_approval
        )
        
        booking_result = {
            'booking_id': str(booking.booking_id),
            'uuid': str(booking.uuid),
            'status': 'success',
            'booking_status': booking.booking_status,
            'property_id': data.get('property_id'),
            'start_date': data.get('start_date'),
            'end_date': data.get('end_date'),
            'requires_approval': requires_approval,
            'created_at': booking.created_at.isoformat(),
            'message': f"Booking {'request submitted for approval' if requires_approval else 'confirmed successfully'}"
        }
        
        # Send email notification if booking requires approval (BOOK_WITH_APPROVAL role)
        if requires_approval:
            try:
                from apps.permissions.services.relationship_service import FamilyPermissionService
                FamilyPermissionService._notify_approval_required(booking, family_user)
                booking_result['email_sent'] = True
                booking_result['message'] += " - Approval notification sent to main user"
                logger.info(f"Email notification sent for booking approval: {booking.booking_id}")
                
            except Exception as e:
                logger.error(f"Error sending booking approval email: {str(e)}")
                booking_result['email_sent'] = False
                booking_result['message'] += " - Email notification error"
        
        return booking_result


class FamilyMemberBookingListView(ResponseMixin, APIView):
    """Family member booking list"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        try:
            from ..models import FamilyMemberBooking
            
            bookings_queryset = FamilyMemberBooking.objects.filter(family_member=request.user)
            status_filter = request.query_params.get('status')
            
            if status_filter:
                bookings_queryset = bookings_queryset.filter(booking_status=status_filter)
            
            bookings_data = [self.format_booking_data(booking) for booking in bookings_queryset.order_by('-created_at')]
            return self.booking_list_response(bookings_data, status_filter)
            
        except Exception as e:
            return self.error_response(f"Failed to get bookings: {str(e)}")


class FamilyMemberBookingDeleteView(ResponseMixin, APIView):
    """Delete family member booking by booking_id"""
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_summary="Delete family member booking",
        operation_description="Delete a family member booking by booking_id. Only the family member who created the booking can delete it.",
        manual_parameters=[
            openapi.Parameter('booking_id', openapi.IN_QUERY, description="Booking ID to delete", type=openapi.TYPE_STRING, required=True),
        ],
        responses={
            200: openapi.Response(description="Booking deleted successfully"),
            403: openapi.Response(description="Permission denied"),
            404: openapi.Response(description="Booking not found"),
            400: openapi.Response(description="Cannot delete booking")
        }
    )
    def delete(self, request):
        try:
            from ..models import FamilyMemberBooking
            from django.utils import timezone
            
            booking_id = request.query_params.get('booking_id')
            if not booking_id:
                return self.error_response("booking_id parameter is required", code=400)
            
            try:
                booking = FamilyMemberBooking.objects.get(booking_id=booking_id, family_member=request.user)
            except FamilyMemberBooking.DoesNotExist:
                # Debug: Check if booking exists at all
                booking_exists = FamilyMemberBooking.objects.filter(booking_id=booking_id).exists()
                if booking_exists:
                    # Booking exists but doesn't belong to this user
                    logger.error(f"Booking {booking_id} exists but doesn't belong to user {request.user.user_id}")
                    return self.error_response("You don't have permission to delete this booking", code=403)
                else:
                    # Booking doesn't exist at all
                    logger.error(f"Booking {booking_id} not found in database")
                    return self.error_response("Booking not found", code=404)
            
            if booking.booking_status == 'COMPLETED':
                return self.error_response("Cannot delete completed bookings", code=400)
            
            booking_info = {
                'booking_id': str(booking.booking_id),
                'uuid': str(booking.uuid),
                'property_id': booking.property_id,
                'start_date': booking.start_date.strftime('%Y-%m-%d'),
                'end_date': booking.end_date.strftime('%Y-%m-%d'),
                'previous_status': booking.booking_status,
                'deleted_at': timezone.now().isoformat()
            }
            
            booking.delete()
            return self.booking_delete_response(booking_info)
            
        except Exception as e:
            logger.error(f"Failed to delete booking: {str(e)}")
            return self.error_response(f"Failed to delete booking: {str(e)}")

    def get(self, request):
        """Debug endpoint to check user's bookings and user info"""
        try:
            from ..models import FamilyMemberBooking
            
            # Get all bookings for this user
            bookings = FamilyMemberBooking.objects.filter(family_member=request.user)
            
            debug_info = {
                'authenticated_user_id': str(request.user.user_id),
                'authenticated_user_email': request.user.primary_email,
                'total_bookings': bookings.count(),
                'bookings': []
            }
            
            for booking in bookings:
                debug_info['bookings'].append({
                    'booking_id': str(booking.booking_id),
                    'uuid': str(booking.uuid),
                    'property_id': booking.property_id,
                    'start_date': booking.start_date.strftime('%Y-%m-%d'),
                    'end_date': booking.end_date.strftime('%Y-%m-%d'),
                    'booking_status': booking.booking_status,
                    'family_member_id': str(booking.family_member.user_id),
                    'created_at': booking.created_at.isoformat()
                })
            
            return self.success_response(
                data=debug_info,
                message="Debug info retrieved successfully"
            )
            
        except Exception as e:
            return self.error_response(f"Failed to get debug info: {str(e)}")


class FamilyMemberBookingDebugView(ResponseMixin, APIView):
    """Debug view to compare database vs API results"""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        try:
            from ..models import FamilyMemberBooking
            
            # Get ALL bookings in database
            all_bookings = FamilyMemberBooking.objects.all()
            
            # Get bookings for current user (same filter as list endpoint)
            user_bookings = FamilyMemberBooking.objects.filter(family_member=request.user)
            
            debug_data = {
                'authenticated_user': {
                    'user_id': str(request.user.user_id),
                    'email': request.user.primary_email
                },
                'database_totals': {
                    'total_bookings_in_db': all_bookings.count(),
                    'user_bookings_count': user_bookings.count()
                },
                'all_bookings_in_database': [],
                'user_bookings_only': []
            }
            
            # Show ALL bookings in database
            for booking in all_bookings.order_by('-created_at'):
                debug_data['all_bookings_in_database'].append({
                    'booking_id': str(booking.booking_id),
                    'uuid': str(booking.uuid),
                    'family_member_id': str(booking.family_member.user_id),
                    'family_member_email': booking.family_member.primary_email,
                    'main_user_id': str(booking.main_user.user_id) if booking.main_user else None,
                    'property_id': booking.property_id,
                    'booking_status': booking.booking_status,
                    'created_at': booking.created_at.isoformat(),
                    'belongs_to_current_user': (booking.family_member.user_id == request.user.user_id)
                })
            
            # Show only current user's bookings (what API returns)
            for booking in user_bookings.order_by('-created_at'):
                debug_data['user_bookings_only'].append({
                    'booking_id': str(booking.booking_id),
                    'uuid': str(booking.uuid),
                    'property_id': booking.property_id,
                    'booking_status': booking.booking_status,
                    'created_at': booking.created_at.isoformat()
                })
            
            return self.success_response(
                data=debug_data,
                message="Debug analysis completed"
            )
            
        except Exception as e:
            return self.error_response(f"Failed to get debug analysis: {str(e)}")