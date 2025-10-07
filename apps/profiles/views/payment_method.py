from django.utils import timezone
from django.db import transaction
from apps.profiles.models.user_payment_method import UserPaymentMethod
from apps.profiles.models.user_payment_method_assignment import UserPaymentMethodAssignment
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.profiles.serializers.payment_method import (
    UserPaymentMethodAssignmentSerializer,
    UserPaymentMethodSerializer,
    SetDefaultPaymentMethodSerializer,
)


class UserPaymentMethodListCreateView(generics.ListCreateAPIView):
    serializer_class = UserPaymentMethodSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Get payment methods for the authenticated user."""
        return UserPaymentMethod.objects.filter(
            user=self.request.user, deleted_at__isnull=True
        )

    def perform_create(self, serializer):
        """Create a new payment method for the authenticated user."""
        serializer.save(user=self.request.user)


class UserPaymentMethodDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = UserPaymentMethodSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_url_kwarg = 'payment_method_id'

    def get_queryset(self):
        """Get payment methods for the authenticated user."""
        return UserPaymentMethod.objects.filter(
            user=self.request.user, deleted_at__isnull=True
        )

    def perform_destroy(self, instance):
        """Soft delete the payment method."""
        instance.deleted_at = timezone.now()
        instance.save()


class UserPaymentMethodAssignmentListCreateView(generics.ListCreateAPIView):
    """
    GET/POST /profiles/me/payment-methods/assignments/ - List or create payment method assignments
    
    This allows users to set default payment methods for different contexts
    """
    serializer_class = UserPaymentMethodAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get payment method assignments for the authenticated user."""
        return UserPaymentMethodAssignment.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Create a new payment method assignment for the authenticated user with default disabled."""
        serializer.save(user=self.request.user, is_default_in_context=False)


class UserPaymentMethodAssignmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PUT/PATCH/DELETE /profiles/me/payment-methods/assignments/{assignment_id}/ - 
    Retrieve, update, or delete a specific payment method assignment
    """
    serializer_class = UserPaymentMethodAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_url_kwarg = 'assignment_id'

    def get_queryset(self):
        """Get payment method assignments for the authenticated user."""
        return UserPaymentMethodAssignment.objects.filter(user=self.request.user)

    def update(self, request, *args, **kwargs):
        """Prevent changing default flag via this endpoint; use the set-default endpoint instead."""
        if 'is_default_in_context' in request.data:
            raise ValidationError("Use the set-default endpoint to change the default payment method.")
        return super().update(request, *args, **kwargs)


class SetDefaultPaymentMethodView(generics.GenericAPIView):
    """Atomically set a payment method as default for a given context and purpose."""
    serializer_class = SetDefaultPaymentMethodSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        payment_method = serializer.validated_data['payment_method']
        context_type = serializer.validated_data['context_type']
        context_value = serializer.validated_data['context_value']
        purpose = serializer.validated_data['purpose']

        with transaction.atomic():
            # Unset any existing default in the same scope
            UserPaymentMethodAssignment.objects.filter(
                user=user,
                context_type=context_type,
                context_value=context_value,
                purpose=purpose,
                is_default_in_context=True,
            ).update(is_default_in_context=False)

            # Ensure assignment exists for this payment method and scope, set as default
            assignment, _created = UserPaymentMethodAssignment.objects.get_or_create(
                user=user,
                payment_method=payment_method,
                context_type=context_type,
                context_value=context_value,
                purpose=purpose,
                defaults={"is_default_in_context": True},
            )
            if not assignment.is_default_in_context:
                assignment.is_default_in_context = True
                assignment.save(update_fields=["is_default_in_context"])

        return Response(
            UserPaymentMethodAssignmentSerializer(assignment).data,
            status=status.HTTP_200_OK,
        )
