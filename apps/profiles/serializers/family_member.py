"""
Serializers for family member management.
"""

from rest_framework import serializers
from django.utils import timezone
from datetime import datetime

from apps.profiles.models.family_member import UserFamilyMember
from apps.accounts.models import User
from apps.reference.models.enums import RelationshipType
from apps.profiles.services.family_member_service import (
    get_available_relationship_types,
    get_family_member_permissions
)


class UserFamilyMemberSerializer(serializers.ModelSerializer):
    """
    Serializer for UserFamilyMember model with comprehensive field handling.
    """
    
    # Add nested serialization for related users
    user_email = serializers.CharField(source='user.primary_email', read_only=True)
    family_member_user_email = serializers.CharField(source='family_member_user.primary_email', read_only=True)
    relationship_type_label = serializers.CharField(source='relationship_type.label', read_only=True)
    
    # Add computed fields
    is_active = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = UserFamilyMember
        fields = [
            "family_member_id",
            "user",
            "user_email",
            "family_member_user",
            "family_member_user_email",
            "relationship_type",
            "relationship_type_label",
            "status",
            "permissions",
            "context_entity_type",
            "context_entity_id",
            "invited_at",
            "accepted_at",
            "expires_at",
            "is_active",
            "is_expired",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "family_member_id",
            "user",
            "user_email",
            "family_member_user",
            "family_member_user_email",
            "relationship_type_label",
            "invited_at",
            "accepted_at",
            "is_active",
            "is_expired",
            "created_at",
            "updated_at",
        ]

    def validate_permissions(self, value):
        """Validate that permissions is a list of strings."""
        if not isinstance(value, list):
            raise serializers.ValidationError("Permissions must be a list.")
        
        available_permissions = get_family_member_permissions()
        for permission in value:
            if not isinstance(permission, str):
                raise serializers.ValidationError("All permissions must be strings.")
            if permission not in available_permissions:
                raise serializers.ValidationError(f"Invalid permission: {permission}")
        
        return value

    def validate_relationship_type(self, value):
        """Validate that relationship_type exists."""
        try:
            RelationshipType.objects.get(code=value)
        except RelationshipType.DoesNotExist:
            raise serializers.ValidationError(f"Invalid relationship type: {value}")
        return value

    def validate_expires_at(self, value):
        """Validate that expiry date is in the future."""
        if value and value <= timezone.now():
            raise serializers.ValidationError("Expiry date must be in the future.")
        return value

    def validate(self, data):
        """Validate context consistency."""
        context_type = data.get('context_entity_type')
        context_id = data.get('context_entity_id')
        
        if bool(context_type) != bool(context_id):
            raise serializers.ValidationError(
                "Both context_entity_type and context_entity_id must be provided together."
            )
        
        return data


class FamilyMemberInviteSerializer(serializers.Serializer):
    """
    Serializer for creating family member invitations.
    """
    
    family_member_email = serializers.EmailField(
        help_text="Email address of the user to invite as family member"
    )
    relationship_type = serializers.CharField(
        help_text="Type of relationship (e.g., FAMILY_MEMBER, SPOUSE_PARTNER, GUEST)"
    )
    permissions = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
        help_text="List of permissions to grant to the family member"
    )
    context_entity_type = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional context type for scoped permissions (e.g., 'PropertyShare')"
    )
    context_entity_id = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional context ID for scoped permissions"
    )
    expires_at = serializers.DateTimeField(
        required=False,
        help_text="Optional expiry date for temporary access"
    )

    def validate_family_member_email(self, value):
        """Validate that the email belongs to an existing user."""
        try:
            User.objects.get(primary_email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError(f"User with email {value} not found.")
        return value

    def validate_relationship_type(self, value):
        """Validate that relationship_type exists."""
        try:
            RelationshipType.objects.get(code=value)
        except RelationshipType.DoesNotExist:
            raise serializers.ValidationError(f"Invalid relationship type: {value}")
        return value

    def validate_permissions(self, value):
        """Validate that permissions are valid."""
        available_permissions = get_family_member_permissions()
        for permission in value:
            if permission not in available_permissions:
                raise serializers.ValidationError(f"Invalid permission: {permission}")
        return value

    def validate_expires_at(self, value):
        """Validate that expiry date is in the future."""
        if value and value <= timezone.now():
            raise serializers.ValidationError("Expiry date must be in the future.")
        return value

    def validate(self, data):
        """Validate context consistency."""
        context_type = data.get('context_entity_type')
        context_id = data.get('context_entity_id')
        
        if bool(context_type) != bool(context_id):
            raise serializers.ValidationError(
                "Both context_entity_type and context_entity_id must be provided together."
            )
        
        return data


class FamilyMemberAcceptSerializer(serializers.Serializer):
    """
    Serializer for accepting family member invitations.
    """
    
    # No fields needed - the family_member_id comes from the URL
    # This serializer is mainly for validation and documentation purposes
    
    def validate(self, data):
        """No additional validation needed for acceptance."""
        return data


class FamilyMemberUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating family member relationships.
    """
    
    relationship_type_label = serializers.CharField(source='relationship_type.label', read_only=True)
    user_email = serializers.CharField(source='user.primary_email', read_only=True)
    family_member_user_email = serializers.CharField(source='family_member_user.primary_email', read_only=True)

    class Meta:
        model = UserFamilyMember
        fields = [
            "family_member_id",
            "user_email",
            "family_member_user_email",
            "relationship_type",
            "relationship_type_label",
            "status",
            "permissions",
            "context_entity_type",
            "context_entity_id",
            "expires_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "family_member_id",
            "user_email",
            "family_member_user_email",
            "relationship_type_label",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate_permissions(self, value):
        """Validate that permissions is a list of strings."""
        if not isinstance(value, list):
            raise serializers.ValidationError("Permissions must be a list.")
        
        available_permissions = get_family_member_permissions()
        for permission in value:
            if not isinstance(permission, str):
                raise serializers.ValidationError("All permissions must be strings.")
            if permission not in available_permissions:
                raise serializers.ValidationError(f"Invalid permission: {permission}")
        
        return value

    def validate_relationship_type(self, value):
        """Validate that relationship_type exists."""
        try:
            RelationshipType.objects.get(code=value)
        except RelationshipType.DoesNotExist:
            raise serializers.ValidationError(f"Invalid relationship type: {value}")
        return value

    def validate_expires_at(self, value):
        """Validate that expiry date is in the future."""
        if value and value <= timezone.now():
            raise serializers.ValidationError("Expiry date must be in the future.")
        return value

    def validate(self, data):
        """Validate context consistency."""
        context_type = data.get('context_entity_type')
        context_id = data.get('context_entity_id')
        
        if bool(context_type) != bool(context_id):
            raise serializers.ValidationError(
                "Both context_entity_type and context_entity_id must be provided together."
            )
        
        return data


class FamilyMemberSummarySerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing family members.
    """
    
    user_email = serializers.CharField(source='user.primary_email', read_only=True)
    family_member_user_email = serializers.CharField(source='family_member_user.primary_email', read_only=True)
    relationship_type_label = serializers.CharField(source='relationship_type.label', read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = UserFamilyMember
        fields = [
            "family_member_id",
            "user_email",
            "family_member_user_email",
            "relationship_type",
            "relationship_type_label",
            "status",
            "permissions",
            "context_entity_type",
            "context_entity_id",
            "invited_at",
            "accepted_at",
            "expires_at",
            "is_active",
            "is_expired",
        ]


class RelationshipTypeSerializer(serializers.ModelSerializer):
    """
    Serializer for relationship types.
    """
    
    class Meta:
        model = RelationshipType
        fields = ["code", "label"]


class FamilyMemberPermissionSerializer(serializers.Serializer):
    """
    Serializer for available family member permissions.
    """
    
    permissions = serializers.ListField(
        child=serializers.CharField(),
        help_text="List of available permission keys"
    )

    def to_representation(self, instance):
        """Return available permissions."""
        return {
            "permissions": get_family_member_permissions()
        } 